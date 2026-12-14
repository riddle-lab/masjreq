"""Filesystem layout helpers for the demo lakehouse."""

from __future__ import annotations

from pathlib import Path

from data360.config.settings import Settings, get_settings


def data_root(settings: Settings | None = None) -> Path:
    s = settings or get_settings()
    root = Path(s.data_root)
    if not root.is_absolute():
        # Resolve relative to repo root (cwd when demo runs).
        root = Path.cwd() / root
    return root.resolve()


def lake_root(settings: Settings | None = None) -> Path:
    return data_root(settings) / "lake"


def sources_root(settings: Settings | None = None) -> Path:
    return data_root(settings) / "sources"


def duckdb_path(settings: Settings | None = None) -> Path:
    p = data_root(settings) / "duckdb" / "data360.duckdb"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def layer_dir(layer: str, settings: Settings | None = None) -> Path:
    d = lake_root(settings) / layer
    d.mkdir(parents=True, exist_ok=True)
    return d


def table_dir(layer: str, table: str, settings: Settings | None = None) -> Path:
    d = layer_dir(layer, settings) / table
    d.mkdir(parents=True, exist_ok=True)
    return d


def ensure_lake_dirs(settings: Settings | None = None) -> Path:
    root = lake_root(settings)
    for layer in ("bronze", "silver", "gold", "quarantine"):
        (root / layer).mkdir(parents=True, exist_ok=True)
    (data_root(settings) / "duckdb").mkdir(parents=True, exist_ok=True)
    return root
