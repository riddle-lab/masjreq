"""BI application service used by the FastAPI router."""

from __future__ import annotations

from data360.bi.access import BiFacade, get_bi_store
from data360.bi.models import (
    MetricDetail,
    ReportsCatalog,
    TodayDashboard,
    UseCaseDashboard,
)


class BiService:
    def __init__(self, store: BiFacade | None = None) -> None:
        self._store = store or get_bi_store()

    def status(self) -> dict:
        return {
            "status": "ready",
            "workstream": "bi",
            "ready": True,
            "data_source": self._store.source(),
        }

    def today(self) -> TodayDashboard:
        return self._store.today()

    def use_case(self, uc_id: str) -> UseCaseDashboard | None:
        return self._store.use_case(uc_id)

    def metric(self, metric_id: str) -> MetricDetail | None:
        return self._store.metric(metric_id)

    def reports(self) -> ReportsCatalog:
        return self._store.reports()
