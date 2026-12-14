"""Deterministic gold-layer fixtures aligned to WS-A hero_scenarios.json.

Source of truth: data/ground_truth/hero_scenarios.json (Workstream A).
When that file is present we load it; otherwise we use the same embedded numbers
so this workstream stays demo-ready before integration.
"""

from __future__ import annotations

import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from data360.config.settings import get_settings
from data360.domain.ids import DEMO_AS_OF, GOLDEN_COUNTERPARTIES

USD_AED = Decimal("3.6725")


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


@lru_cache
def load_hero_scenarios() -> dict[str, Any]:
    """Load WS-A ground truth when available; else embedded fallback."""
    root = Path(get_settings().data_root)
    path = root / "ground_truth" / "hero_scenarios.json"
    if path.exists():
        return json.loads(path.read_text())
    return _EMBEDDED_HERO


# Embedded copy of WS-A hero_scenarios.json (numbers must stay in lockstep).
_EMBEDDED_HERO: dict[str, Any] = {
    "as_of": DEMO_AS_OF,
    "fx": {"USD_AED": "3.6725"},
    "scenarios": {
        "UC-CPTY-LIMIT": {
            "counterparty_golden_id": "CPTY-BANKX-001",
            "proposed_trade": {
                "notional_usd": "10000000",
                "notional_aed": "36725000.00",
                "pfe_factor": "0.10",
                "incremental_pfe_aed": "3672500.00",
            },
            "inputs": {
                "limit_aed": "50000000.00",
                "mtm_aed": "32500000.00",
                "pfe_aed_current": "10000000.00",
                "collateral_aed": "5000000.00",
                "net_exposure_before_aed": "37500000.00",
                "utilization_before": "0.7500",
            },
            "expected": {
                "net_exposure_after_aed": "41172500.00",
                "limit_utilization": "0.8234",
                "available_headroom_aed": "8827500.00",
                "decision": "refer",
                "decision_rationale": (
                    "Utilization ~82% falls in enterprise refer band [80%, 100%] per "
                    "KP-CPTY-LIMIT-HEADROOM / Counterparty Limit Framework v2. Desk note "
                    "85% threshold is a known conflict and must not win."
                ),
                "kp_ids": [
                    "KP-CPTY-LIMIT-HEADROOM",
                    "KP-CPTY-EXPOSURE-MTM-PFE",
                    "KP-CPTY-COLLATERAL-CSA",
                ],
                "dp_ids": [
                    "DP-LIMIT-MASTER",
                    "DP-TRADE-POSITIONS",
                    "DP-COLLATERAL-CSA",
                    "DP-MARKET-DATA",
                ],
            },
        },
        "UC-CREDIT-DECISION": {
            "customer_id": "CUST-RET-5501",
            "application_id": "APP-5500",
            "inputs": {
                "amount_aed": "250000.00",
                "income_monthly_aed": "18000.00",
                "dti_internal": "0.38",
                "bureau_score": "710",
                "internal_score": "735",
                "employment_status": None,
                "fraud_flags": [],
            },
            "expected": {
                "decision": "refer",
                "decision_rationale": (
                    "Scores and DTI pass approve band but employment_status is missing "
                    "→ Refer per KP-CREDIT-DECISION / credit decision policy."
                ),
                "kp_ids": [
                    "KP-CREDIT-DECISION",
                    "KP-CREDIT-RISK-THRESHOLDS",
                    "KP-CREDIT-PRODUCT-PERSONAL-LOAN",
                    "KP-CREDIT-EXCEPTION-MANUAL-REVIEW",
                ],
            },
        },
        "UC-FUNDING-LIQUIDITY": {
            "inputs": {
                "nostro_aed": "126250000.00",
                "gl_cash_aed": "125000000.00",
                "nostro_gl_break_aed": "1250000.00",
                "hqla_aed": "176825000.00",
                "net_outflows_30d_aed": "145000000.00",
                "lcr_ratio": "1.2195",
                "policy_minimum": "1.00",
                "buffer_target": "1.10",
            },
            "expected": {
                "lcr_ratio": "1.2195",
                "lcr_vs_buffer": "above_buffer",
                "action": "place_overnight",
                "decision_rationale": (
                    "LCR ~1.22 ≥ 1.10 buffer and AED surplus available; place overnight "
                    "with approved counterparty after line check. Flag nostro/GL break "
                    "AED 1.25m for ops but it does not alone block placement."
                ),
                "kp_ids": [
                    "KP-FUNDING-LIQUIDITY-PLACEMENT",
                    "KP-LIQUIDITY-RISK-POLICY",
                    "KP-FUNDING-STRATEGY-RULES",
                ],
            },
        },
        "UC-FX-DAILY-PNL": {
            "inputs": {
                "desk": "FX_DESK_DXB",
                "pair": "USD/AED",
                "realized_pnl_aed": "-450000.00",
                "unrealized_mtm_change_aed": "-820000.00",
                "carry_aed": "70000.00",
                "other_residual_aed": "0.00",
            },
            "expected": {
                "daily_pnl_aed": "-1200000.00",
                "attribution": {
                    "realized": "-450000.00",
                    "unrealized_mtm_change": "-820000.00",
                    "carry": "70000.00",
                    "other": "0.00",
                },
                "recon_status": "break_suspected_double_count",
                "double_count_trade_ids": ["FMC-FXS-PNL-DUP", "TN-FXS-PNL-DUP"],
                "decision_rationale": (
                    "Daily PnL = realized + unrealized change + carry = -1.2M AED. "
                    "Attribution pack required per POL-FX-PNL-2026. Investigate "
                    "FMC/TradeNet double-count before finalizing GL bridge."
                ),
                "kp_ids": [
                    "KP-FX-DAILY-PNL-CONTROLS",
                    "KP-FX-PNL-ATTRIBUTION",
                    "KP-FX-VALUATION-POLICY",
                ],
            },
        },
    },
}


