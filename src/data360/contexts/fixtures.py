"""KP catalog and DP registry fixtures until Workstreams B/C land.

Contract-compatible shapes. Runtime and context workspace read through these
ports so integrators can swap to live lakehouse/knowledge APIs later.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from data360.domain.data_products import Attribute, DataProduct
from data360.domain.ids import UseCaseId
from data360.domain.knowledge import KnowledgeProduct

# --- Knowledge Product fixtures ------------------------------------------------

_KP_FIXTURES: dict[str, KnowledgeProduct] = {
    "KP-CPTY-LIMIT-HEADROOM": KnowledgeProduct(
        id="KP-CPTY-LIMIT-HEADROOM",
        name="Counterparty limit headroom",
        domain="treasury",
        sub_domain="limits",
        business_summary=(
            "Decide whether a proposed trade fits within approved counterparty "
            "limits after netting MTM, PFE add-on and eligible collateral."
        ),
        decisions_supported=["approve", "refer", "block"],
        keywords=["limit", "headroom", "exposure", "utilization", "counterparty", "bank x"],
        rules=[
            {
                "id": "R-UTIL-APPROVE",
                "business_rule": "If Limit Utilization % is below 80%, approve the booking.",
                "uses": ["Limit Utilization %", "Available Headroom"],
                "if_rule_fails": {"decision": "continue", "reason": "Utilization at or above 80%"},
            },
            {
                "id": "R-UTIL-REFER",
                "business_rule": (
                    "If Limit Utilization % is between 80% and 100%, refer to a credit officer."
                ),
                "uses": ["Limit Utilization %"],
                "if_rule_fails": {"decision": "continue", "reason": "Not in refer band"},
            },
            {
                "id": "R-UTIL-BLOCK",
                "business_rule": (
                    "If Limit Utilization % exceeds 100% without an approved temporary excess, block."
                ),
                "uses": ["Limit Utilization %"],
                "if_rule_fails": {"decision": "approve", "reason": "Within limit"},
            },
        ],
        thresholds_and_limits=[
            {"name": "utilization_amber", "value": "0.80", "unit": "ratio"},
            {"name": "utilization_hard", "value": "1.00", "unit": "ratio"},
        ],
        exceptions=[
            {
                "name": "EX-TEMP-EXCESS",
                "if_exception_applies": "Approved temporary excess is on file for the counterparty",
                "if_exception_fails": "Block or escalate",
            }
        ],
        owner="Treasury Risk",
        status="published",
        version="1.0.0",
        confidence={"level": "high", "rationale": "Seeded from Mashreq-style limit policy"},
    ),
    "KP-CPTY-EXPOSURE-MTM-PFE": KnowledgeProduct(
        id="KP-CPTY-EXPOSURE-MTM-PFE",
        name="Exposure methodology MTM + PFE",
        domain="treasury",
        sub_domain="limits",
        business_summary="Net exposure = MTM + Potential Future Exposure add-on - eligible collateral.",
        decisions_supported=["compute_exposure"],
        keywords=["mtm", "pfe", "exposure", "collateral", "csa"],
        rules=[
            {
                "id": "R-NET-EXPOSURE",
                "business_rule": (
                    "Net Exposure = Current Exposure (MTM) + Potential Future Exposure - Collateral Held"
                ),
                "uses": ["Current Exposure (MTM)", "Potential Future Exposure", "Collateral Held"],
                "if_rule_fails": {"decision": "refer", "reason": "Unable to compute net exposure"},
            }
        ],
        thresholds_and_limits=[],
        exceptions=[],
        owner="Market Risk",
        status="published",
        version="1.0.0",
        confidence={"level": "high", "rationale": "Standard CSA netting"},
    ),
    "KP-CPTY-COLLATERAL-CSA": KnowledgeProduct(
        id="KP-CPTY-COLLATERAL-CSA",
        name="CSA thresholds & eligible collateral",
        domain="treasury",
        sub_domain="collateral",
        business_summary="Eligible collateral and CSA thresholds for counterparty netting.",
        decisions_supported=["apply_collateral"],
        keywords=["csa", "collateral", "margin", "threshold"],
        rules=[
            {
                "id": "R-CSA-ELIGIBLE",
                "business_rule": "Only eligible CSA collateral reduces net exposure.",
                "uses": ["Collateral Held"],
                "if_rule_fails": {"decision": "refer", "reason": "Collateral not eligible"},
            }
        ],
        owner="Treasury Risk",
        status="published",
        version="1.0.0",
    ),
    "KP-CPTY-EXCEPTION-TEMP-EXCESS": KnowledgeProduct(
        id="KP-CPTY-EXCEPTION-TEMP-EXCESS",
        name="Temporary excess / override rules",
        domain="treasury",
        sub_domain="limits",
        business_summary="Governance for temporary limit excess approvals.",
        decisions_supported=["exception_approve", "exception_deny"],
        keywords=["exception", "temporary excess", "override"],
        rules=[
            {
                "id": "R-TEMP-EXCESS",
                "business_rule": "Temporary excess requires named approver and expiry date.",
                "uses": [],
                "if_rule_fails": {"decision": "block", "reason": "No valid temporary excess"},
            }
        ],
        owner="Treasury Risk",
        status="published",
        version="1.0.0",
    ),
    "KP-CREDIT-DECISION": KnowledgeProduct(
        id="KP-CREDIT-DECISION",
        name="Credit decision framework",
        domain="credit",
        sub_domain="underwriting",
        business_summary="Approve, refer or decline personal loan applications using score, DTI and fraud checks.",
        decisions_supported=["approve", "refer", "decline"],
        keywords=["credit", "loan", "dti", "score", "applicant", "personal loan"],
        rules=[
            {
                "id": "R-SCORE-FLOOR",
                "business_rule": "Bureau score must be at or above 650 for auto-approve path.",
                "uses": ["Bureau Score"],
                "if_rule_fails": {"decision": "refer", "reason": "Score below floor"},
            },
            {
                "id": "R-DTI-CAP",
                "business_rule": "Debt-to-income must be at or below 45%.",
                "uses": ["Debt To Income"],
                "if_rule_fails": {"decision": "decline", "reason": "DTI above policy cap"},
            },
            {
                "id": "R-FRAUD-CLEAR",
                "business_rule": "No open high-severity fraud signals.",
                "uses": ["Fraud Flag"],
                "if_rule_fails": {"decision": "refer", "reason": "Fraud signal present"},
            },
            {
                "id": "R-EMPLOYMENT-PRESENT",
                "business_rule": "Employment status must be present for auto-approve; if missing, refer for manual review.",
                "uses": ["Employment Status"],
                "if_rule_fails": {"decision": "refer", "reason": "Employment status missing"},
            },
        ],
        thresholds_and_limits=[
            {"name": "score_floor", "value": "650", "unit": "score"},
            {"name": "dti_cap", "value": "0.45", "unit": "ratio"},
        ],
        owner="Credit Risk",
        status="published",
        version="1.0.0",
    ),
    "KP-CREDIT-RISK-THRESHOLDS": KnowledgeProduct(
        id="KP-CREDIT-RISK-THRESHOLDS",
        name="Credit risk thresholds",
        domain="credit",
        status="published",
        version="1.0.0",
        keywords=["threshold", "pd", "score"],
        owner="Credit Risk",
        business_summary="PD bands and score cut-offs.",
    ),
    "KP-CREDIT-PRODUCT-PERSONAL-LOAN": KnowledgeProduct(
        id="KP-CREDIT-PRODUCT-PERSONAL-LOAN",
        name="Personal loan product rules",
        domain="credit",
        status="published",
        version="1.0.0",
        keywords=["personal loan", "aed", "eligibility"],
        owner="Retail Credit",
        business_summary="Product eligibility for AED personal loans.",
    ),
    "KP-CREDIT-FRAUD-RULES": KnowledgeProduct(
        id="KP-CREDIT-FRAUD-RULES",
        name="Credit fraud rules",
        domain="credit",
        status="published",
        version="1.0.0",
        keywords=["fraud", "signal"],
        owner="Fraud Ops",
        business_summary="Fraud signal handling for credit applications.",
    ),
    "KP-CREDIT-EXCEPTION-MANUAL-REVIEW": KnowledgeProduct(
        id="KP-CREDIT-EXCEPTION-MANUAL-REVIEW",
        name="Manual review exceptions",
        domain="credit",
        status="published",
        version="1.0.0",
        keywords=["manual review", "exception"],
        owner="Credit Risk",
        business_summary="When to route applications to manual review.",
    ),
    "KP-FUNDING-LIQUIDITY-PLACEMENT": KnowledgeProduct(
        id="KP-FUNDING-LIQUIDITY-PLACEMENT",
        name="Funding and liquidity placement",
        domain="treasury",
        sub_domain="liquidity",
        business_summary="Decide whether to place surplus, hold cash, or fund a gap by tenor.",
        decisions_supported=["place", "hold", "borrow", "escalate"],
        keywords=["funding", "liquidity", "surplus", "gap", "lcr", "placement", "aed"],
        rules=[
            {
                "id": "R-PLACE-SURPLUS",
                "business_rule": "If net cash is positive and LCR headroom is above buffer, place overnight.",
                "uses": ["Net Cash", "LCR Headroom"],
                "if_rule_fails": {"decision": "continue", "reason": "Not a clear surplus"},
            },
            {
                "id": "R-FUND-GAP",
                "business_rule": "If net cash is negative beyond overnight capacity, borrow or escalate.",
                "uses": ["Net Cash", "Funding Gap"],
                "if_rule_fails": {"decision": "hold", "reason": "Gap within hold band"},
            },
        ],
        thresholds_and_limits=[
            {"name": "lcr_buffer", "value": "1.10", "unit": "ratio"},
        ],
        owner="Treasury ALM",
        status="published",
        version="1.0.0",
    ),
    "KP-LIQUIDITY-RISK-POLICY": KnowledgeProduct(
        id="KP-LIQUIDITY-RISK-POLICY",
        name="Liquidity risk policy",
        domain="treasury",
        status="published",
        version="1.0.0",
        keywords=["lcr", "hqla", "liquidity"],
        owner="Treasury ALM",
        business_summary="LCR and HQLA policy buffers.",
    ),
    "KP-FUNDING-STRATEGY-RULES": KnowledgeProduct(
        id="KP-FUNDING-STRATEGY-RULES",
        name="Funding strategy rules",
        domain="treasury",
        status="published",
        version="1.0.0",
        keywords=["funding strategy", "tenor"],
        owner="Treasury ALM",
        business_summary="Preferred placement and borrowing tenors.",
    ),
    "KP-LIQUIDITY-EXCEPTION-ESCALATION": KnowledgeProduct(
        id="KP-LIQUIDITY-EXCEPTION-ESCALATION",
        name="Liquidity exception escalation",
        domain="treasury",
        status="published",
        version="1.0.0",
        keywords=["escalation", "exception"],
        owner="Treasury ALM",
        business_summary="Escalation path for liquidity exceptions.",
    ),
    "KP-LIQUIDITY-CONTINGENCY": KnowledgeProduct(
        id="KP-LIQUIDITY-CONTINGENCY",
        name="Liquidity contingency",
        domain="treasury",
        status="published",
        version="1.0.0",
        keywords=["contingency", "stress"],
        owner="Treasury ALM",
        business_summary="Contingency funding plan triggers.",
    ),
    "KP-FX-DAILY-PNL-CONTROLS": KnowledgeProduct(
        id="KP-FX-DAILY-PNL-CONTROLS",
        name="FX daily PnL controls",
        domain="markets",
        sub_domain="fx",
        business_summary="Explain and control daily FX PnL moves by desk and product.",
        decisions_supported=["explain", "escalate", "accept"],
        keywords=["fx", "pnl", "desk", "attribution", "daily"],
        rules=[
            {
                "id": "R-PNL-ATTRIBUTION",
                "business_rule": (
                    "Daily PnL = realized + unrealized MTM change + carry; residual beyond "
                    "tolerance goes to Other and requires explanation."
                ),
                "uses": ["Daily PnL", "Realized PnL", "Unrealized MTM Change", "Carry"],
                "if_rule_fails": {"decision": "escalate", "reason": "Residual above tolerance"},
            }
        ],
        thresholds_and_limits=[
            {"name": "residual_tolerance_aed", "value": "50000", "unit": "money"},
        ],
        owner="FX Desk Control",
        status="published",
        version="1.0.0",
    ),
    "KP-FX-PNL-ATTRIBUTION": KnowledgeProduct(
        id="KP-FX-PNL-ATTRIBUTION",
        name="FX PnL attribution",
        domain="markets",
        status="published",
        version="1.0.0",
        keywords=["attribution", "desk", "product"],
        owner="FX Desk Control",
        business_summary="Attribution buckets for FX daily PnL.",
    ),
    "KP-FX-VALUATION-POLICY": KnowledgeProduct(
        id="KP-FX-VALUATION-POLICY",
        name="FX valuation policy",
        domain="markets",
        status="published",
        version="1.0.0",
        keywords=["valuation", "mtm", "rate snapshot"],
        owner="Market Risk",
        business_summary="Valuation and rate snapshot policy for FX books.",
    ),
}

# Synonyms for recommendation matching
KP_SYNONYMS: dict[str, list[str]] = {
    "KP-CPTY-LIMIT-HEADROOM": ["headroom", "limit check", "utilization", "pre-deal"],
    "KP-CREDIT-DECISION": ["underwrite", "loan decision", "eligibility"],
    "KP-FUNDING-LIQUIDITY-PLACEMENT": ["place surplus", "funding gap", "overnight"],
    "KP-FX-DAILY-PNL-CONTROLS": ["pnl move", "desk pnl", "why pnl"],
}


# --- Data Product fixtures -----------------------------------------------------

def _attrs(*pairs: tuple[str, str, str]) -> list[Attribute]:
    return [
        Attribute(name=name, business_term=term, data_type=dtype, nullable=False, description=term)
        for name, term, dtype in pairs
    ]


_DP_FIXTURES: dict[str, DataProduct] = {
    "DP-CPTY-PROFILE": DataProduct(
        id="DP-CPTY-PROFILE",
        name="Counterparty profile",
        domain="treasury",
        description="Golden counterparty identity, rating and hierarchy",
        owner="Data Platform",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CPTY_LIMIT.value],
        attributes=_attrs(
            ("cpty_id", "Counterparty ID", "string"),
            ("legal_name", "Legal Name", "string"),
            ("rating", "External Rating", "string"),
        ),
    ),
    "DP-LIMIT-MASTER": DataProduct(
        id="DP-LIMIT-MASTER",
        name="Limit master",
        domain="treasury",
        description="Approved limits by product, tenor and counterparty group",
        owner="Treasury Risk",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CPTY_LIMIT.value],
        attributes=_attrs(
            ("cpty_id", "Counterparty ID", "string"),
            ("limit_aed", "Approved Limit", "decimal"),
            ("product", "Product", "string"),
            ("tenor_bucket", "Tenor Bucket", "string"),
        ),
    ),
    "DP-TRADE-POSITIONS": DataProduct(
        id="DP-TRADE-POSITIONS",
        name="Trade positions",
        domain="treasury",
        description="Harmonized FX/MM/derivative positions with MTM",
        owner="Markets Ops",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CPTY_LIMIT.value, UseCaseId.FX_DAILY_PNL.value],
        attributes=_attrs(
            ("cpty_id", "Counterparty ID", "string"),
            ("mtm_aed", "Current Exposure (MTM)", "decimal"),
            ("notional_aed", "Notional AED", "decimal"),
            ("pfe_factor", "PFE Factor", "decimal"),
            ("product", "Product", "string"),
        ),
    ),
    "DP-COLLATERAL-CSA": DataProduct(
        id="DP-COLLATERAL-CSA",
        name="Collateral CSA",
        domain="treasury",
        description="Margin held and CSA thresholds",
        owner="Treasury Risk",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CPTY_LIMIT.value],
        attributes=_attrs(
            ("cpty_id", "Counterparty ID", "string"),
            ("margin_held_aed", "Collateral Held", "decimal"),
            ("threshold_aed", "CSA Threshold", "decimal"),
            ("eligible", "Eligible Flag", "boolean"),
        ),
    ),
    "DP-MARKET-DATA": DataProduct(
        id="DP-MARKET-DATA",
        name="Market data",
        domain="markets",
        description="FX mid rates for MTM",
        owner="Market Data",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CPTY_LIMIT.value, UseCaseId.FX_DAILY_PNL.value],
        attributes=_attrs(
            ("pair", "Currency Pair", "string"),
            ("mid_rate", "Mid Rate", "decimal"),
            ("as_of", "As Of", "timestamp"),
        ),
    ),
    "DP-CUSTOMER-PROFILE": DataProduct(
        id="DP-CUSTOMER-PROFILE",
        name="Customer profile",
        domain="credit",
        description="Retail customer master",
        owner="Retail Banking",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CREDIT_DECISION.value],
        attributes=_attrs(
            ("customer_id", "Customer ID", "string"),
            ("monthly_income_aed", "Monthly Income", "decimal"),
            ("employment_status", "Employment Status", "string"),
        ),
    ),
    "DP-CREDIT-BUREAU": DataProduct(
        id="DP-CREDIT-BUREAU",
        name="Credit bureau",
        domain="credit",
        description="Bureau score and delinquencies",
        owner="Credit Risk",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CREDIT_DECISION.value],
        attributes=_attrs(
            ("customer_id", "Customer ID", "string"),
            ("bureau_score", "Bureau Score", "integer"),
            ("delinquencies_12m", "Delinquencies 12M", "integer"),
        ),
    ),
    "DP-APPLICATION": DataProduct(
        id="DP-APPLICATION",
        name="Credit application",
        domain="credit",
        description="Loan application requests",
        owner="Retail Credit",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CREDIT_DECISION.value],
        attributes=_attrs(
            ("application_id", "Application ID", "string"),
            ("customer_id", "Customer ID", "string"),
            ("requested_amount_aed", "Requested Amount", "decimal"),
            ("product", "Product", "string"),
            ("total_debt_service_aed", "Total Debt Service", "decimal"),
        ),
    ),
    "DP-BEHAVIORAL-SIGNALS": DataProduct(
        id="DP-BEHAVIORAL-SIGNALS",
        name="Behavioral signals",
        domain="credit",
        description="Fraud and behavioral risk signals",
        owner="Fraud Ops",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.CREDIT_DECISION.value],
        attributes=_attrs(
            ("customer_id", "Customer ID", "string"),
            ("fraud_flag", "Fraud Flag", "boolean"),
            ("severity", "Signal Severity", "string"),
        ),
    ),
    "DP-CASH-NOSTRO": DataProduct(
        id="DP-CASH-NOSTRO",
        name="Cash and nostro",
        domain="treasury",
        description="Nostro balances by currency",
        owner="Treasury Ops",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FUNDING_LIQUIDITY.value],
        attributes=_attrs(
            ("currency", "Currency", "string"),
            ("balance_aed", "Nostro Balance", "decimal"),
            ("value_date", "Value Date", "date"),
        ),
    ),
    "DP-PAYMENT-FLOWS": DataProduct(
        id="DP-PAYMENT-FLOWS",
        name="Payment flows",
        domain="treasury",
        description="Expected inflows and outflows",
        owner="Treasury Ops",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FUNDING_LIQUIDITY.value],
        attributes=_attrs(
            ("currency", "Currency", "string"),
            ("expected_in_aed", "Expected In", "decimal"),
            ("expected_out_aed", "Expected Out", "decimal"),
            ("tenor", "Tenor", "string"),
        ),
    ),
    "DP-SECURITIES-HQLA": DataProduct(
        id="DP-SECURITIES-HQLA",
        name="HQLA securities",
        domain="treasury",
        description="High quality liquid assets",
        owner="Treasury ALM",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FUNDING_LIQUIDITY.value],
        attributes=_attrs(
            ("hqla_aed", "HQLA Amount", "decimal"),
            ("encumbered", "Encumbered Flag", "boolean"),
        ),
    ),
    "DP-BS-CASHFLOWS": DataProduct(
        id="DP-BS-CASHFLOWS",
        name="Balance sheet cashflows",
        domain="treasury",
        description="ALM maturity ladder",
        owner="Treasury ALM",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FUNDING_LIQUIDITY.value],
        attributes=_attrs(
            ("tenor", "Tenor", "string"),
            ("gap_aed", "Funding Gap", "decimal"),
        ),
    ),
    "DP-FX-DAILY-PNL": DataProduct(
        id="DP-FX-DAILY-PNL",
        name="FX daily PnL",
        domain="markets",
        description="Daily FX PnL by desk",
        owner="FX Desk Control",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FX_DAILY_PNL.value],
        attributes=_attrs(
            ("desk", "Desk", "string"),
            ("daily_pnl_aed", "Daily PnL", "decimal"),
            ("realized_aed", "Realized PnL", "decimal"),
            ("unrealized_mtm_change_aed", "Unrealized MTM Change", "decimal"),
            ("carry_aed", "Carry", "decimal"),
        ),
    ),
    "DP-FX-PNL-ATTRIBUTION": DataProduct(
        id="DP-FX-PNL-ATTRIBUTION",
        name="FX PnL attribution",
        domain="markets",
        description="Attribution buckets for desk PnL moves",
        owner="FX Desk Control",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FX_DAILY_PNL.value],
        attributes=_attrs(
            ("desk", "Desk", "string"),
            ("bucket", "Attribution Bucket", "string"),
            ("amount_aed", "Bucket Amount", "decimal"),
        ),
    ),
    "DP-FX-VALUATION": DataProduct(
        id="DP-FX-VALUATION",
        name="FX valuation run",
        domain="markets",
        description="EOD valuation run identifiers",
        owner="Market Risk",
        certification="certified",
        version="1.0.0",
        use_cases=[UseCaseId.FX_DAILY_PNL.value],
        attributes=_attrs(
            ("valuation_run_id", "Valuation Run ID", "string"),
            ("as_of", "As Of", "timestamp"),
            ("recon_status", "GL Recon Status", "string"),
        ),
    ),
}

DP_SYNONYMS: dict[str, list[str]] = {
    "DP-LIMIT-MASTER": ["limit", "approved limit", "headroom"],
    "DP-TRADE-POSITIONS": ["mtm", "exposure", "position", "trade"],
    "DP-COLLATERAL-CSA": ["collateral", "margin", "csa"],
    "DP-APPLICATION": ["application", "loan request"],
    "DP-CREDIT-BUREAU": ["bureau", "score"],
    "DP-CASH-NOSTRO": ["nostro", "cash", "surplus"],
    "DP-FX-DAILY-PNL": ["pnl", "daily pnl", "desk"],
}


def _live_kps() -> dict[str, KnowledgeProduct] | None:
    """Prefer WS-C packaged/materialized KPs when available."""
    try:
        from data360.knowledge import store as kp_store

        items = kp_store.list_kps()
        if not items:
            return None
        return {k.id: k for k in items}
    except Exception:
        return None


def _live_dps() -> dict[str, DataProduct] | None:
    """Prefer WS-B DP registry when available."""
    try:
        from data360.lakehouse.registry import catalog

        items = catalog()
        if not items:
            return None
        return {d.id: d for d in items}
    except Exception:
        return None


def _kp_catalog() -> dict[str, KnowledgeProduct]:
    live = _live_kps()
    if not live:
        return _KP_FIXTURES
    # Merge: live overrides fixtures; fixtures fill gaps (e.g. KP stubs not seeded).
    merged = dict(_KP_FIXTURES)
    merged.update(live)
    return merged


def _merge_dp(fixture: DataProduct, live: DataProduct) -> DataProduct:
    """Prefer live metadata; union attributes so context bindings stay valid."""
    by_name = {a.name: a for a in fixture.attributes}
    by_name.update({a.name: a for a in live.attributes})
    return live.model_copy(update={"attributes": list(by_name.values())})


def _dp_catalog() -> dict[str, DataProduct]:
    live = _live_dps()
    if not live:
        return _DP_FIXTURES
    merged = dict(_DP_FIXTURES)
    for dp_id, live_dp in live.items():
        if dp_id in merged:
            merged[dp_id] = _merge_dp(merged[dp_id], live_dp)
        else:
            merged[dp_id] = live_dp
    return merged


def list_kps(
    *,
    domain: str | None = None,
    status: str | None = None,
    q: str | None = None,
) -> list[KnowledgeProduct]:
    items = [deepcopy(k) for k in _kp_catalog().values()]
    if domain:
        items = [k for k in items if k.domain == domain]
    if status:
        items = [k for k in items if k.status == status]
    if q:
        needle = q.lower()
        items = [
            k
            for k in items
            if needle in k.id.lower()
            or needle in k.name.lower()
            or any(needle in kw.lower() for kw in k.keywords)
        ]
    return items


def get_kp(kp_id: str) -> KnowledgeProduct | None:
    kp = _kp_catalog().get(kp_id)
    return deepcopy(kp) if kp else None


def list_dps(*, domain: str | None = None, q: str | None = None) -> list[DataProduct]:
    items = [deepcopy(d) for d in _dp_catalog().values()]
    if domain:
        items = [d for d in items if d.domain == domain]
    if q:
        needle = q.lower()
        items = [
            d
            for d in items
            if needle in d.id.lower()
            or needle in d.name.lower()
            or any(needle in a.business_term.lower() for a in d.attributes)
        ]
    return items


def get_dp(dp_id: str) -> DataProduct | None:
    dp = _dp_catalog().get(dp_id)
    return deepcopy(dp) if dp else None


def attribute_index() -> dict[str, dict[str, Any]]:
    """Map business_term lower -> {dp_id, attribute, data_type}."""
    index: dict[str, dict[str, Any]] = {}
    for dp in _dp_catalog().values():
        for attr in dp.attributes:
            key = attr.business_term.lower()
            index[key] = {
                "dp_id": dp.id,
                "attribute": attr.name,
                "data_type": attr.data_type,
                "business_term": attr.business_term,
            }
            index[attr.name.lower()] = index[key]
    return index
