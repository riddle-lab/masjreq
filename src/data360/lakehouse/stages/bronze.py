"""Bronze raw ingest: one table per source file with ingestion metadata."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from data360.domain.ids import DEMO_AS_OF
from data360.lakehouse.fixtures.seed_sources import ensure_source_fixtures
from data360.lakehouse.models import ProgressEvent
from data360.lakehouse.paths import sources_root
from data360.lakehouse.store import DeltaLiteStore

ProgressCb = Callable[[ProgressEvent], None]

SUPPORTED_SUFFIXES = {".csv", ".json", ".xml", ".fw", ".txt"}


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _row_hash(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _parse_fixed_width(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 2:
        return []
    header = lines[0]
    # Infer column cuts from runs of 2+ spaces in the header row.
    spans: list[tuple[str, int, int]] = []
    for match in re.finditer(r"\S+(?:\s\S+)*", header):
        spans.append((match.group().strip().lower().replace(" ", "_"), match.start(), match.end()))
    # Extend each span to the start of the next column for value rows.
    cuts: list[tuple[str, int, int | None]] = []
    for i, (name, start, _end) in enumerate(spans):
        next_start = spans[i + 1][1] if i + 1 < len(spans) else None
        cuts.append((name, start, next_start))
    rows: list[dict[str, Any]] = []
    for line in lines[1:]:
        if not line.strip():
            continue
        row: dict[str, Any] = {}
        for name, start, next_start in cuts:
            raw = line[start:next_start].strip() if next_start else line[start:].strip()
            row[name] = raw
        rows.append(row)
    return rows


def _parse_xml_holdings(path: Path) -> list[dict[str, Any]]:
    root = ET.parse(path).getroot()
    rows: list[dict[str, Any]] = []
    for instrument in root.findall(".//Instrument"):
        row = {child.tag.lower(): (child.text or "").strip() for child in list(instrument)}
        if row:
            rows.append(row)
    if rows:
        return rows
    # Generic fallback: each direct child element becomes a row of attributes + text fields.
    for child in list(root):
        row = {k: v for k, v in child.attrib.items()}
        for sub in list(child):
            row[sub.tag.lower()] = (sub.text or "").strip()
        if row:
            rows.append(row)
    return rows


def _parse_pipe_txt(path: Path) -> list[dict[str, Any]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return []
    headers = [h.strip().lower() for h in lines[0].split("|")]
    rows: list[dict[str, Any]] = []
    for line in lines[1:]:
        parts = [p.strip() for p in line.split("|")]
        row = {headers[i]: parts[i] if i < len(parts) else "" for i in range(len(headers))}
        rows.append(row)
    return rows


def _read_source_file(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [dict(x) for x in data]
        if isinstance(data, dict):
            # Prefer first list-valued key (applications, valuations, holdings, …).
            for key, value in data.items():
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    return [{**dict(x), "_json_root": key} for x in value]
            return [{k: v for k, v in data.items() if not isinstance(v, (list, dict))}]
        raise ValueError(f"Unsupported JSON root in {path}")
    if suffix == ".csv":
        rows: list[dict[str, Any]] = []
        with path.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                rows.append(dict(row))
        return rows
    if suffix == ".xml":
        return _parse_xml_holdings(path)
    if suffix == ".fw":
        return _parse_fixed_width(path)
    if suffix == ".txt":
        return _parse_pipe_txt(path)
    raise ValueError(f"Unsupported source type: {path}")


def _table_name(system: str, filename: str) -> str:
    stem = Path(filename).stem.lower().replace("-", "_")
    system_key = system.lower().replace("-", "_")
    return f"{system_key}__{stem}"


def discover_sources(root: Path | None = None) -> list[tuple[str, Path]]:
    src = root or sources_root()
    found: list[tuple[str, Path]] = []
    if not src.exists():
        return found
    for system_dir in sorted(src.iterdir()):
        if not system_dir.is_dir() or system_dir.name.startswith("."):
            continue
        for path in sorted(system_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
                found.append((system_dir.name, path))
    return found


def run_bronze(
    store: DeltaLiteStore,
    *,
    run_id: str,
    emit: ProgressCb | None = None,
    force_fixtures: bool = False,
) -> dict[str, Any]:
    # Prefer Workstream A committed sources; only seed fallbacks if absent.
    ensure_source_fixtures(force=force_fixtures)
    sources = discover_sources()
    if not sources:
        raise RuntimeError("No source files found under data/sources/")

    rows_in = 0
    rows_out = 0
    tables = 0
    batch_id = f"bronze-{run_id}"
    ingested_at = DEMO_AS_OF

    for system, path in sources:
        table = _table_name(system, path.name)
        if emit:
            emit(
                ProgressEvent(
                    run_id=run_id,
                    event="stage_progress",
                    stage="bronze.ingest",
                    layer="bronze",
                    table=table,
                    message=f"Ingesting {system}/{path.name}",
                    ts=_utc_now(),
                )
            )
        raw_rows = _read_source_file(path)
        rows_in += len(raw_rows)
        bronze_rows: list[dict[str, Any]] = []
        for idx, raw in enumerate(raw_rows):
            clean = {str(k): ("" if v is None else v) for k, v in raw.items()}
            flat = {
                k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in clean.items()
            }
            bronze_rows.append(
                {
                    **flat,
                    "_ingested_at": ingested_at,
                    "_source_system": system,
                    "_source_file": path.name,
                    "_batch_id": batch_id,
                    "_row_num": idx,
                    "_row_hash": _row_hash(flat),
                }
            )
        store.write_table(
            "bronze",
            table,
            bronze_rows,
            mode="overwrite",
            source_system=system,
        )
        rows_out += len(bronze_rows)
        tables += 1
        if emit:
            emit(
                ProgressEvent(
                    run_id=run_id,
                    event="stage_progress",
                    stage="bronze.ingest",
                    layer="bronze",
                    table=table,
                    rows_in=len(raw_rows),
                    rows_out=len(bronze_rows),
                    message=f"Wrote bronze.{table}",
                    ts=_utc_now(),
                )
            )

    return {
        "tables_written": tables,
        "rows_in": rows_in,
        "rows_out": rows_out,
        "quarantined": 0,
        "message": f"Ingested {tables} source files",
    }


def iter_bronze_lineage(run_id: str) -> Iterator[dict[str, Any]]:
    for system, path in discover_sources():
        table = _table_name(system, path.name)
        yield {
            "action": "transform",
            "inputs": [{"kind": "table", "id": f"source:{system}/{path.name}"}],
            "outputs": [{"kind": "table", "id": f"bronze.{table}"}],
            "job": "bronze.ingest",
            "run_id": run_id,
        }