def resolve_counterparty(name_or_id: str) -> str | None:
    needle = name_or_id.strip().lower()
    aliases = {
        "bank x": "CPTY-BANKX-001",
        "bankx": "CPTY-BANKX-001",
        "bnkx": "CPTY-BANKX-001",
        "cust_8821": "CPTY-BANKX-001",
        "bx_dxb": "CPTY-BANKX-001",
        "bank y": "CPTY-BANKY-002",
        "banky": "CPTY-BANKY-002",
        "acme": "CPTY-CORP-ACME-010",
    }
    if needle in aliases:
        return aliases[needle]
    for cpty_id, dirty in GOLDEN_COUNTERPARTIES.items():
        if needle == cpty_id.lower() or needle in {a.lower() for a in dirty}:
            return cpty_id
    if "bank x" in needle or "bankx" in needle:
        return "CPTY-BANKX-001"
    if "bank y" in needle:
        return "CPTY-BANKY-002"
    return None


def counterparty_exposure(cpty_id: str = "CPTY-BANKX-001") -> dict[str, Any]:
    scen = load_hero_scenarios()["scenarios"]["UC-CPTY-LIMIT"]
    if cpty_id != scen["counterparty_golden_id"]:
        # Minimal secondary counterparty for breach explain demos (not hero).
        return {
            "cpty_id": cpty_id,
            "legal_name": "Bank Y Ltd",
            "limit_aed": Decimal("20000000"),
            "mtm_aed": Decimal("18500000"),
            "pfe_aed": Decimal("4000000"),
            "collateral_aed": Decimal("500000"),
            "net_exposure_aed": Decimal("22000000"),
            "utilization": Decimal("1.1000"),
            "headroom_aed": Decimal("-2000000"),
            "as_of": load_hero_scenarios().get("as_of", DEMO_AS_OF),
            "query_description": (
                f"SELECT limit, mtm, pfe, collateral FROM gold WHERE cpty_id='{cpty_id}'"
            ),
            "lineage": ["DP-LIMIT-MASTER@1.0.0", "DP-TRADE-POSITIONS@1.0.0", "DP-COLLATERAL-CSA@1.0.0"],
            "hero": False,
        }

    inputs = scen["inputs"]
    expected = scen["expected"]
    net = _d(inputs["net_exposure_before_aed"])
    limit = _d(inputs["limit_aed"])
    return {
        "cpty_id": cpty_id,
        "legal_name": "Bank X PJSC",
        "limit_aed": limit,
        "mtm_aed": _d(inputs["mtm_aed"]),
        "pfe_aed": _d(inputs["pfe_aed_current"]),
        "collateral_aed": _d(inputs["collateral_aed"]),
        "net_exposure_aed": net,
        "utilization": _d(inputs["utilization_before"]),
        "headroom_aed": limit - net,
        "as_of": load_hero_scenarios().get("as_of", DEMO_AS_OF),
        "query_description": (
            "SELECT limit_aed, mtm_aed, pfe_aed, margin_held_aed FROM gold "
            f"WHERE cpty_id = '{cpty_id}' (bounded; aligned to hero_scenarios.json)"
        ),
        "lineage": list(expected.get("dp_ids", [])),
        "hero": True,
        "expected": expected,
        "proposed_trade": scen["proposed_trade"],
        "kp_ids": list(expected.get("kp_ids", [])),
        "dp_ids": list(expected.get("dp_ids", [])),
        "decision_rationale": expected["decision_rationale"],
    }


