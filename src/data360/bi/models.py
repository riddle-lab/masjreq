"""BI response models for Business persona dashboards (Workstream E)."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from data360.domain.bi import DashboardSnapshot, DashboardTile
from data360.domain.chat import MetricValue


class SeriesPoint(BaseModel):
    t: str
    value: str
    series: str | None = None
    label: str | None = None


class TrustBadge(BaseModel):
    dp_id: str
    name: str
    certification: Literal["certified", "provisional", "draft"] = "certified"
    quality_score: str
    context_id: str | None = None
    context_name: str | None = None
    owner: str | None = None


class FreshnessInfo(BaseModel):
    as_of: str
    last_refresh: str
    lag_minutes: int = 0
    source_label: str = "Gold data products"
    status: Literal["fresh", "aging", "stale"] = "fresh"


class AlertItem(BaseModel):
    id: str
    severity: Literal["info", "amber", "breach"] = "info"
    title: str
    detail: str
    href: str | None = None
    use_case_id: str | None = None


class FilterOptions(BaseModel):
    dates: list[str] = Field(default_factory=list)
    desks: list[str] = Field(default_factory=list)
    currencies: list[str] = Field(default_factory=list)
    counterparties: list[str] = Field(default_factory=list)


class TodayDashboard(DashboardSnapshot):
    """Contract today snapshot plus demo narrative enrichments."""

    headline_metrics: list[MetricValue] = Field(default_factory=list)
    trends: list[SeriesPoint] = Field(default_factory=list)
    alerts: list[AlertItem] = Field(default_factory=list)
    trust: list[TrustBadge] = Field(default_factory=list)
    freshness: FreshnessInfo | None = None
    data_source: Literal["fixture", "duckdb-gold"] = "fixture"
    narrative: str = ""


class UseCaseDashboard(BaseModel):
    use_case_id: str
    title: str
    as_of: str
    context_id: str
    status: Literal["ok", "amber", "breach"] = "ok"
    data_source: Literal["fixture", "duckdb-gold"] = "fixture"
    metrics: list[MetricValue] = Field(default_factory=list)
    series: list[SeriesPoint] = Field(default_factory=list)
    tables: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    cards: dict[str, Any] = Field(default_factory=dict)
    alerts: list[AlertItem] = Field(default_factory=list)
    trust: list[TrustBadge] = Field(default_factory=list)
    freshness: FreshnessInfo | None = None
    filters: FilterOptions = Field(default_factory=FilterOptions)
    ask_prompt: str = ""
    tiles: list[DashboardTile] = Field(default_factory=list)


class MetricDetail(BaseModel):
    metric: MetricValue
    lineage_pointer: str | None = None
    dp_id: str | None = None
    formula_id: str | None = None
    series: list[SeriesPoint] = Field(default_factory=list)
    related_use_case: str | None = None
    data_source: Literal["fixture", "duckdb-gold"] = "fixture"
    explanation: str = ""


class SavedReport(BaseModel):
    id: str
    title: str
    description: str
    use_case_id: str | None = None
    context_id: str | None = None
    kind: Literal["bi", "hybrid", "context"] = "bi"
    href: str
    updated_at: str
    owner: str = "Treasury"


class ReportsCatalog(BaseModel):
    as_of: str
    data_source: Literal["fixture", "duckdb-gold"] = "fixture"
    reports: list[SavedReport] = Field(default_factory=list)
    builder_hints: list[str] = Field(default_factory=list)
