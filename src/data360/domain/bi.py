"""BI dashboard contracts."""

from pydantic import BaseModel, Field

from data360.domain.chat import MetricValue


class DashboardTile(BaseModel):
    use_case_id: str
    title: str
    primary_metric: MetricValue
    status: str = "ok"  # ok | amber | breach
    href: str = ""
    subtitle: str | None = None
    delta_label: str | None = None
    secondary_metrics: list[MetricValue] = Field(default_factory=list)


class DashboardSnapshot(BaseModel):
    as_of: str
    tiles: list[DashboardTile] = Field(default_factory=list)
