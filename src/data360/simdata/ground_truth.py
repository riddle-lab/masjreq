"""Hero-scenario ground truth for downstream verification."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from data360.simdata.constants import AS_OF, HERO_NOTIONAL_AED, HERO_NOTIONAL_USD, USD_AED
from data360.simdata.writers import write_json

# Locked numbers consistent with Flexcube ELCM + CSA + FMC hero trade injections.
BANK_X_LIMIT_AED = Decimal("50000000.00")
BANK_X_MTM_AED = Decimal("32500000.00")
BANK_X_PFE_AED = Decimal("10000000.00")
BANK_X_COLLATERAL_AED = Decimal("5000000.00")
# Net before new deal = 32.5M + 10M - 5M = 37.5M → utilization 75%
BANK_X_NET_BEFORE = BANK_X_MTM_AED + BANK_X_PFE_AED - BANK_X_COLLATERAL_AED
# New USD 10M FX swap incremental PFE at 0.10 → +3,672,500 AED
HERO_PFE_ADD_AED = (HERO_NOTIONAL_AED * Decimal("0.10")).quantize(Decimal("0.01"))
BANK_X_NET_AFTER = BANK_X_NET_BEFORE + HERO_PFE_ADD_AED
BANK_X_UTIL_AFTER = (BANK_X_NET_AFTER / BANK_X_LIMIT_AED).quantize(Decimal("0.0001"))
BANK_X_HEADROOM_AFTER = (BANK_X_LIMIT_AED - BANK_X_NET_AFTER).quantize(Decimal("0.01"))


def build_ground_truth() -> dict[str, Any]:
    return {
        "as_of": AS_OF,
        "fx": {"USD_AED": str(USD_AED)},
        "scenarios": {
            "UC-CPTY-LIMIT": {
                "question": "New USD 10M FX swap with Bank X: is there limit headroom?",
                "counterparty_golden_id": "CPTY-BANKX-001",
                "aliases": ["CUST_8821", "BX_DXB", "BNKX"],
                "proposed_trade": {
                    "product": "FX_SWAP",
                    "pair": "USD/AED",
                    "notional_usd": str(HERO_NOTIONAL_USD),
                    "notional_aed": str(HERO_NOTIONAL_AED),
                    "pfe_factor": "0.10",
                    "incremental_pfe_aed": str(HERO_PFE_ADD_AED),
                    "duplicate_raw_ids": ["FMC-FXS-88021", "MT5-991002"],
                },
                "inputs": {
                    "limit_aed": str(BANK_X_LIMIT_AED),
                    "mtm_aed": str(BANK_X_MTM_AED),
                    "pfe_aed_current": str(BANK_X_PFE_AED),
                    "collateral_aed": str(BANK_X_COLLATERAL_AED),
                    "net_exposure_before_aed": str(BANK_X_NET_BEFORE),
                    "utilization_before": str(
                        (BANK_X_NET_BEFORE / BANK_X_LIMIT_AED).quantize(Decimal("0.0001"))
                    ),
                },
                "expected": {
                    "net_exposure_after_aed": str(BANK_X_NET_AFTER),
                    "limit_utilization": str(BANK_X_UTIL_AFTER),
                    "available_headroom_aed": str(BANK_X_HEADROOM_AFTER),
                    "decision": "refer",
                    "decision_rationale": (
                        "Utilization ~82% falls in enterprise refer band [80%, 100%] "
                        "per KP-CPTY-LIMIT-HEADROOM / Counterparty Limit Framework v2. "
                        "Desk note 85% threshold is a known conflict and must not win."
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
                    "lcr_ratio": str(
                        (Decimal("176825000") / Decimal("145000000")).quantize(Decimal("0.0001"))
                    ),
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
        "document_conflicts": [
            {
                "id": "CONF-LIMIT-THRESHOLD",
                "topic": "limit_refer_threshold",
                "authoritative": "docs/policies/counterparty_limit_framework_v2.docx",
                "conflicting": "docs/guidelines/dxb_fx_desk_limit_note.txt",
                "detail": "Enterprise refer at 80% vs desk note 85%.",
            },
            {
                "id": "CONF-POLICY-VERSION",
                "topic": "superseded_policy",
                "authoritative": "docs/policies/counterparty_limit_framework_v2.docx",
                "conflicting": "docs/policies/counterparty_limit_framework_v1.pdf",
                "detail": "v1 superseded; change monitoring should detect fingerprint delta.",
            },
            {
                "id": "CONF-DTI-THRESHOLD",
                "topic": "personal_loan_dti",
                "authoritative": "docs/policies/credit_decision_policy.docx",
                "conflicting": "docs/guidelines/personal_loan_branch_flyer_outdated.txt",
                "detail": "Approve DTI ≤ 0.45 vs outdated flyer 0.50.",
            },
            {
                "id": "CONF-OWNERSHIP-LIMIT-POL",
                "topic": "policy_ownership",
                "detail": (
                    "Treasury Risk owns v2; Market Risk owned v1; regulatory memo still "
                    "lists Market Risk — overlapping ownership for KP conflict demo."
                ),
            },
        ],
    }


def write_ground_truth(root: Path) -> str:
    payload = build_ground_truth()
    path = root / "ground_truth" / "hero_scenarios.json"
    write_json(path, payload)
    return str(path.relative_to(root)).replace("\\", "/")