def proposed_fx_swap_incremental(notional_usd: Decimal | None = None) -> dict[str, Decimal]:
    trade = load_hero_scenarios()["scenarios"]["UC-CPTY-LIMIT"]["proposed_trade"]
    usd = _d(notional_usd if notional_usd is not None else trade["notional_usd"])
    if usd == _d(trade["notional_usd"]):
        return {
            "notional_usd": usd,
            "notional_aed": _d(trade["notional_aed"]),
            "incremental_exposure_aed": _d(trade["incremental_pfe_aed"]),
            "pfe_factor": _d(trade["pfe_factor"]),
            "usd_aed": USD_AED,
        }
    notional_aed = (usd * USD_AED).quantize(Decimal("0.01"))
    factor = _d(trade["pfe_factor"])
    return {
        "notional_usd": usd,
        "notional_aed": notional_aed,
        "incremental_exposure_aed": (notional_aed * factor).quantize(Decimal("0.01")),
        "pfe_factor": factor,
        "usd_aed": USD_AED,
    }


def credit_application(customer_id: str = "CUST-RET-5501") -> dict[str, Any]:
    scen = load_hero_scenarios()["scenarios"]["UC-CREDIT-DECISION"]
    if customer_id not in {scen["customer_id"], "CUST_5501"}:
        raise KeyError(customer_id)
    inputs = scen["inputs"]
    expected = scen["expected"]
    return {
        "customer_id": scen["customer_id"],
        "application_id": scen.get("application_id", "APP-5500"),
        "monthly_income_aed": _d(inputs["income_monthly_aed"]),
        "dti": _d(inputs["dti_internal"]),
        "bureau_score": int(inputs["bureau_score"]),
        "internal_score": int(inputs["internal_score"]),
        "requested_amount_aed": _d(inputs["amount_aed"]),
        "product": "PERSONAL_LOAN",
        "fraud_flag": bool(inputs.get("fraud_flags")),
        "employment_status": inputs.get("employment_status"),
        "as_of": load_hero_scenarios().get("as_of", DEMO_AS_OF),
        "query_description": (
            "SELECT bureau_score, income, dti, employment_status, fraud_flags FROM gold "
            "WHERE customer_id = 'CUST-RET-5501' (aligned to hero_scenarios.json)"
        ),
        "lineage": [
            "DP-CUSTOMER-PROFILE@1.0.0",
            "DP-CREDIT-BUREAU@1.0.0",
            "DP-APPLICATION@1.0.0",
            "DP-BEHAVIORAL-SIGNALS@1.0.0",
        ],
        "expected": expected,
        "kp_ids": list(expected.get("kp_ids", [])),
        "decision_rationale": expected["decision_rationale"],
    }


