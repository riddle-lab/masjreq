"""BI router — Business persona dashboards (Workstream E)."""

from fastapi import APIRouter, HTTPException, Query

from data360.bi.models import MetricDetail, ReportsCatalog, TodayDashboard, UseCaseDashboard
from data360.bi.service import BiService

router = APIRouter()


def _service() -> BiService:
    return BiService()


@router.get("/status")
def status() -> dict:
    return _service().status()


@router.get("/today", response_model=TodayDashboard)
def today() -> TodayDashboard:
    return _service().today()


@router.get("/use-cases/{uc_id}", response_model=UseCaseDashboard)
def use_case(uc_id: str) -> UseCaseDashboard:
    dash = _service().use_case(uc_id)
    if dash is None:
        raise HTTPException(status_code=404, detail=f"Unknown use case: {uc_id}")
    return dash


@router.get("/metrics/{metric_id}", response_model=MetricDetail)
def metric(metric_id: str) -> MetricDetail:
    detail = _service().metric(metric_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Unknown metric: {metric_id}")
    return detail


@router.get("/reports", response_model=ReportsCatalog)
def reports() -> ReportsCatalog:
    """Saved / hybrid report catalog for the Business reports page."""
    return _service().reports()


@router.get("/export/{uc_id}")
def export_use_case(
    uc_id: str,
    table: str = Query(default="default", description="Named table key to export"),
) -> dict:
    """Lightweight CSV-oriented export payload for UI download buttons."""
    dash = _service().use_case(uc_id)
    if dash is None:
        raise HTTPException(status_code=404, detail=f"Unknown use case: {uc_id}")
    if table == "default":
        # First table or metrics as rows
        if dash.tables:
            key = next(iter(dash.tables))
            rows = dash.tables[key]
            return {"use_case_id": uc_id, "table": key, "rows": rows, "format": "json-table"}
        return {
            "use_case_id": uc_id,
            "table": "metrics",
            "rows": [m.model_dump() for m in dash.metrics],
            "format": "json-table",
        }
    if table not in dash.tables:
        raise HTTPException(status_code=404, detail=f"Unknown table: {table}")
    return {
        "use_case_id": uc_id,
        "table": table,
        "rows": dash.tables[table],
        "format": "json-table",
    }
