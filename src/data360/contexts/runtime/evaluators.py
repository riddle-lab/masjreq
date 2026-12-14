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


def is_ops_question(question: str) -> bool:
    """Operational / engineering questions about pipelines, DQ, quarantine."""
    q = question.lower()
    return bool(
        re.search(
            r"quarantine|data\s*quality|\bdq\b|medallion|pipeline\s*run|"
            r"rows?\s+(were\s+)?quarantined|silver\s+rejects?",
            q,
        )
    )


def is_policy_question(question: str) -> bool:
    """Business-policy questions (thresholds/bands) rather than live exposure."""
    q = question.lower()
    return bool(
        re.search(
            r"utilization\s+band|refer\s+band|approve\s*/?\s*refer\s*/?\s*block|"
            r"(threshold|band).*(refer|approve|block)|(refer|approve|block).*(threshold|band|policy)|"
            r"under\s+counterparty\s+limit\s+policy|policy\s+.*(utilization|refer)",
            q,
        )
    )


def evaluate_ops_quarantine(question: str) -> dict[str, Any]:
    """Answer operational DQ/quarantine questions from the last lakehouse run."""
    _ = question
    from data360.lakehouse.quality import QualityService
    from data360.lakehouse.runner import last_run
    from data360.lakehouse.store import DeltaLiteStore

    run = last_run()
    scorecard = QualityService(DeltaLiteStore()).scorecard()
    quarantined = 0
    dq_score = None
    run_id = None
    if run is not None:
        run_id = run.run_id
        silver = (run.layers or {}).get("silver")
        if silver is not None:
            quarantined = int(getattr(silver, "quarantined", 0) or 0)
            dq_score = getattr(silver, "dq_score", None)
    if quarantined == 0 and scorecard.quarantine_counts:
        quarantined = int(sum(scorecard.quarantine_counts.values()))
    if dq_score is None:
        dq_score = scorecard.overall_score

    summary = (
        f"Last silver DQ run quarantined {quarantined} rows "
        f"(overall DQ score {dq_score:.4f}). "
        "Duplicate FX swap bookings and invalid currency pairs are held in "
        "quarantine/silver_rejects rather than silently passed to Gold."
    )
    return {
        "decision": None,
        "summary": summary,
        "metrics": [
            MetricValue(
                id="quarantine_rows",
                label="Quarantined rows",
                value=str(quarantined),
                unit="count",
                as_of=DEMO_AS_OF,
            ),
            MetricValue(
                id="dq_score",
                label="Silver DQ score",
                value=f"{float(dq_score):.4f}",
                unit="ratio",
                as_of=DEMO_AS_OF,
            ),
        ],
        "evidence": [
            Evidence(
                kind="query",
                ref="lakehouse.quarantine",
                snippet=f"silver_rejects row_count={quarantined}; run_id={run_id or 'n/a'}",
            ),
            Evidence(
                kind="lineage",
                ref="medallion.silver",
                snippet="Bronze→Silver DQ gates write rejects to quarantine before Gold publish",
            ),
            Evidence(
                kind="rule",
                ref="DQ-SIL-TRD-001",
                snippet="Trade booking_key uniqueness — hero duplicate FX swap quarantined",
            ),
        ],
        "bi": [
            BiPayload(
                kind="table",
                title="Medallion DQ snapshot",
                columns=["Metric", "Value"],
                rows=[
                    ["Quarantined rows", str(quarantined)],
                    ["DQ score", f"{float(dq_score):.4f}"],
                    ["Last run", run_id or "n/a"],
                ],
            )
        ],
        "kp_ids": [],
        "dp_ids": ["DP-TRADE-POSITIONS"],
        "query_description": "SELECT count(*) FROM quarantine.silver_rejects (last run)",
        "lineage": [
            "sources → bronze → silver DQ → quarantine.silver_rejects",
            f"run_id={run_id}" if run_id else "run_id=unknown",
        ],
        "as_of": DEMO_AS_OF,
        "approval_required": False,
        "approval_reason": None,
        "bindings": [],
        "intent_id": "INT-OPS-DQ-STATUS",
        "context_id": "CTX-CPTY-LIMIT-001",
    }


def evaluate_policy_band(question: str) -> dict[str, Any]:
    """Answer counterparty-limit policy band questions from KP rules."""
    _ = question
    summary = (
        "Per KP-CPTY-LIMIT-HEADROOM / Counterparty Limit Framework v2: "
        "utilization < 80% → Approve; 80-100% → Refer; >100% → Block "
        "(unless an approved temporary excess exception applies). "
        "The DXB desk note 85% threshold is a known conflict and must not win."
    )
    return {
        "decision": "refer",
        "summary": summary,
        "metrics": [
            MetricValue(
                id="approve_band_max",
                label="Approve band max (exclusive)",
                value="0.8000",
                unit="ratio",
                as_of=DEMO_AS_OF,
            ),
            MetricValue(
                id="refer_band_max",
                label="Refer band max (inclusive)",
                value="1.0000",
                unit="ratio",
                as_of=DEMO_AS_OF,
            ),
        ],
        "evidence": [
            Evidence(
                kind="rule",
                ref="R-UTIL-APPROVE",
                snippet="Utilization < 80% → Approve",
            ),
            Evidence(
                kind="rule",
                ref="R-UTIL-REFER",
                snippet="Utilization in [80%, 100%] → Refer to credit officer",
            ),
            Evidence(
                kind="rule",
                ref="R-UTIL-BLOCK",
                snippet="Utilization > 100% → Block unless approved exception",
            ),
            Evidence(
                kind="document",
                ref="KP-CPTY-LIMIT-HEADROOM",
                snippet="Enterprise framework v2 overrides desk note 85% conflict",
            ),
        ],
        "bi": [
            BiPayload(
                kind="table",
                title="Limit utilization decision matrix",
                columns=["Band", "Decision"],
                rows=[
                    ["< 80%", "Approve"],
                    ["80%-100%", "Refer"],
                    ["> 100%", "Block (exception path)"],
                ],
            )
        ],
        "kp_ids": ["KP-CPTY-LIMIT-HEADROOM", "KP-CPTY-EXCEPTION-TEMP-EXCESS"],
        "dp_ids": ["DP-LIMIT-MASTER"],
        "query_description": "Knowledge-only — KP decision matrix (no gold row query)",
        "lineage": [
            "data/docs/policies/counterparty_limit_framework_v2.txt",
            "KP-CPTY-LIMIT-HEADROOM",
        ],
        "as_of": DEMO_AS_OF,
        "approval_required": False,
        "approval_reason": None,
        "bindings": ["B-UTIL"],
        "intent_id": "INT-PREDEAL-LIMIT-CHECK",
        "context_id": "CTX-CPTY-LIMIT-001",
    }


def evaluate_cpty_limit(question: str) -> dict[str, Any]:
    q = question.lower()
    if is_policy_question(question):
        return evaluate_policy_band(question)

    cpty_id = resolve_counterparty(question) or "CPTY-BANKX-001"
    # Prefer Bank X when question mentions USD 10M / FX swap without name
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