def funding_liquidity(currency: str = "AED") -> dict[str, Any]:
    if currency.upper() != "AED":
        raise KeyError(currency)
    scen = load_hero_scenarios()["scenarios"]["UC-FUNDING-LIQUIDITY"]
    inputs = scen["inputs"]
    expected = scen["expected"]
    nostro = _d(inputs["nostro_aed"])
    gl = _d(inputs["gl_cash_aed"])
    hqla = _d(inputs["hqla_aed"])
    outflows = _d(inputs["net_outflows_30d_aed"])
    lcr = _d(inputs["lcr_ratio"])
    buffer = _d(inputs["buffer_target"])
    surplus = nostro  # AED surplus at maturity narrative uses nostro book
    return {
        "currency": "AED",
        "nostro_aed": nostro,
        "gl_cash_aed": gl,
        "nostro_gl_break_aed": _d(inputs["nostro_gl_break_aed"]),
        "hqla_aed": hqla,
        "net_outflows_aed": outflows,
        "lcr": lcr,
        "lcr_buffer": buffer,
        "lcr_headroom": (lcr - buffer).quantize(Decimal("0.0001")),
        "net_cash_aed": surplus,
        "lcr_vs_buffer": expected["lcr_vs_buffer"],
        "action": expected["action"],
        "as_of": load_hero_scenarios().get("as_of", DEMO_AS_OF),
        "query_description": (
            "SELECT nostro, gl_cash, hqla, net_outflows_30d FROM gold "
            "WHERE currency='AED' (aligned to hero_scenarios.json)"
        ),
        "lineage": [
            "DP-CASH-NOSTRO@1.0.0",
            "DP-PAYMENT-FLOWS@1.0.0",
            "DP-SECURITIES-HQLA@1.0.0",
            "DP-BS-CASHFLOWS@1.0.0",
        ],
        "expected": expected,
        "kp_ids": list(expected.get("kp_ids", [])),
        "decision_rationale": expected["decision_rationale"],
    }


def fx_desk_pnl(desk: str = "USD/AED") -> dict[str, Any]:
    scen = load_hero_scenarios()["scenarios"]["UC-FX-DAILY-PNL"]
    inputs = scen["inputs"]
    expected = scen["expected"]
    attr = expected["attribution"]
    return {
        "desk": inputs["desk"],
        "pair": inputs["pair"],
        "daily_pnl_aed": _d(expected["daily_pnl_aed"]),
        "realized_aed": _d(inputs["realized_pnl_aed"]),
        "unrealized_mtm_change_aed": _d(inputs["unrealized_mtm_change_aed"]),
        "carry_aed": _d(inputs["carry_aed"]),
        "other_aed": _d(inputs["other_residual_aed"]),
        "attribution": [
            {"bucket": "Realized", "amount_aed": _d(attr["realized"])},
            {"bucket": "Unrealized MTM change", "amount_aed": _d(attr["unrealized_mtm_change"])},
            {"bucket": "Carry", "amount_aed": _d(attr["carry"])},
            {"bucket": "Other", "amount_aed": _d(attr["other"])},
        ],
        "valuation_run_id": "VAL-FX-20261214-EOD",
        "recon_status": expected["recon_status"],
        "double_count_trade_ids": list(expected.get("double_count_trade_ids", [])),
        "as_of": load_hero_scenarios().get("as_of", DEMO_AS_OF),
        "query_description": (
            "SELECT desk, realized, unrealized_mtm_change, carry FROM gold.fx_daily_pnl "
            "WHERE pair='USD/AED' AND as_of=demo_as_of (aligned to hero_scenarios.json)"
        ),
        "lineage": [
            "DP-FX-DAILY-PNL@1.0.0",
            "DP-FX-PNL-ATTRIBUTION@1.0.0",
            "DP-FX-VALUATION@1.0.0",
        ],
        "expected": expected,
        "kp_ids": list(expected.get("kp_ids", [])),
        "decision_rationale": expected["decision_rationale"],
    }
