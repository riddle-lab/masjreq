"""BI dashboard contracts."""

from pydantic import BaseModel, Field

from data360.domain.chat import MetricValue


class DashboardTile(BaseModel):
    use_case_id: str
    title: str
    primary_metric: MetricValue
    status: str = "ok"
    href: str = ""


class DashboardSnapshot(BaseModel):
    as_of: str
    tiles: list[DashboardTile] = Field(default_factory=list)
