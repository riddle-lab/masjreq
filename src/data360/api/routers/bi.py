"""BI router — foundation returns empty-but-shaped dashboard."""

from fastapi import APIRouter

from data360.config.settings import get_settings
from data360.domain.bi import DashboardSnapshot, DashboardTile
from data360.domain.chat import MetricValue
from data360.domain.ids import UseCaseId

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "bi", "ready": False}


@router.get("/today", response_model=DashboardSnapshot)
def today() -> DashboardSnapshot:
    settings = get_settings()
    tiles = [
        DashboardTile(
            use_case_id=UseCaseId.CPTY_LIMIT.value,
            title="Counterparty limits",
            primary_metric=MetricValue(
                id="cpty_util",
                label="Bank X utilization",
                value="—",
                unit="ratio",
            ),
            status="ok",
            href="/b/counterparty-limits",
        ),
        DashboardTile(
            use_case_id=UseCaseId.CREDIT_DECISION.value,
            title="Credit decisions",
            primary_metric=MetricValue(
                id="credit_pipeline",
                label="Applications in review",
                value="—",
                unit="count",
            ),
            status="ok",
            href="/b/credit",
        ),
        DashboardTile(
            use_case_id=UseCaseId.FUNDING_LIQUIDITY.value,
            title="Funding & liquidity",
            primary_metric=MetricValue(
                id="funding_gap",
                label="AED net position",
                value="—",
                unit="money",
                currency="AED",
            ),
            status="ok",
            href="/b/funding",
        ),
        DashboardTile(
            use_case_id=UseCaseId.FX_DAILY_PNL.value,
            title="FX daily PnL",
            primary_metric=MetricValue(
                id="fx_pnl",
                label="Daily PnL",
                value="—",
                unit="money",
                currency="AED",
            ),
            status="ok",
            href="/b/fx-pnl",
        ),
    ]
    return DashboardSnapshot(as_of=settings.demo_as_of, tiles=tiles)
