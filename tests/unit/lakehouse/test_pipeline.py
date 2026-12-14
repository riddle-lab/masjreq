"""Workstream B — medallion pipeline and API tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.lakehouse.id_resolution import resolve_counterparty_id
from data360.lakehouse.registry import catalog, get_product
from data360.lakehouse.runner import load_pipeline_definition, run_pipeline
from data360.lakehouse.store import DeltaLiteStore


@pytest.fixture()
def lake_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Isolate lake/runtime under tmp while reading committed WS-A sources."""
    data = tmp_path / "data"
    # Symlink committed sources/docs/ground_truth into temp data root.
    repo_data = Path.cwd() / "data"
    data.mkdir()
    for name in ("sources", "docs", "ground_truth"):
        src = repo_data / name
        if src.exists():
            (data / name).symlink_to(src.resolve())
    monkeypatch.setenv("DATA360_DATA_ROOT", str(data))
    # Clear settings cache
    from data360.config import settings as settings_mod

    settings_mod.get_settings.cache_clear()
    return data


@pytest.mark.unit
def test_id_resolution_aliases() -> None:
    assert resolve_counterparty_id("BNKX") == "CPTY-BANKX-001"
    assert resolve_counterparty_id("BX_DXB") == "CPTY-BANKX-001"
    assert resolve_counterparty_id("CUST_8821") == "CPTY-BANKX-001"
    assert resolve_counterparty_id("CUST_5501") == "CUST-RET-5501"


@pytest.mark.unit
def test_pipeline_definition_dag() -> None:
    definition = load_pipeline_definition()
    assert definition.id == "medallion-mashreq"
    assert len(definition.stages) == 3
    assert {e["from"] for e in definition.edges} == {"bronze.ingest", "silver.harmonize"}


@pytest.mark.unit
def test_dp_registry_covers_hero_products() -> None:
    ids = {p.id for p in catalog()}
    for required in (
        "DP-LIMIT-MASTER",
        "DP-TRADE-POSITIONS",
        "DP-COLLATERAL-CSA",
        "DP-CPTY-EXPOSURE",
        "DP-FX-DAILY-PNL",
        "DP-TREASURY-360",
        "DP-LIQUIDITY-METRICS",
        "DP-APPLICATION",
    ):
        assert required in ids
    assert get_product("DP-LIMIT-MASTER") is not None


@pytest.mark.unit
def test_run_all_produces_layers_and_hero_exposure(lake_env: Path) -> None:
    run = run_pipeline("all")
    assert run.status == "succeeded"
    assert set(run.layers) >= {"bronze", "silver", "gold"}
    assert run.layers["bronze"].tables_written >= 10
    assert run.layers["silver"].dq_score is not None

    store = DeltaLiteStore()
    exposure = store.read_rows("gold", "dp_cpty_exposure")
    bankx = next(r for r in exposure if r["golden_id"] == "CPTY-BANKX-001")
    assert bankx["utilization"] == "0.8234"
    assert bankx["available_headroom_aed"] == "8827500.00"

    pnl = store.read_rows("gold", "dp_fx_daily_pnl")
    assert pnl[0]["daily_pnl_aed"] == "-1200000.00"
    assert pnl[0]["realized_aed"] == "-450000.00"
    assert pnl[0]["unrealized_aed"] == "-820000.00"
    assert pnl[0]["carry_aed"] == "70000.00"

    liq = store.read_rows("gold", "dp_liquidity_metrics")
    assert liq[0]["value"] == "1.2195"

    # WS-E BI seam tables (parquet + exact DuckDB relation names)
    tiles = store.read_rows("gold", "gold_bi_today_tiles")
    by_uc = {t["use_case_id"]: t for t in tiles}
    assert by_uc["UC-CPTY-LIMIT"]["value"] == "0.8234"
    assert by_uc["UC-FX-DAILY-PNL"]["value"] == "-1200000.00"
    assert by_uc["UC-FUNDING-LIQUIDITY"]["value"] == "126250000.00"

    metrics = {m["id"]: m for m in store.read_rows("gold", "gold_bi_metrics")}
    assert metrics["cpty_util"]["value"] == "0.8234"
    assert metrics["cpty_headroom"]["value"] == "8827500.00"
    assert metrics["lcr"]["value"] == "1.2195"
    assert metrics["fx_pnl"]["value"] == "-1200000.00"

    duck_tables = {row[0] for row in store.connect().execute("SHOW TABLES").fetchall()}
    assert "gold_bi_today_tiles" in duck_tables
    assert "gold_bi_metrics" in duck_tables
    duck_util = (
        store.connect()
        .execute("SELECT value FROM gold_bi_today_tiles WHERE use_case_id = 'UC-CPTY-LIMIT'")
        .fetchone()[0]
    )
    assert str(duck_util) == "0.8234"

    # Delta-lite versioning
    assert store.current_version("gold", "dp_cpty_exposure") >= 0
    v0 = store.read_rows("gold", "dp_cpty_exposure", version=0)
    assert v0


@pytest.mark.unit
def test_lakehouse_api_after_run(lake_env: Path) -> None:
    run_pipeline("all")
    client = TestClient(create_app())
    status = client.get("/api/v1/lakehouse/status").json()
    assert status["ready"] is True
    assert status["layers"]["gold"]["table_count"] >= 5

    products = client.get("/api/v1/lakehouse/data-products").json()
    assert any(p["id"] == "DP-TREASURY-360" for p in products)

    detail = client.get("/api/v1/lakehouse/data-products/DP-CPTY-EXPOSURE").json()
    assert detail["id"] == "DP-CPTY-EXPOSURE"
    assert detail["preview"]

    quality = client.get("/api/v1/lakehouse/quality").json()
    assert "scorecard" in quality
    assert quality["connector_slots"]

    lineage = client.get("/api/v1/lakehouse/lineage").json()
    assert lineage["nodes"]
    assert lineage["edges"]

    tables = client.get("/api/v1/lakehouse/tables?layer=silver").json()
    assert any(t["name"] == "counterparty_golden" for t in tables)

    # Ground-truth file still reachable for integrator
    gt = json.loads((Path.cwd() / "data/ground_truth/hero_scenarios.json").read_text())
    assert "UC-CPTY-LIMIT" in gt["scenarios"]
