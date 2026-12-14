"""BI fixtures must stay locked to WS-A hero_scenarios.json."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.bi.fixtures import (
    counterparty_dashboard,
    credit_dashboard,
    funding_dashboard,
    fx_pnl_dashboard,
    today_dashboard,
)
from data360.bi.ground_truth import clear_hero_cache, load_hero_scenarios
from data360.domain.ids import UseCaseId


@pytest.fixture(autouse=True)
def _clear_gt_cache() -> None:
    clear_hero_cache()
    yield
    clear_hero_cache()


@pytest.mark.unit
def test_hero_scenarios_file_present() -> None:
    path = Path("data/ground_truth/hero_scenarios.json")
    assert path.is_file(), "WS-A ground truth must be vendored for BI alignment"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data["scenarios"]) == {
        UseCaseId.CPTY_LIMIT.value,
        UseCaseId.CREDIT_DECISION.value,
        UseCaseId.FUNDING_LIQUIDITY.value,
        UseCaseId.FX_DAILY_PNL.value,
    }


@pytest.mark.unit
def test_loader_matches_file() -> None:
    file_data = json.loads(Path("data/ground_truth/hero_scenarios.json").read_text())
    loaded = load_hero_scenarios()
    assert loaded["scenarios"]["UC-CPTY-LIMIT"]["expected"]["limit_utilization"] == (
        file_data["scenarios"]["UC-CPTY-LIMIT"]["expected"]["limit_utilization"]
    )
    assert loaded["fx"]["USD_AED"] == file_data["fx"]["USD_AED"]


@pytest.mark.unit
def test_today_and_use_cases_match_hero_numbers() -> None:
    hero = load_hero_scenarios()["scenarios"]
    today = today_dashboard()

    cpty_tile = next(t for t in today.tiles if t.use_case_id == UseCaseId.CPTY_LIMIT.value)
    assert cpty_tile.primary_metric.value == hero["UC-CPTY-LIMIT"]["expected"]["limit_utilization"]
    assert cpty_tile.secondary_metrics[0].value == (
        hero["UC-CPTY-LIMIT"]["expected"]["available_headroom_aed"]
    )
    assert cpty_tile.secondary_metrics[0].currency == "AED"

    fx_tile = next(t for t in today.tiles if t.use_case_id == UseCaseId.FX_DAILY_PNL.value)
    assert fx_tile.primary_metric.value == hero["UC-FX-DAILY-PNL"]["expected"]["daily_pnl_aed"]

    funding_tile = next(
        t for t in today.tiles if t.use_case_id == UseCaseId.FUNDING_LIQUIDITY.value
    )
    assert funding_tile.primary_metric.value == hero["UC-FUNDING-LIQUIDITY"]["inputs"]["nostro_aed"]

    cpty = counterparty_dashboard()
    assert cpty.cards["precheck"]["decision"] == "refer"
    assert cpty.cards["precheck"]["projected_util"] == "0.8234"
    assert cpty.ask_prompt == hero["UC-CPTY-LIMIT"]["question"]

    credit = credit_dashboard()
    assert credit.cards["explain_decision"]["decision"] == "refer"
    assert credit.cards["explain_decision"]["app_id"] == "APP-5500"
    assert credit.ask_prompt == hero["UC-CREDIT-DECISION"]["question"]

    funding = funding_dashboard()
    assert funding.cards["placement"]["decision"] == "place_overnight"
    assert funding.metrics[1].value == "1.2195"  # LCR

    fx = fx_pnl_dashboard()
    assert fx.metrics[0].value == "-1200000.00"
    assert fx.cards["explain_move"]["attribution"]["realized"] == "-450000.00"
    assert fx.cards["explain_move"]["attribution"]["unrealized_mtm_change"] == "-820000.00"
    assert fx.cards["explain_move"]["attribution"]["carry"] == "70000.00"
    assert fx.cards["explain_move"]["recon_status"] == "break_suspected_double_count"


@pytest.mark.unit
def test_bi_api_serves_aligned_today() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/v1/bi/today")
    assert resp.status_code == 200
    body = resp.json()
    tiles = {t["use_case_id"]: t for t in body["tiles"]}
    assert tiles["UC-CPTY-LIMIT"]["primary_metric"]["value"] == "0.8234"
    assert tiles["UC-FX-DAILY-PNL"]["primary_metric"]["value"] == "-1200000.00"

    cpty = client.get("/api/v1/bi/use-cases/UC-CPTY-LIMIT").json()
    assert cpty["cards"]["precheck"]["decision"] == "refer"
    assert cpty["cards"]["precheck"]["headroom_aed"] == "8827500.00"

    status = client.get("/api/v1/bi/status").json()
    assert status["ready"] is True
    # Prefer DuckDB gold when WS-B has run; fixtures otherwise.
    assert status["data_source"] in {"fixture", "duckdb-gold"}
