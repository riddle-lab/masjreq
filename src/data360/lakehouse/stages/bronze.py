"""Bronze raw ingest: one table per source file with ingestion metadata."""

from __future__ import annotations

import csv
import hashlib
import json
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


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _row_hash(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _read_source_file(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [dict(x) for x in data]
        if isinstance(data, dict):
            return [data]
        raise ValueError(f"Unsupported JSON root in {path}")
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append(dict(row))
    return rows


def _table_name(system: str, filename: str) -> str:
    stem = Path(filename).stem.lower().replace("-", "_")
    return f"{system}_{stem}"


def discover_sources(root: Path | None = None) -> list[tuple[str, Path]]:
    src = root or sources_root()
    found: list[tuple[str, Path]] = []
    if not src.exists():
        return found
    for system_dir in sorted(src.iterdir()):
        if not system_dir.is_dir() or system_dir.name.startswith("."):
            continue
        for path in sorted(system_dir.iterdir()):
            if path.suffix.lower() in {".csv", ".json"} and path.is_file():
                found.append((system_dir.name, path))
    return found


def run_bronze(
    store: DeltaLiteStore,
    *,
    run_id: str,
    emit: ProgressCb | None = None,
    force_fixtures: bool = False,
) -> dict[str, Any]:
    ensure_source_fixtures(force=force_fixtures)
    sources = discover_sources()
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
            # JSON nulls already handled; stringify nested for parquet simplicity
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
