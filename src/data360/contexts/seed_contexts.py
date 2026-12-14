"""Seed the four Mashreq demo contexts (published, with intents/bindings/formulas)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from data360.domain.contexts import AssetRef, Binding, Context, Formula, Intent
from data360.domain.ids import UseCaseId

if TYPE_CHECKING:
    from data360.contexts.store import ContextStore


def _cpty_limit() -> Context:
    intent = Intent(
        id="INT-PREDEAL-LIMIT-CHECK",
        name="Pre-deal limit check",
        description="Check limit headroom before booking a new FX swap",
        representative_questions=[
            "New USD 10M FX swap with Bank X: is there limit headroom?",
            "What is our headroom with Bank X?",
            "Explain a limit breach for Bank Y",
        ],
        keywords=["limit", "headroom", "exposure", "fx swap", "bank x", "utilization"],
    )
    formulas = [
        Formula(
            id="F-NET-EXPOSURE",
            name="Net exposure",
            expression="mtm_aed + pfe_aed - collateral_aed",
            input_attributes=["mtm_aed", "pfe_aed", "collateral_aed"],
            result_type="decimal",
            business_expression="MTM + PFE - Collateral",
            preview="MTM + PFE - Collateral",
        ),
        Formula(
            id="F-HEADROOM",
            name="Available headroom",
            expression="limit_aed - (mtm_aed + pfe_aed - collateral_aed)",
            input_attributes=["limit_aed", "mtm_aed", "pfe_aed", "collateral_aed"],
            result_type="decimal",
            business_expression="limit - (MTM exposure + PFE add-on - collateral)",
            preview="limit - (MTM exposure + PFE add-on - collateral)",
        ),
        Formula(
            id="F-UTILIZATION",
            name="Limit utilization",
            expression="(mtm_aed + pfe_aed - collateral_aed) / limit_aed",
            input_attributes=["limit_aed", "mtm_aed", "pfe_aed", "collateral_aed"],
            result_type="decimal",
            business_expression="Net exposure / Approved limit",
            preview="Net exposure / Approved limit",
        ),
    ]
    bindings = [
        Binding(
            id="B-MTM",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CPTY-EXPOSURE-MTM-PFE",
            term="Current Exposure (MTM)",
            dp_id="DP-TRADE-POSITIONS",
            attributes=["mtm_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-PFE",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-CPTY-EXPOSURE-MTM-PFE",
            term="Potential Future Exposure",
            dp_id="DP-TRADE-POSITIONS",
            attributes=["notional_aed", "pfe_factor"],
            formula_id="F-NET-EXPOSURE",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-COLLATERAL",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CPTY-COLLATERAL-CSA",
            term="Collateral Held",
            dp_id="DP-COLLATERAL-CSA",
            attributes=["margin_held_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-LIMIT",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CPTY-LIMIT-HEADROOM",
            term="Approved Limit",
            dp_id="DP-LIMIT-MASTER",
            attributes=["limit_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-HEADROOM",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-CPTY-LIMIT-HEADROOM",
            term="Available Headroom",
            formula_id="F-HEADROOM",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-UTIL",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-CPTY-LIMIT-HEADROOM",
            term="Limit Utilization %",
            formula_id="F-UTILIZATION",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-TEMP-EXCESS-KO",
            intent_id=intent.id,
            binding_type="knowledge_only",
            kp_id="KP-CPTY-EXCEPTION-TEMP-EXCESS",
            term="Temporary Excess Approval",
            confidence="medium",
            status="approved",
        ),
    ]
    return Context(
        id="CTX-CPTY-LIMIT-001",
        name="Counterparty Limit Context",
        business_unit="Treasury",
        domain="treasury",
        sub_domain="limits",
        description="Pre-deal and intraday counterparty limit headroom decisions",
        purpose="Answer limit headroom questions with governed KP rules and gold DP data",
        owner="Treasury Risk",
        steward="Omar Farouk",
        authorized_groups=["treasury", "risk", "business", "context_consumers"],
        members=["treasury_manager", "risk_manager"],
        effective_date="2026-01-01",
        review_cadence="12_months",
        status="published",
        version="1.0.0",
        use_case_id=UseCaseId.CPTY_LIMIT.value,
        intents=[intent],
        kp_refs=[
            AssetRef(id="KP-CPTY-LIMIT-HEADROOM", version="1.0.0"),
            AssetRef(id="KP-CPTY-EXPOSURE-MTM-PFE", version="1.0.0"),
            AssetRef(id="KP-CPTY-COLLATERAL-CSA", version="1.0.0"),
            AssetRef(id="KP-CPTY-EXCEPTION-TEMP-EXCESS", version="1.0.0"),
        ],
        dp_refs=[
            AssetRef(id="DP-CPTY-PROFILE", version="1.0.0"),
            AssetRef(id="DP-LIMIT-MASTER", version="1.0.0"),
            AssetRef(id="DP-TRADE-POSITIONS", version="1.0.0"),
            AssetRef(id="DP-COLLATERAL-CSA", version="1.0.0"),
            AssetRef(id="DP-MARKET-DATA", version="1.0.0"),
        ],
        bindings=bindings,
        formulas=formulas,
    )


def _credit() -> Context:
    intent = Intent(
        id="INT-PERSONAL-LOAN-UNDERWRITE",
        name="Personal loan underwrite",
        description="Decide personal loan eligibility with score, DTI and fraud checks",
        representative_questions=[
            "Is CUST-RET-5501 eligible for an AED 250k personal loan?",
            "Explain the credit decision for application APP-5500",
        ],
        keywords=["credit", "loan", "dti", "score", "applicant", "personal loan"],
    )
    formulas = [
        Formula(
            id="F-DTI",
            name="Debt to income",
            expression="total_debt_service_aed / monthly_income_aed",
            input_attributes=["total_debt_service_aed", "monthly_income_aed"],
            result_type="decimal",
            business_expression="Total debt service / Monthly income",
            preview="Total debt service / Monthly income",
        ),
    ]
    bindings = [
        Binding(
            id="B-SCORE",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CREDIT-DECISION",
            term="Bureau Score",
            dp_id="DP-CREDIT-BUREAU",
            attributes=["bureau_score"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-DTI",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-CREDIT-DECISION",
            term="Debt To Income",
            formula_id="F-DTI",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-FRAUD",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CREDIT-FRAUD-RULES",
            term="Fraud Flag",
            dp_id="DP-BEHAVIORAL-SIGNALS",
            attributes=["fraud_flag"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-EMPLOYMENT-KO",
            intent_id=intent.id,
            binding_type="knowledge_only",
            kp_id="KP-CREDIT-DECISION",
            term="Employment Status",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-AMOUNT",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-CREDIT-PRODUCT-PERSONAL-LOAN",
            term="Requested Amount",
            dp_id="DP-APPLICATION",
            attributes=["requested_amount_aed"],
            confidence="high",
            status="approved",
        ),
    ]
    return Context(
        id="CTX-CREDIT-DECISION-001",
        name="Credit Decision Context",
        business_unit="Credit",
        domain="credit",
        sub_domain="underwriting",
        description="Retail personal loan underwriting decisions",
        purpose="Governed credit approve/refer/decline with evidence",
        owner="Credit Risk",
        steward="Omar Farouk",
        authorized_groups=["risk", "business", "context_consumers", "treasury"],
        members=["risk_manager", "treasury_manager"],
        effective_date="2026-01-01",
        status="published",
        version="1.0.0",
        use_case_id=UseCaseId.CREDIT_DECISION.value,
        intents=[intent],
        kp_refs=[
            AssetRef(id="KP-CREDIT-DECISION", version="1.0.0"),
            AssetRef(id="KP-CREDIT-RISK-THRESHOLDS", version="1.0.0"),
            AssetRef(id="KP-CREDIT-PRODUCT-PERSONAL-LOAN", version="1.0.0"),
            AssetRef(id="KP-CREDIT-FRAUD-RULES", version="1.0.0"),
            AssetRef(id="KP-CREDIT-EXCEPTION-MANUAL-REVIEW", version="1.0.0"),
        ],
        dp_refs=[
            AssetRef(id="DP-CUSTOMER-PROFILE", version="1.0.0"),
            AssetRef(id="DP-CREDIT-BUREAU", version="1.0.0"),
            AssetRef(id="DP-APPLICATION", version="1.0.0"),
            AssetRef(id="DP-BEHAVIORAL-SIGNALS", version="1.0.0"),
        ],
        bindings=bindings,
        formulas=formulas,
    )


def _funding() -> Context:
    intent = Intent(
        id="INT-DAILY-FUNDING-PLAN",
        name="Daily funding plan",
        description="Place surplus, hold, or fund a gap using LCR and cash ladder",
        representative_questions=[
            "AED surplus at maturity — place it, hold it, or fund a gap?",
            "What is our LCR headroom today?",
        ],
        keywords=["funding", "liquidity", "surplus", "lcr", "place", "gap", "aed"],
    )
    formulas = [
        Formula(
            id="F-LCR",
            name="LCR ratio",
            expression="hqla_aed / net_outflows_aed",
            input_attributes=["hqla_aed", "net_outflows_aed"],
            result_type="decimal",
            business_expression="HQLA / Net outflows",
            preview="HQLA / Net outflows",
        ),
        Formula(
            id="F-LCR-HEADROOM",
            name="LCR headroom vs buffer",
            expression="(hqla_aed / net_outflows_aed) - lcr_buffer",
            input_attributes=["hqla_aed", "net_outflows_aed", "lcr_buffer"],
            result_type="decimal",
            business_expression="LCR - policy buffer",
            preview="LCR - policy buffer",
        ),
    ]
    bindings = [
        Binding(
            id="B-NOSTRO",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FUNDING-LIQUIDITY-PLACEMENT",
            term="Net Cash",
            dp_id="DP-CASH-NOSTRO",
            attributes=["balance_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-HQLA",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-LIQUIDITY-RISK-POLICY",
            term="HQLA Amount",
            dp_id="DP-SECURITIES-HQLA",
            attributes=["hqla_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-LCR",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-LIQUIDITY-RISK-POLICY",
            term="LCR Headroom",
            formula_id="F-LCR-HEADROOM",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-GAP",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FUNDING-STRATEGY-RULES",
            term="Funding Gap",
            dp_id="DP-BS-CASHFLOWS",
            attributes=["gap_aed"],
            confidence="medium",
            status="approved",
        ),
    ]
    return Context(
        id="CTX-FUNDING-LIQUIDITY-001",
        name="Funding and Liquidity Context",
        business_unit="Treasury",
        domain="treasury",
        sub_domain="liquidity",
        description="Daily AED funding and LCR placement decisions",
        purpose="Place, hold, or fund gaps with policy evidence",
        owner="Treasury ALM",
        steward="Layla Al-Hassan",
        authorized_groups=["treasury", "business", "context_consumers"],
        members=["treasury_manager"],
        effective_date="2026-01-01",
        status="published",
        version="1.0.0",
        use_case_id=UseCaseId.FUNDING_LIQUIDITY.value,
        intents=[intent],
        kp_refs=[
            AssetRef(id="KP-FUNDING-LIQUIDITY-PLACEMENT", version="1.0.0"),
            AssetRef(id="KP-LIQUIDITY-RISK-POLICY", version="1.0.0"),
            AssetRef(id="KP-FUNDING-STRATEGY-RULES", version="1.0.0"),
            AssetRef(id="KP-LIQUIDITY-EXCEPTION-ESCALATION", version="1.0.0"),
            AssetRef(id="KP-LIQUIDITY-CONTINGENCY", version="1.0.0"),
        ],
        dp_refs=[
            AssetRef(id="DP-CASH-NOSTRO", version="1.0.0"),
            AssetRef(id="DP-PAYMENT-FLOWS", version="1.0.0"),
            AssetRef(id="DP-SECURITIES-HQLA", version="1.0.0"),
            AssetRef(id="DP-BS-CASHFLOWS", version="1.0.0"),
        ],
        bindings=bindings,
        formulas=formulas,
    )


def _fx_pnl() -> Context:
    intent = Intent(
        id="INT-EXPLAIN-PNL-MOVE",
        name="Explain PnL move",
        description="Attribute daily FX PnL moves by desk with valuation evidence",
        representative_questions=[
            "Why did USD/AED desk PnL move -1.2M AED today?",
            "Why did FX PnL move today by desk?",
        ],
        keywords=["fx", "pnl", "desk", "attribution", "daily", "usd/aed"],
    )
    formulas = [
        Formula(
            id="F-DAILY-PNL",
            name="Daily PnL decomposition",
            expression="realized_aed + unrealized_mtm_change_aed + carry_aed",
            input_attributes=["realized_aed", "unrealized_mtm_change_aed", "carry_aed"],
            result_type="decimal",
            business_expression="Realized + Unrealized MTM change + Carry",
            preview="Realized + Unrealized MTM change + Carry",
        ),
    ]
    bindings = [
        Binding(
            id="B-DAILY-PNL",
            intent_id=intent.id,
            binding_type="derived",
            kp_id="KP-FX-DAILY-PNL-CONTROLS",
            term="Daily PnL",
            formula_id="F-DAILY-PNL",
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-REALIZED",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FX-PNL-ATTRIBUTION",
            term="Realized PnL",
            dp_id="DP-FX-DAILY-PNL",
            attributes=["realized_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-UNREALIZED",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FX-PNL-ATTRIBUTION",
            term="Unrealized MTM Change",
            dp_id="DP-FX-DAILY-PNL",
            attributes=["unrealized_mtm_change_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-CARRY",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FX-PNL-ATTRIBUTION",
            term="Carry",
            dp_id="DP-FX-DAILY-PNL",
            attributes=["carry_aed"],
            confidence="high",
            status="approved",
        ),
        Binding(
            id="B-VAL-RUN",
            intent_id=intent.id,
            binding_type="direct",
            kp_id="KP-FX-VALUATION-POLICY",
            term="Valuation Run ID",
            dp_id="DP-FX-VALUATION",
            attributes=["valuation_run_id"],
            confidence="high",
            status="approved",
        ),
    ]
    return Context(
        id="CTX-FX-DAILY-PNL-001",
        name="FX Trading and Daily PnL Context",
        business_unit="Markets",
        domain="markets",
        sub_domain="fx",
        description="Daily FX PnL explanation and control",
        purpose="Attribute desk PnL moves with lineage and recon status",
        owner="FX Desk Control",
        steward="Layla Al-Hassan",
        authorized_groups=["treasury", "business", "context_consumers", "risk"],
        members=["treasury_manager", "risk_manager"],
        effective_date="2026-01-01",
        status="published",
        version="1.0.0",
        use_case_id=UseCaseId.FX_DAILY_PNL.value,
        intents=[intent],
        kp_refs=[
            AssetRef(id="KP-FX-DAILY-PNL-CONTROLS", version="1.0.0"),
            AssetRef(id="KP-FX-PNL-ATTRIBUTION", version="1.0.0"),
            AssetRef(id="KP-FX-VALUATION-POLICY", version="1.0.0"),
        ],
        dp_refs=[
            AssetRef(id="DP-FX-DAILY-PNL", version="1.0.0"),
            AssetRef(id="DP-FX-PNL-ATTRIBUTION", version="1.0.0"),
            AssetRef(id="DP-FX-VALUATION", version="1.0.0"),
        ],
        bindings=bindings,
        formulas=formulas,
    )


def build_demo_contexts() -> list[Context]:
    return [_cpty_limit(), _credit(), _funding(), _fx_pnl()]


def seed_demo_contexts(store: ContextStore) -> list[Context]:
    seeded: list[Context] = []
    for ctx in build_demo_contexts():
        # Bypass published immutability for initial seed write
        store.save(ctx)
        snap = store.root / "versions" / f"{ctx.id}_v{ctx.version}.yaml"
        if not snap.exists():
            import yaml

            snap.write_text(
                yaml.safe_dump(ctx.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
            )
        seeded.append(ctx)
    return seeded
