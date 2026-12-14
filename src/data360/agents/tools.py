"""Bounded agent tools — no arbitrary SQL writes or shell execution."""

from __future__ import annotations

from typing import Any

from data360.domain.ids import DEMO_AS_OF, GOLDEN_COUNTERPARTIES

# Allow-listed tool implementations only.
BOUNDED_TOOL_NAMES = frozenset(
    {
        "get_trade_positions",
        "flag_duplicate_booking",
        "request_trade_amend",
        "get_nostro_balances",
        "get_funding_gap_ladder",
        "propose_placement",
        "get_report_pack",
        "publish_report_draft",
        "get_limit_headroom",
        "get_csa_collateral",
        "request_temp_excess",
        "get_daily_pnl",
        "get_pnl_attribution",
        "get_mid_rates",
        "flag_stale_snapshot",
        "get_dq_summary",
        "propose_dq_rule",
        "get_lineage_fragment",
        "impact_analysis",
        "propose_field_mapping",
        "apply_mapping_draft",
    }
)


class ToolDeniedError(PermissionError):
    pass


def run_tool(name: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a bounded tool. Raises ToolDeniedError for unknown tools."""
    if name not in BOUNDED_TOOL_NAMES:
        raise ToolDeniedError(f"Tool '{name}' is not on the allow-list (no shell/SQL writes).")
    args = args or {}
    handler = _HANDLERS[name]
    return handler(args)


def _get_trade_positions(args: dict[str, Any]) -> dict[str, Any]:
    cpty = args.get("counterparty_id", "CPTY-BANKX-001")
    return {
        "as_of": DEMO_AS_OF,
        "counterparty_id": cpty,
        "aliases": GOLDEN_COUNTERPARTIES.get(cpty, []),
        "positions": [
            {
                "trade_id": "FMC-FX-10021",
                "system": "FMC",
                "instrument": "USD/AED swap",
                "notional_usd": "10000000",
                "mtm_aed": "-420000",
            },
            {
                "trade_id": "MT5-FX-8821",
                "system": "MT5",
                "instrument": "USD/AED swap",
                "notional_usd": "10000000",
                "mtm_aed": "-418500",
                "note": "Suspected duplicate of FMC-FX-10021",
            },
        ],
    }


def _flag_duplicate_booking(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "flagged": True,
        "pair": ["FMC-FX-10021", "MT5-FX-8821"],
        "confidence": "high",
        "reason": "Same notional, value date and Bank X aliases CUST_8821/BX_DXB/BNKX",
        "trade_ref": args.get("trade_ref", "FMC-FX-10021"),
    }


def _request_trade_amend(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "queued": True,
        "trade_id": args.get("trade_id", "MT5-FX-8821"),
        "reason": args.get("reason", "Cancel duplicate booking"),
        "requires_approval": True,
    }


def _get_nostro_balances(_args: dict[str, Any]) -> dict[str, Any]:
    return {
        "as_of": DEMO_AS_OF,
        "balances": [
            {"ccy": "AED", "balance": "185000000", "account": "NOSTRO-AED-001"},
            {"ccy": "USD", "balance": "42000000", "account": "NOSTRO-USD-001"},
        ],
    }


def _get_funding_gap_ladder(_args: dict[str, Any]) -> dict[str, Any]:
    return {
        "as_of": DEMO_AS_OF,
        "ladder": [
            {"tenor": "ON", "gap_aed": "-12000000"},
            {"tenor": "1W", "gap_aed": "8500000"},
            {"tenor": "1M", "gap_aed": "22000000"},
        ],
        "recommendation": "Place AED surplus 1W; cover ON gap via MM borrow",
    }


def _propose_placement(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "proposal": "Place AED 20M overnight with Bank Y",
        "ccy": args.get("ccy", "AED"),
        "amount": args.get("amount", "20000000"),
        "requires_approval": True,
    }


def _get_report_pack(_args: dict[str, Any]) -> dict[str, Any]:
    return {
        "report": "LCR evidence pack",
        "lcr_headroom": "0.12",
        "dp_versions": ["DP-CASH-NOSTRO@1.2", "DP-SECURITIES-HQLA@1.0"],
        "as_of": DEMO_AS_OF,
    }


def _publish_report_draft(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "draft_id": "RPT-LCR-2026-12-14",
        "status": "pending_approval",
        "title": args.get("title", "LCR daily pack"),
        "requires_approval": True,
    }


def _get_limit_headroom(args: dict[str, Any]) -> dict[str, Any]:
    cpty = args.get("counterparty_id", "CPTY-BANKX-001")
    return {
        "counterparty_id": cpty,
        "limit_usd": "50000000",
        "exposure_usd": "41000000",
        "utilization": "0.82",
        "headroom_usd": "9000000",
        "decision_hint": "refer",
        "as_of": DEMO_AS_OF,
    }


def _get_csa_collateral(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "counterparty_id": args.get("counterparty_id", "CPTY-BANKX-001"),
        "threshold_usd": "5000000",
        "posted_usd": "2500000",
        "missing_threshold_flag": False,
    }


def _request_temp_excess(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "request_id": "TMP-XCESS-001",
        "counterparty_id": args.get("counterparty_id", "CPTY-BANKX-001"),
        "amount_usd": args.get("amount_usd", "10000000"),
        "requires_approval": True,
    }


def _get_daily_pnl(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "desk": args.get("desk", "USD/AED"),
        "realized_aed": "-350000",
        "unrealized_aed": "-850000",
        "daily_pnl_aed": "-1200000",
        "as_of": DEMO_AS_OF,
    }


def _get_pnl_attribution(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "desk": args.get("desk", "USD/AED"),
        "factors": [
            {"name": "FX spot move", "aed": "-780000"},
            {"name": "Carry", "aed": "45000"},
            {"name": "Residual / Other", "aed": "-465000"},
        ],
        "valuation_run_id": "VAL-2026-12-14-EOD",
    }


def _get_mid_rates(_args: dict[str, Any]) -> dict[str, Any]:
    return {
        "as_of": DEMO_AS_OF,
        "pairs": {
            "USD/AED": "3.6725",
            "EUR/AED": "3.9810",
            "GBP/AED": "4.6520",
            "USD/SAR": "3.7505",
            "USD/INR": "83.9200",
        },
        "sources": ["Bloomberg", "ICE"],
    }


def _flag_stale_snapshot(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "pair": args.get("pair", "USD/INR"),
        "stale": True,
        "age_minutes": 47,
        "sla_minutes": 15,
    }


def _get_dq_summary(_args: dict[str, Any]) -> dict[str, Any]:
    """Prefer live lakehouse DQ; fall back to demo defaults if lake not seeded."""
    try:
        from data360.lakehouse.quality import QualityService
        from data360.lakehouse.runner import last_run
        from data360.lakehouse.store import DeltaLiteStore

        scorecard = QualityService(DeltaLiteStore()).scorecard()
        quarantined = (
            int(sum(scorecard.quarantine_counts.values())) if scorecard.quarantine_counts else 0
        )
        run = last_run()
        if run is not None:
            silver = (run.layers or {}).get("silver")
            if silver is not None and getattr(silver, "quarantined", None) is not None:
                quarantined = int(silver.quarantined)
        by_layer = {
            layer: float(score) for layer, score in (scorecard.by_layer or {}).items()
        }
        if not by_layer:
            by_layer = {"silver": float(scorecard.overall_score)}
        return {
            "overall": float(scorecard.overall_score),
            "quarantine_rows": quarantined,
            "layers": by_layer,
            "source": "lakehouse",
        }
    except Exception:
        return {
            "overall": 0.9156,
            "quarantine_rows": 215,
            "layers": {"silver": 0.9156},
            "source": "demo_fallback",
        }


def _propose_dq_rule(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "proposed_rule": args.get("name", "no_null_golden_cpty"),
        "requires_approval": True,
        "target_connector": "informatica-idq",
    }


def _get_lineage_fragment(args: dict[str, Any]) -> dict[str, Any]:
    ref = args.get("ref", "DP-TRADE-POSITIONS")
    return {
        "ref": ref,
        "upstream": ["bronze.fmc_trades", "bronze.mt5_trades"],
        "downstream": ["DP-FX-DAILY-PNL", "CTX-CPTY-LIMIT-001"],
    }


def _impact_analysis(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "change": args.get("change", "rename mtm_aed"),
        "impacted": ["DP-FX-DAILY-PNL", "agent-portfolio-intelligence", "CTX-FX-DAILY-PNL-001"],
    }


def _propose_field_mapping(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "source_system": args.get("source_system", "Flexcube"),
        "mappings": [
            {"source": "CUST_8821", "target": "CPTY-BANKX-001", "confidence": "high"},
            {"source": "LIM_AMT", "target": "limit_amount", "confidence": "high"},
        ],
    }


def _apply_mapping_draft(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "draft_id": "MAP-FLEX-001",
        "status": "pending_approval",
        "requires_approval": True,
        "source_system": args.get("source_system", "Flexcube"),
    }


_HANDLERS = {
    "get_trade_positions": _get_trade_positions,
    "flag_duplicate_booking": _flag_duplicate_booking,
    "request_trade_amend": _request_trade_amend,
    "get_nostro_balances": _get_nostro_balances,
    "get_funding_gap_ladder": _get_funding_gap_ladder,
    "propose_placement": _propose_placement,
    "get_report_pack": _get_report_pack,
    "publish_report_draft": _publish_report_draft,
    "get_limit_headroom": _get_limit_headroom,
    "get_csa_collateral": _get_csa_collateral,
    "request_temp_excess": _request_temp_excess,
    "get_daily_pnl": _get_daily_pnl,
    "get_pnl_attribution": _get_pnl_attribution,
    "get_mid_rates": _get_mid_rates,
    "flag_stale_snapshot": _flag_stale_snapshot,
    "get_dq_summary": _get_dq_summary,
    "propose_dq_rule": _propose_dq_rule,
    "get_lineage_fragment": _get_lineage_fragment,
    "impact_analysis": _impact_analysis,
    "propose_field_mapping": _propose_field_mapping,
    "apply_mapping_draft": _apply_mapping_draft,
}
