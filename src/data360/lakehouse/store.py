"""Delta-lite table store: versioned Parquet tables with DuckDB access."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from data360.lakehouse.paths import duckdb_path, ensure_lake_dirs, table_dir


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class DeltaLiteStore:
    """Local Parquet tables with append/overwrite versions and time-travel-lite."""

    def __init__(self, settings=None) -> None:
        ensure_lake_dirs(settings)
        self._settings = settings
        self._db_path = duckdb_path(settings)
        self._conn: duckdb.DuckDBPyConnection | None = None

    @property
    def db_path(self) -> Path:
        return self._db_path

    def connect(self) -> duckdb.DuckDBPyConnection:
        if self._conn is None:
            self._conn = duckdb.connect(str(self._db_path))
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> DeltaLiteStore:
        self.connect()
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _meta_path(self, layer: str, table: str) -> Path:
        return table_dir(layer, table, self._settings) / "_meta.json"

    def _version_dir(self, layer: str, table: str, version: int) -> Path:
        return table_dir(layer, table, self._settings) / "versions" / f"v{version:04d}"

    def _read_meta(self, layer: str, table: str) -> dict[str, Any]:
        path = self._meta_path(layer, table)
        if not path.exists():
            return {
                "name": table,
                "layer": layer,
                "current_version": -1,
                "versions": [],
                "created_at": _utc_now(),
            }
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_meta(self, layer: str, table: str, meta: dict[str, Any]) -> None:
        path = self._meta_path(layer, table)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")

    def current_version(self, layer: str, table: str) -> int:
        return int(self._read_meta(layer, table).get("current_version", -1))

    def write_table(
        self,
        layer: str,
        table: str,
        rows: list[dict[str, Any]] | pa.Table,
        *,
        mode: str = "overwrite",
        source_system: str | None = None,
        schema_hint: dict[str, str] | None = None,
    ) -> int:
        """Write a new table version. mode=overwrite|append (append merges onto prior)."""
        meta = self._read_meta(layer, table)
        next_ver = int(meta["current_version"]) + 1

        if isinstance(rows, pa.Table):
            arrow = rows
        else:
            arrow = pa.table({}) if not rows else pa.Table.from_pylist(rows)

        if mode == "append" and meta["current_version"] >= 0:
            prior = self.read_arrow(layer, table)
            if prior is not None and prior.num_rows > 0:
                # Align schemas loosely by name.
                combined = pa.concat_tables([prior, arrow], promote_options="default")
                arrow = combined

        vdir = self._version_dir(layer, table, next_ver)
        if vdir.exists():
            shutil.rmtree(vdir)
        vdir.mkdir(parents=True, exist_ok=True)
        data_path = vdir / "data.parquet"
        pq.write_table(arrow, data_path)

        schema = {name: str(arrow.schema.field(name).type) for name in arrow.column_names}
        if schema_hint:
            schema.update(schema_hint)

        version_info = {
            "version": next_ver,
            "row_count": arrow.num_rows,
            "columns": list(arrow.column_names),
            "schema": schema,
            "written_at": _utc_now(),
            "mode": mode,
            "source_system": source_system,
            "path": str(data_path),
        }
        meta["versions"].append(version_info)
        meta["current_version"] = next_ver
        meta["updated_at"] = version_info["written_at"]
        meta["row_count"] = arrow.num_rows
        meta["columns"] = list(arrow.column_names)
        if source_system:
            meta["source_system"] = source_system
        self._write_meta(layer, table, meta)

        # Register DuckDB view pointing at current parquet.
        self._register_view(layer, table, data_path)
        return next_ver

    def _register_view(self, layer: str, table: str, parquet_path: Path) -> None:
        con = self.connect()
        view = f"{layer}__{table}"
        # DuckDB rejects prepared params inside CREATE VIEW; escape the path literally.
        path_sql = str(parquet_path).replace("'", "''")
        con.execute(f"CREATE OR REPLACE VIEW {view} AS SELECT * FROM read_parquet('{path_sql}')")

    def materialize_relation(self, name: str, rows: list[dict[str, Any]]) -> None:
        """Create/replace a physical DuckDB table under an exact relation name.

        Used for cross-workstream seams (e.g. WS-E ``gold_bi_today_tiles``) that
        look up relations via ``SHOW TABLES`` on ``data/duckdb/data360.duckdb``.
        """
        con = self.connect()
        if not rows:
            con.execute(f"CREATE OR REPLACE TABLE {name} (placeholder VARCHAR)")
            con.execute(f"DELETE FROM {name}")
            return
        arrow = pa.Table.from_pylist(rows)
        con.register("_tmp_materialize", arrow)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _tmp_materialize")
        con.unregister("_tmp_materialize")

    def read_arrow(self, layer: str, table: str, version: int | None = None) -> pa.Table | None:
        meta = self._read_meta(layer, table)
        ver = meta["current_version"] if version is None else version
        if ver < 0:
            return None
        matches = [v for v in meta["versions"] if v["version"] == ver]
        if not matches:
            return None
        return pq.read_table(matches[0]["path"])

    def read_rows(
        self, layer: str, table: str, *, limit: int | None = None, version: int | None = None
    ) -> list[dict[str, Any]]:
        arrow = self.read_arrow(layer, table, version=version)
        if arrow is None or arrow.num_rows == 0:
            return []
        if limit is not None:
            arrow = arrow.slice(0, limit)
        return arrow.to_pylist()

    def sql(self, query: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        con = self.connect()
        result = con.execute(query, params or []).fetch_arrow_table()
        return result.to_pylist()

    def list_tables(self, layer: str | None = None) -> list[dict[str, Any]]:
        root = ensure_lake_dirs(self._settings)
        layers = [layer] if layer else ["bronze", "silver", "gold", "quarantine"]
        out: list[dict[str, Any]] = []
        for lyr in layers:
            layer_path = root / lyr
            if not layer_path.exists():
                continue
            for child in sorted(layer_path.iterdir()):
                if not child.is_dir():
                    continue
                meta_path = child / "_meta.json"
                if not meta_path.exists():
                    continue
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                out.append(
                    {
                        "name": meta.get("name", child.name),
                        "layer": lyr,
                        "version": meta.get("current_version", -1),
                        "row_count": meta.get("row_count", 0),
                        "columns": meta.get("columns", []),
                        "path": str(child),
                        "source_system": meta.get("source_system"),
                        "updated_at": meta.get("updated_at"),
                    }
                )
        return out

    def table_info(self, layer: str, table: str) -> dict[str, Any] | None:
        meta = self._read_meta(layer, table)
        if meta["current_version"] < 0:
            return None
        return {
            "name": table,
            "layer": layer,
            "version": meta["current_version"],
            "row_count": meta.get("row_count", 0),
            "columns": meta.get("columns", []),
            "path": str(table_dir(layer, table, self._settings)),
            "source_system": meta.get("source_system"),
            "updated_at": meta.get("updated_at"),
            "versions": meta.get("versions", []),
        }
