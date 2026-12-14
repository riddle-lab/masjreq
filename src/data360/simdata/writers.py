"""Small helpers to write CSV / JSON / XML / fixed-width extracts."""

from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_csv(
    path: Path,
    rows: Sequence[Mapping[str, Any]],
    *,
    fieldnames: Sequence[str] | None = None,
) -> Path:
    ensure_dir(path.parent)
    if not rows and fieldnames is None:
        path.write_text("")
        return path
    names = list(fieldnames) if fieldnames is not None else list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=names, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _cell(row.get(k)) for k in names})
    return path


def write_json(path: Path, payload: Any, *, indent: int = 2) -> Path:
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, indent=indent, default=str) + "\n", encoding="utf-8")
    return path


def write_xml(path: Path, root_tag: str, rows: Iterable[Mapping[str, Any]], row_tag: str) -> Path:
    ensure_dir(path.parent)
    root = ET.Element(root_tag)
    for row in rows:
        el = ET.SubElement(root, row_tag)
        for key, value in row.items():
            child = ET.SubElement(el, key)
            child.text = "" if value is None else str(value)
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path


def write_fixed_width(
    path: Path,
    rows: Sequence[Mapping[str, Any]],
    widths: Mapping[str, int],
    *,
    header: bool = True,
) -> Path:
    """Write space-padded fixed-width extract (Flexcube-style legacy dump)."""
    ensure_dir(path.parent)
    keys = list(widths.keys())

    def fmt(row: Mapping[str, Any]) -> str:
        parts: list[str] = []
        for key in keys:
            raw = "" if row.get(key) is None else str(row[key])
            w = widths[key]
            parts.append(raw[:w].ljust(w))
        return "".join(parts)

    lines: list[str] = []
    if header:
        lines.append(fmt({k: k for k in keys}))
    lines.extend(fmt(row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_text(path: Path, content: str) -> Path:
    ensure_dir(path.parent)
    path.write_text(content if content.endswith("\n") else content + "\n", encoding="utf-8")
    return path


def _cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value)
