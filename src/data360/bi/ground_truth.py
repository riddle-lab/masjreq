"""Load Workstream A hero scenario ground truth for BI fixture alignment."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from data360.config.settings import get_settings

# Embedded fallback matching data/ground_truth/hero_scenarios.json (WS-A).
# Kept so BI works even if the JSON is not checked out yet.
EMBEDDED_HERO: dict[str, Any] = {
    "as_of": "2026-12-14T00:00:00Z",
    "fx": {"USD_AED": "3.6725"},
    "scenarios": {
        "UC-CPTY-LIMIT": {
            "question": "New USD 10M FX swap with Bank X: is there limit headroom?",
            "counterparty_golden_id": "CPTY-BANKX-001",
            "aliases": ["CUST_8821", "BX_DXB", "BNKX"],
            "proposed_trade": {
                "product": "FX_SWAP",
                "pair": "USD/AED",
                "notional_usd": "10000000",
                "notional_aed": "36725000.00",
                "pfe_factor": "0.10",
                "incremental_pfe_aed": "3672500.00",
                "duplicate_raw_ids": ["FMC-FXS-88021", "MT5-991002"],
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
            "question": "Is CUST-RET-5501 eligible for an AED 250k personal loan?",
            "customer_id": "CUST-RET-5501",
            "flexcube_id": "CUST_5501",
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
            "question": "AED surplus at maturity — place it, hold it, or fund a gap?",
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
            "question": "Why did USD/AED desk PnL move -1.2M AED today?",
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


def hero_scenarios_path(data_root: Path | None = None) -> Path:
    root = data_root if data_root is not None else Path(get_settings().data_root)
    return root / "ground_truth" / "hero_scenarios.json"


@lru_cache(maxsize=4)
def load_hero_scenarios(data_root_str: str | None = None) -> dict[str, Any]:
    """Return WS-A hero JSON; file wins over embedded copy when present."""
    path = (
        Path(data_root_str) / "ground_truth" / "hero_scenarios.json"
        if data_root_str
        else hero_scenarios_path()
    )
    if path.is_file():
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    return EMBEDDED_HERO


def clear_hero_cache() -> None:
    load_hero_scenarios.cache_clear()


def scenario(uc_id: str) -> dict[str, Any]:
    data = load_hero_scenarios()
    scenarios = data.get("scenarios") or {}
    if uc_id not in scenarios:
        raise KeyError(f"Missing hero scenario for {uc_id}")
    return scenarios[uc_id]


def fx_usd_aed() -> str:
    return str(load_hero_scenarios().get("fx", {}).get("USD_AED", "3.6725"))
