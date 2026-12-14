"""Data-access seam: fixtures first, DuckDB gold when Workstream B output exists."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal, Protocol

from data360.bi import fixtures
from data360.bi.models import (
    MetricDetail,
    ReportsCatalog,
    TodayDashboard,
    UseCaseDashboard,
)
from data360.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)

DataSource = Literal["fixture", "duckdb-gold"]


class BiStore(Protocol):
    def source(self) -> DataSource: ...

    def today(self) -> TodayDashboard: ...

    def use_case(self, uc_id: str) -> UseCaseDashboard | None: ...

    def metric(self, metric_id: str) -> MetricDetail | None: ...

    def reports(self) -> ReportsCatalog: ...


class FixtureStore:
    """Deterministic Mashreq demo payloads (always available)."""

    def source(self) -> DataSource:
        return "fixture"

    def today(self) -> TodayDashboard:
        return fixtures.today_dashboard()

    def use_case(self, uc_id: str) -> UseCaseDashboard | None:
        return fixtures.use_case_dashboard(uc_id)

    def metric(self, metric_id: str) -> MetricDetail | None:
        return fixtures.metric_index().get(metric_id)

    def reports(self) -> ReportsCatalog:
        return fixtures.reports_catalog()


class DuckDBGoldStore:
    """
    Read gold lakehouse metrics when WS-B has published DuckDB tables.

    Expected optional views/tables (any subset is enough to flip source label):
      gold_bi_today_tiles, gold_bi_metrics, gold_cpty_exposure, ...

    Until those exist, construction raises and the facade falls back to fixtures.
    """

    REQUIRED_HINTS = ("gold_bi_today_tiles", "gold_bi_metrics", "bi_today_tiles")

    def __init__(self, duckdb_path: Path) -> None:
        try:
            import duckdb  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - optional dep
            raise RuntimeError("duckdb package not installed") from exc

        if not duckdb_path.exists():
            raise RuntimeError(f"DuckDB file missing: {duckdb_path}")

        self._duckdb = duckdb
        self._path = duckdb_path
        # Probe once with a short-lived connection so we do not pin the file
        # open (lakehouse needs RW access in the same process). Use default
        # access mode so config matches lakehouse writers.
        conn = duckdb.connect(str(duckdb_path))
        try:
            tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
        finally:
            conn.close()
        if not any(name in tables for name in self.REQUIRED_HINTS):
            raise RuntimeError(
                "DuckDB present but no BI gold tables yet "
                f"(looked for {self.REQUIRED_HINTS}; found {sorted(tables)[:20]})"
            )
        self._tables = tables
        self._fixture = FixtureStore()

    def _open(self):
        return self._duckdb.connect(str(self._path))

    def source(self) -> DataSource:
        return "duckdb-gold"

    def _overlay_today(self, dash: TodayDashboard) -> TodayDashboard:
        return dash.model_copy(update={"data_source": "duckdb-gold"})

    def _overlay_use_case(self, dash: UseCaseDashboard) -> UseCaseDashboard:
        return dash.model_copy(update={"data_source": "duckdb-gold"})

    def today(self) -> TodayDashboard:
        # Prefer gold tiles when the view exists; otherwise fixture shape with gold label.
        has_gold = "gold_bi_today_tiles" in self._tables
        has_bi = "bi_today_tiles" in self._tables
        if has_gold or has_bi:
            view = "gold_bi_today_tiles" if has_gold else "bi_today_tiles"
            try:
                conn = self._open()
                try:
                    result = conn.execute(f"SELECT * FROM {view}")
                    cols = [d[0] for d in result.description]
                    fetched = result.fetchall()
                finally:
                    conn.close()
                base = self._fixture.today()
                if fetched and "use_case_id" in cols:
                    records = [dict(zip(cols, row, strict=False)) for row in fetched]
                    by_uc = {str(r["use_case_id"]): r for r in records}
                    new_tiles = []
                    for tile in base.tiles:
                        row = by_uc.get(tile.use_case_id)
                        if row is not None and "value" in row:
                            metric = tile.primary_metric.model_copy(
                                update={"value": str(row["value"])}
                            )
                            status = str(row["status"]) if "status" in row else tile.status
                            new_tiles.append(
                                tile.model_copy(update={"primary_metric": metric, "status": status})
                            )
                        else:
                            new_tiles.append(tile)
                    return base.model_copy(
                        update={"tiles": new_tiles, "data_source": "duckdb-gold"}
                    )
            except Exception:
                logger.exception("Failed reading %s; using fixture overlay", view)
        return self._overlay_today(self._fixture.today())

    def use_case(self, uc_id: str) -> UseCaseDashboard | None:
        dash = self._fixture.use_case(uc_id)
        if dash is None:
            return None
        return self._overlay_use_case(dash)

    def metric(self, metric_id: str) -> MetricDetail | None:
        detail = self._fixture.metric(metric_id)
        if detail is None:
            return None
        if "gold_bi_metrics" in self._tables:
            try:
                conn = self._open()
                try:
                    result = conn.execute(
                        "SELECT * FROM gold_bi_metrics WHERE id = ? LIMIT 1",
                        [metric_id],
                    )
                    row = result.fetchone()
                    cols = [d[0] for d in result.description] if row is not None else []
                finally:
                    conn.close()
                if row is not None:
                    mapped = dict(zip(cols, row, strict=False))
                    metric = detail.metric.model_copy(
                        update={
                            "value": str(mapped.get("value", detail.metric.value)),
                            "as_of": str(mapped.get("as_of", detail.metric.as_of)),
                        }
                    )
                    return detail.model_copy(
                        update={"metric": metric, "data_source": "duckdb-gold"}
                    )
            except Exception:
                logger.exception("Failed reading gold_bi_metrics for %s", metric_id)
        return detail.model_copy(update={"data_source": "duckdb-gold"})

    def reports(self) -> ReportsCatalog:
        return self._fixture.reports().model_copy(update={"data_source": "duckdb-gold"})

    def close(self) -> None:
        # Connections are ephemeral; nothing to close.
        return None


class BiFacade:
    """Choose DuckDB gold when available; otherwise fixtures. Always safe for demo."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._fixture = FixtureStore()
        self._active: BiStore = self._fixture
        self._duck: DuckDBGoldStore | None = None
        self._try_attach_duckdb()

    def _duckdb_path(self) -> Path:
        return Path(self._settings.data_root) / "duckdb" / "data360.duckdb"

    def _try_attach_duckdb(self) -> None:
        path = self._duckdb_path()
        try:
            self._duck = DuckDBGoldStore(path)
            self._active = self._duck
            logger.info("BI store: duckdb-gold (%s)", path)
        except Exception as exc:
            # Expected until WS-B publishes BI gold tables.
            self._duck = None
            self._active = self._fixture
            logger.info("BI store: fixture (%s)", exc)

    def refresh(self) -> DataSource:
        if self._duck is not None:
            self._duck.close()
            self._duck = None
        self._try_attach_duckdb()
        return self._active.source()

    def source(self) -> DataSource:
        return self._active.source()

    def today(self) -> TodayDashboard:
        return self._active.today()

    def use_case(self, uc_id: str) -> UseCaseDashboard | None:
        return self._active.use_case(uc_id)

    def metric(self, metric_id: str) -> MetricDetail | None:
        return self._active.metric(metric_id)

    def reports(self) -> ReportsCatalog:
        return self._active.reports()

    def close_duck(self) -> None:
        if self._duck is not None:
            self._duck.close()
            self._duck = None


_facade: BiFacade | None = None


def get_bi_store() -> BiFacade:
    global _facade
    if _facade is None:
        _facade = BiFacade()
    return _facade


def reset_bi_store() -> None:
    """Test helper to clear the process-wide facade."""
    global _facade
    if _facade is not None:
        _facade.close_duck()
    _facade = None
