"""Hero answers must match WS-A ground truth numbers."""

from __future__ import annotations

from decimal import Decimal

import pytest

from data360.contexts.gold_fixtures import (
    counterparty_exposure,
    credit_application,
    funding_liquidity,
    fx_desk_pnl,
    proposed_fx_swap_incremental,
)
from data360.contexts.runtime.evaluators import (
    evaluate_cpty_limit,
    evaluate_credit,
    evaluate_funding,
    evaluate_fx_pnl,
)


@pytest.mark.unit
def test_bank_x_utilization_matches_ground_truth() -> None:
    base = counterparty_exposure("CPTY-BANKX-001")
    incr = proposed_fx_swap_incremental(Decimal("10000000"))
    assert incr["incremental_exposure_aed"] == Decimal("3672500.00")
    expected = base["expected"]
    assert expected["limit_utilization"] == "0.8234"
    assert expected["available_headroom_aed"] == "8827500.00"
    assert expected["decision"] == "refer"

    result = evaluate_cpty_limit(
        "New USD 10M FX swap with Bank X: is there limit headroom?"
    )
    assert result["decision"] == "refer"
    util = next(m for m in result["metrics"] if m.id == "limit_utilization")
    assert util.value == "0.8234"
    headroom = next(m for m in result["metrics"] if m.id == "available_headroom")
    assert headroom.value == "8827500.00"


@pytest.mark.unit
def test_credit_refer_for_missing_employment() -> None:
    row = credit_application("CUST-RET-5501")
    assert row["employment_status"] is None
    assert row["bureau_score"] == 710
    assert row["dti"] == Decimal("0.38")
    result = evaluate_credit("Is CUST-RET-5501 eligible for an AED 250k personal loan?")
    assert result["decision"] == "refer"


@pytest.mark.unit
def test_funding_place_overnight_lcr() -> None:
    row = funding_liquidity()
    assert row["lcr"] == Decimal("1.2195")
    assert row["action"] == "place_overnight"
    result = evaluate_funding("AED surplus at maturity — place it, hold it, or fund a gap?")
    assert result["decision"] == "place_overnight"


@pytest.mark.unit
def test_fx_pnl_negative_1_2m() -> None:
    row = fx_desk_pnl()
    assert row["daily_pnl_aed"] == Decimal("-1200000.00")
    assert row["recon_status"] == "break_suspected_double_count"
    result = evaluate_fx_pnl("Why did USD/AED desk PnL move -1.2M AED today?")
    assert result["decision"] == "escalate"
    pnl = next(m for m in result["metrics"] if m.id == "daily_pnl")
    assert pnl.value == "-1200000.00"
