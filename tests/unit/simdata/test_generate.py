"""Unit tests for Workstream A simdata generators."""

from __future__ import annotations

import json
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

from data360.domain.ids import DEMO_SEED, GOLDEN_COUNTERPARTIES
from data360.simdata.constants import PROFILES
from data360.simdata.defects import DEFECTS
from data360.simdata.ground_truth import build_ground_truth
from data360.simdata.pipeline import generate_all


@pytest.mark.unit
def test_smoke_generate_is_deterministic(tmp_path: Path) -> None:
    generate_all(tmp_path / "a", profile="smoke")
    generate_all(tmp_path / "b", profile="smoke")
    man_a = json.loads((tmp_path / "a" / "sources" / "MANIFEST.json").read_text())
    man_b = json.loads((tmp_path / "b" / "sources" / "MANIFEST.json").read_text())
    assert man_a["seed"] == DEMO_SEED == man_b["seed"]
    assert man_a["sizes"] == man_b["sizes"] == PROFILES["smoke"]
    # File bytes for a core CSV must match across runs
    rel = "sources/finmechanics_fmc/deals.csv"
    assert (tmp_path / "a" / rel).read_bytes() == (tmp_path / "b" / rel).read_bytes()
    assert man_a["defect_count"] == len(DEFECTS)


@pytest.mark.unit
def test_smoke_injects_hero_defects_and_aliases(tmp_path: Path) -> None:
    generate_all(tmp_path, profile="smoke")
    deals = (tmp_path / "sources" / "finmechanics_fmc" / "deals.csv").read_text()
    assert "FMC-FXS-88021" in deals
    assert "BNKX" in deals
    mt5 = (tmp_path / "sources" / "metatrader5" / "fx_trades.csv").read_text()
    assert "MT5-991002" in mt5
    assert "BX_DXB" in mt5
    customers = (tmp_path / "sources" / "flexcube" / "customer_master.csv").read_text()
    assert "CUST_8821" in customers
    csa = (tmp_path / "sources" / "collateral_csa" / "csa_schedule.csv").read_text()
    assert "CSA-BNKX-001" in csa
    # threshold column empty for Bank X row
    bank_x_line = next(ln for ln in csa.splitlines() if "CSA-BNKX-001" in ln)
    assert bank_x_line.split(",")[2] == ""
    tradenet = (tmp_path / "sources" / "tradenet" / "trades.csv").read_text()
    assert "TN-ORPHAN-77" in tradenet
    assert "CUST_MISSING_00" in tradenet
    for aliases in GOLDEN_COUNTERPARTIES.values():
        assert aliases


@pytest.mark.unit
def test_manifest_lists_defects_and_files(tmp_path: Path) -> None:
    result = generate_all(tmp_path, profile="smoke")
    man = json.loads((tmp_path / result["manifest"]).read_text())
    assert man["defect_count"] >= 10
    ids = {d["id"] for d in man["defects"]}
    assert "DEF-ID-MISMATCH-BANKX" in ids
    assert "DEF-DUP-FXSWAP-BANKX" in ids
    assert "DEF-CSA-MISSING-THRESHOLD" in ids
    systems = {s["id"] for s in man["systems"]}
    assert "finmechanics_fmc" in systems
    assert "bloomberg_ice" in systems
    assert man["ground_truth"].endswith("hero_scenarios.json")


@pytest.mark.unit
def test_documents_include_v1_v2_and_conflict(tmp_path: Path) -> None:
    generate_all(tmp_path, profile="smoke")
    docs = tmp_path / "docs"
    v1 = docs / "policies" / "counterparty_limit_framework_v1.pdf"
    v2 = docs / "policies" / "counterparty_limit_framework_v2.docx"
    desk = docs / "guidelines" / "dxb_fx_desk_limit_note.txt"
    assert v1.is_file() and v1.read_bytes()[:4] == b"%PDF"
    assert v2.is_file()
    with zipfile.ZipFile(v2) as zf:
        assert "word/document.xml" in zf.namelist()
    text = desk.read_text()
    assert "85%" in text
    v2_txt = (docs / "policies" / "counterparty_limit_framework_v2.txt").read_text()
    assert "80%" in v2_txt
    assert "SUPERSEDED" in v1.read_bytes().decode("latin-1", errors="ignore")


@pytest.mark.unit
def test_ground_truth_hero_utilization_near_82_percent() -> None:
    gt = build_ground_truth()
    uc1 = gt["scenarios"]["UC-CPTY-LIMIT"]["expected"]
    util = Decimal(uc1["limit_utilization"])
    assert Decimal("0.80") <= util < Decimal("1.00")
    assert abs(util - Decimal("0.82")) < Decimal("0.01")
    assert uc1["decision"] == "refer"
    assert Decimal(uc1["available_headroom_aed"]) > 0
    lcr = Decimal(gt["scenarios"]["UC-FUNDING-LIQUIDITY"]["expected"]["lcr_ratio"])
    assert lcr > Decimal("1.10")
    pnl = Decimal(gt["scenarios"]["UC-FX-DAILY-PNL"]["expected"]["daily_pnl_aed"])
    assert pnl == Decimal("-1200000.00")


@pytest.mark.unit
def test_cli_smoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from data360.simdata.__main__ import main

    rc = main(["--profile", "smoke", "--data-root", str(tmp_path), "--json"])
    assert rc == 0
    assert (tmp_path / "sources" / "MANIFEST.json").is_file()
