"""Use-case evaluators — deterministic answers aligned to hero_scenarios.json."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from data360.contexts.gold_fixtures import (
    counterparty_exposure,
    credit_application,
    funding_liquidity,
    fx_desk_pnl,
    proposed_fx_swap_incremental,
    resolve_counterparty,
)
from data360.domain.chat import BiPayload, Evidence, MetricValue
from data360.domain.ids import DEMO_AS_OF, UseCaseId


def _money(value: Decimal | str) -> str:
    return f"{Decimal(str(value)):.2f}"


def _ratio(value: Decimal | str) -> str:
    return f"{Decimal(str(value)):.4f}"


def evaluate_cpty_limit(question: str) -> dict[str, Any]:
    cpty_id = resolve_counterparty(question) or "CPTY-BANKX-001"
    # Prefer Bank X when question mentions USD 10M / FX swap without name
    q = question.lower()
    if "bank y" in q:
        cpty_id = "CPTY-BANKY-002"
    elif any(k in q for k in ("10m", "10 m", "10000000", "fx swap", "headroom")):
        cpty_id = resolve_counterparty(question) or "CPTY-BANKX-001"

    base = counterparty_exposure(cpty_id)
    proposed = "10m" in q or "10 m" in q or "10000000" in q or "fx swap" in q
    notional_match = re.search(r"usd\s*([\d,.]+)\s*m", q)
    notional_usd = Decimal("10000000")
    if notional_match:
        notional_usd = Decimal(notional_match.group(1).replace(",", "")) * Decimal("1000000")

    if proposed and cpty_id == "CPTY-BANKX-001" and base.get("hero"):
        incr = proposed_fx_swap_incremental(notional_usd)
        expected = base["expected"]
        util = Decimal(str(expected["limit_utilization"]))
        headroom = Decimal(str(expected["available_headroom_aed"]))
        net_after = Decimal(str(expected["net_exposure_after_aed"]))
        decision = expected["decision"]
        summary = (
            f"Proposed USD {_money(incr['notional_usd'])} FX swap with {base['legal_name']} "
            f"takes limit utilization to {_ratio(util)} ({float(util)*100:.1f}%). "
            f"Available headroom after trade: AED {_money(headroom)}. Decision: {decision.upper()}."
        )
        rationale = expected["decision_rationale"]
        kp_ids = list(expected["kp_ids"])
        dp_ids = list(expected["dp_ids"])
        metrics = [
            MetricValue(
                id="limit_utilization",
                label="Limit Utilization %",
                value=_ratio(util),
                unit="ratio",
                as_of=base["as_of"],
                dp_id="DP-LIMIT-MASTER",
                formula_id="F-UTILIZATION",
            ),
            MetricValue(
                id="available_headroom",
                label="Available Headroom",
                value=_money(headroom),
                unit="money",
                currency="AED",
                as_of=base["as_of"],
                formula_id="F-HEADROOM",
            ),
            MetricValue(
                id="net_exposure_after",
                label="Net Exposure After Trade",
                value=_money(net_after),
                unit="money",
                currency="AED",
                as_of=base["as_of"],
            ),
        ]
        bi = [
            BiPayload(
                kind="table",
                title="Limit headroom decomposition",
                columns=["Item", "AED"],
                rows=[
                    ["Approved limit", _money(base["limit_aed"])],
                    ["MTM exposure", _money(base["mtm_aed"])],
                    ["PFE current", _money(base["pfe_aed"])],
                    ["Collateral", _money(base["collateral_aed"])],
                    ["Incremental PFE (proposed)", _money(incr["incremental_exposure_aed"])],
                    ["Net exposure after", _money(net_after)],
                    ["Headroom after", _money(headroom)],
                ],
            )
        ]
        evidence = [
            Evidence(kind="rule", ref="R-UTIL-REFER", snippet=rationale),
            Evidence(
                kind="query",
                ref="DP-TRADE-POSITIONS",
                snippet=base["query_description"],
            ),
            Evidence(
                kind="lineage",
                ref="hero_scenarios.json",
                snippet="UC-CPTY-LIMIT expected utilization 0.8234 → refer",
            ),
        ]
        approval = decision == "refer"
        return {
            "decision": decision,
            "summary": summary + " " + rationale,
            "metrics": metrics,
            "evidence": evidence,
            "bi": bi,
            "kp_ids": kp_ids,
            "dp_ids": dp_ids,
            "query_description": base["query_description"],
            "lineage": base["lineage"],
            "as_of": base["as_of"],
            "approval_required": approval,
            "approval_reason": "Refer-band utilization requires credit officer approval before booking"
            if approval
            else None,
            "bindings": [
                "B-MTM",
                "B-PFE",
                "B-COLLATERAL",
                "B-LIMIT",
                "B-HEADROOM",
                "B-UTIL",
            ],
        }

    # Headroom / breach without proposed trade
    util = Decimal(str(base["utilization"]))
    if util < Decimal("0.80"):
        decision = "approve"
    elif util <= Decimal("1.00"):
        decision = "refer"
    else:
        decision = "block"
    summary = (
        f"{base.get('legal_name', cpty_id)}: utilization {_ratio(util)}, "
        f"headroom AED {_money(base['headroom_aed'])}. Decision: {decision.upper()}."
    )
    return {
        "decision": decision,
        "summary": summary,
        "metrics": [
            MetricValue(
                id="limit_utilization",
                label="Limit Utilization %",
                value=_ratio(util),
                unit="ratio",
                as_of=base["as_of"],
            ),
            MetricValue(
                id="available_headroom",
                label="Available Headroom",
                value=_money(base["headroom_aed"]),
                unit="money",
                currency="AED",
                as_of=base["as_of"],
            ),
        ],
        "evidence": [
            Evidence(kind="query", ref="DP-LIMIT-MASTER", snippet=base["query_description"]),
        ],
        "bi": [],
        "kp_ids": ["KP-CPTY-LIMIT-HEADROOM"],
        "dp_ids": ["DP-LIMIT-MASTER", "DP-TRADE-POSITIONS", "DP-COLLATERAL-CSA"],
        "query_description": base["query_description"],
        "lineage": base["lineage"],
        "as_of": base["as_of"],
        "approval_required": decision in {"refer", "block"},
        "approval_reason": "High-impact limit decision requires human approval"
        if decision in {"refer", "block"}
        else None,
        "bindings": ["B-UTIL", "B-HEADROOM"],
    }


def evaluate_credit(question: str) -> dict[str, Any]:
    customer = "CUST-RET-5501"
    if "5501" in question:
        customer = "CUST-RET-5501"
    row = credit_application(customer)
    expected = row["expected"]
    decision = expected["decision"]
    rationale = expected["decision_rationale"]
    summary = (
        f"Application {row['application_id']} for {row['customer_id']} "
        f"(AED {_money(row['requested_amount_aed'])} personal loan): "
        f"bureau {row['bureau_score']}, DTI {_ratio(row['dti'])}, "
        f"employment_status missing → {decision.upper()}."
    )
    return {
        "decision": decision,
        "summary": f"{summary} {rationale}",
        "metrics": [
            MetricValue(
                id="bureau_score",
                label="Bureau Score",
                value=str(row["bureau_score"]),
                unit="score",
                as_of=row["as_of"],
                dp_id="DP-CREDIT-BUREAU",
            ),
            MetricValue(
                id="dti",
                label="Debt To Income",
                value=_ratio(row["dti"]),
                unit="ratio",
                as_of=row["as_of"],
                formula_id="F-DTI",
            ),
            MetricValue(
                id="requested_amount",
                label="Requested Amount",
                value=_money(row["requested_amount_aed"]),
                unit="money",
                currency="AED",
                as_of=row["as_of"],
                dp_id="DP-APPLICATION",
            ),
        ],
        "evidence": [
            Evidence(kind="rule", ref="R-SCORE-FLOOR", snippet="Bureau score 710 ≥ 650 floor — pass"),
            Evidence(kind="rule", ref="R-DTI-CAP", snippet="DTI 0.38 ≤ 0.45 cap — pass"),
            Evidence(
                kind="rule",
                ref="KP-CREDIT-EXCEPTION-MANUAL-REVIEW",
                snippet=rationale,
            ),
            Evidence(kind="query", ref="DP-CUSTOMER-PROFILE", snippet=row["query_description"]),
        ],
        "bi": [
            BiPayload(
                kind="table",
                title="Credit decision inputs",
                columns=["Factor", "Value", "Policy"],
                rows=[
                    ["Bureau score", str(row["bureau_score"]), "≥ 650"],
                    ["Internal score", str(row["internal_score"]), "supporting"],
                    ["DTI", _ratio(row["dti"]), "≤ 0.45"],
                    ["Employment status", "missing", "required"],
                    ["Fraud flags", "none", "clear"],
                ],
            )
        ],
        "kp_ids": list(expected["kp_ids"]),
        "dp_ids": ["DP-CUSTOMER-PROFILE", "DP-CREDIT-BUREAU", "DP-APPLICATION", "DP-BEHAVIORAL-SIGNALS"],
        "query_description": row["query_description"],
        "lineage": row["lineage"],
        "as_of": row["as_of"],
        "approval_required": True,
        "approval_reason": "Missing employment_status — manual review / human approval required",
        "bindings": ["B-SCORE", "B-DTI", "B-FRAUD", "B-EMPLOYMENT-KO", "B-AMOUNT"],
    }


def evaluate_funding(question: str) -> dict[str, Any]:
    row = funding_liquidity("AED")
    expected = row["expected"]
    decision = expected["action"]
    rationale = expected["decision_rationale"]
    summary = (
        f"AED funding: LCR {_ratio(row['lcr'])} (buffer { _ratio(row['lcr_buffer']) }), "
        f"nostro AED {_money(row['nostro_aed'])}, nostro/GL break AED "
        f"{_money(row['nostro_gl_break_aed'])}. Action: {decision.replace('_', ' ').upper()}."
    )
    return {
        "decision": decision,
        "summary": f"{summary} {rationale}",
        "metrics": [
            MetricValue(
                id="lcr",
                label="LCR",
                value=_ratio(row["lcr"]),
                unit="ratio",
                as_of=row["as_of"],
                formula_id="F-LCR",
            ),
            MetricValue(
                id="lcr_headroom",
                label="LCR vs buffer",
                value=_ratio(row["lcr_headroom"]),
                unit="ratio",
                as_of=row["as_of"],
                formula_id="F-LCR-HEADROOM",
            ),
            MetricValue(
                id="nostro",
                label="Nostro AED",
                value=_money(row["nostro_aed"]),
                unit="money",
                currency="AED",
                as_of=row["as_of"],
                dp_id="DP-CASH-NOSTRO",
            ),
        ],
        "evidence": [
            Evidence(kind="rule", ref="R-PLACE-SURPLUS", snippet=rationale),
            Evidence(kind="query", ref="DP-SECURITIES-HQLA", snippet=row["query_description"]),
            Evidence(
                kind="lineage",
                ref="nostro_gl_break",
                snippet=f"Nostro/GL break AED {_money(row['nostro_gl_break_aed'])} flagged for ops",
            ),
        ],
        "bi": [
            BiPayload(
                kind="table",
                title="Liquidity snapshot",
                columns=["Metric", "Value"],
                rows=[
                    ["Nostro AED", _money(row["nostro_aed"])],
                    ["GL cash AED", _money(row["gl_cash_aed"])],
                    ["Nostro/GL break", _money(row["nostro_gl_break_aed"])],
                    ["HQLA", _money(row["hqla_aed"])],
                    ["Net outflows 30d", _money(row["net_outflows_aed"])],
                    ["LCR", _ratio(row["lcr"])],
                ],
            )
        ],
        "kp_ids": list(expected["kp_ids"]),
        "dp_ids": [
            "DP-CASH-NOSTRO",
            "DP-PAYMENT-FLOWS",
            "DP-SECURITIES-HQLA",
            "DP-BS-CASHFLOWS",
        ],
        "query_description": row["query_description"],
        "lineage": row["lineage"],
        "as_of": row["as_of"],
        "approval_required": False,
        "approval_reason": None,
        "bindings": ["B-NOSTRO", "B-HQLA", "B-LCR", "B-GAP"],
    }


def evaluate_fx_pnl(question: str) -> dict[str, Any]:
    row = fx_desk_pnl("USD/AED")
    expected = row["expected"]
    decision = "escalate" if row["recon_status"] != "matched" else "explain"
    rationale = expected["decision_rationale"]
    summary = (
        f"{row['pair']} desk ({row['desk']}) daily PnL AED {_money(row['daily_pnl_aed'])}. "
        f"Attribution: realized {_money(row['realized_aed'])}, "
        f"unrealized {_money(row['unrealized_mtm_change_aed'])}, "
        f"carry {_money(row['carry_aed'])}. Recon: {row['recon_status']}."
    )
    return {
        "decision": decision,
        "summary": f"{summary} {rationale}",
        "metrics": [
            MetricValue(
                id="daily_pnl",
                label="Daily PnL",
                value=_money(row["daily_pnl_aed"]),
                unit="money",
                currency="AED",
                as_of=row["as_of"],
                formula_id="F-DAILY-PNL",
                dp_id="DP-FX-DAILY-PNL",
            ),
            MetricValue(
                id="realized",
                label="Realized",
                value=_money(row["realized_aed"]),
                unit="money",
                currency="AED",
                as_of=row["as_of"],
            ),
            MetricValue(
                id="unrealized",
                label="Unrealized MTM change",
                value=_money(row["unrealized_mtm_change_aed"]),
                unit="money",
                currency="AED",
                as_of=row["as_of"],
            ),
        ],
        "evidence": [
            Evidence(kind="rule", ref="R-PNL-ATTRIBUTION", snippet=rationale),
            Evidence(kind="query", ref="DP-FX-DAILY-PNL", snippet=row["query_description"]),
            Evidence(
                kind="lineage",
                ref="double_count",
                snippet="Suspect trades: " + ", ".join(row["double_count_trade_ids"]),
            ),
        ],
        "bi": [
            BiPayload(
                kind="table",
                title="PnL attribution",
                columns=["Bucket", "AED"],
                rows=[[a["bucket"], _money(a["amount_aed"])] for a in row["attribution"]],
            ),
            BiPayload(
                kind="chart",
                title="Daily PnL attribution",
                columns=["bucket", "amount"],
                series=[
                    {"name": a["bucket"], "value": float(a["amount_aed"])}
                    for a in row["attribution"]
                ],
            ),
        ],
        "kp_ids": list(expected["kp_ids"]),
        "dp_ids": ["DP-FX-DAILY-PNL", "DP-FX-PNL-ATTRIBUTION", "DP-FX-VALUATION"],
        "query_description": row["query_description"],
        "lineage": row["lineage"],
        "as_of": row["as_of"],
        "approval_required": True,
        "approval_reason": "Suspected double-count recon break — human approval before GL finalize",
        "bindings": ["B-DAILY-PNL", "B-REALIZED", "B-UNREALIZED", "B-CARRY", "B-VAL-RUN"],
    }


EVALUATORS = {
    UseCaseId.CPTY_LIMIT: evaluate_cpty_limit,
    UseCaseId.CREDIT_DECISION: evaluate_credit,
    UseCaseId.FUNDING_LIQUIDITY: evaluate_funding,
    UseCaseId.FX_DAILY_PNL: evaluate_fx_pnl,
}


def is_hero_shaped(question: str, use_case: UseCaseId) -> bool:
    q = question.lower()
    if use_case == UseCaseId.CPTY_LIMIT:
        return any(k in q for k in ("headroom", "limit", "fx swap", "bank x", "utilization"))
    if use_case == UseCaseId.CREDIT_DECISION:
        return any(k in q for k in ("loan", "credit", "5501", "eligible", "application"))
    if use_case == UseCaseId.FUNDING_LIQUIDITY:
        return any(k in q for k in ("surplus", "funding", "liquidity", "lcr", "place", "gap"))
    if use_case == UseCaseId.FX_DAILY_PNL:
        return any(k in q for k in ("pnl", "p&l", "desk", "usd/aed", "usd / aed", "attribution"))
    return False


def as_of_default() -> str:
    return DEMO_AS_OF
