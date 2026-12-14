"""Build committed seed KP YAML files (run: python -m data360.knowledge.seed_builder)."""

from __future__ import annotations

from pathlib import Path

from data360.domain.knowledge import (
    AuditEvent,
    ConfidenceScore,
    DecisionFlow,
    DecisionFlowStep,
    DerivedTerm,
    EntityAttribute,
    FinalDecisionLogic,
    GovernanceMeta,
    KnowledgeException,
    KnowledgeProduct,
    KnowledgeRule,
    RuleFailure,
    SourceEvidence,
    ThresholdLimit,
)
from data360.knowledge.store import dump_kp

SEED_DIR = Path(__file__).resolve().parent / "seed"


def _conf(level: str, rationale: str) -> ConfidenceScore:
    scores = {"high": 0.9, "medium": 0.62, "low": 0.35}
    return ConfidenceScore(level=level, score=scores[level], rationale=rationale)  # type: ignore[arg-type]


def build_seed_kps() -> list[KnowledgeProduct]:
    return [
        _cpty_limit(),
        _credit_decision(),
        _funding(),
        _fx_pnl(),
        _exposure_method(),
        _desk_note(),
    ]


def write_seed_kps() -> list[Path]:
    SEED_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for kp in build_seed_kps():
        path = SEED_DIR / f"{kp.id}.yaml"
        path.write_text(dump_kp(kp), encoding="utf-8")
        written.append(path)
    return written


def _cpty_limit() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-CPTY-LIMIT-HEADROOM",
        name="Counterparty limit headroom",
        domain="treasury",
        sub_domain="limits",
        category="limits",
        taxonomy=["treasury", "limits"],
        description="Enterprise counterparty limit decisioning for pre-deal checks.",
        business_summary=(
            "Decide approve / refer / block for a proposed treasury trade using limit "
            "utilization after netting eligible CSA collateral. Available Headroom = "
            "Limit − Net Exposure."
        ),
        status="approved",
        version="1.0.0",
        owner="Treasury Risk",
        business_unit="Treasury",
        confidence_overall="high",
        keywords=["limit", "headroom", "exposure", "utilization", "counterparty"],
        synonyms=["available headroom", "unused capacity", "credit line"],
        entities=[
            EntityAttribute(entity="Counterparty", attributes=["legal_name", "golden_id", "rating"]),
            EntityAttribute(entity="Limit", attributes=["product", "tenor", "limit_aed"]),
            EntityAttribute(entity="Exposure", attributes=["mtm_aed", "pfe_aed", "net_exposure"]),
        ],
        derived_terms=[
            DerivedTerm(
                term="Available Headroom",
                definition="Remaining capacity under the limit after net exposure.",
                business_formula="limit_aed - (mtm_aed + pfe_aed - collateral_aed)",
                uses=["limit_aed", "mtm_aed", "pfe_aed", "collateral_aed"],
            ),
            DerivedTerm(
                term="Limit Utilization %",
                definition="Net exposure as a share of the limit.",
                business_formula="net_exposure / limit_aed",
                uses=["net_exposure", "limit_aed"],
            ),
            DerivedTerm(
                term="Net Exposure",
                definition="MTM + PFE − eligible collateral held.",
                business_formula="mtm_aed + pfe_aed - collateral_aed",
                uses=["mtm_aed", "pfe_aed", "collateral_aed"],
            ),
        ],
        decisions_supported=["approve", "refer", "block"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Utilization below amber threshold",
                business_rule=(
                    "If limit utilization is below 80%, the proposed trade may be approved."
                ),
                sequence=1,
                if_rule_fails=RuleFailure(decision="approve", reason="Utilization within policy band"),
                source=SourceEvidence(
                    document_id="DOC-COUNTERPARTY_LIMIT_FRAMEWORK_V2",
                    document_name="counterparty_limit_framework_v2",
                    document_version="2",
                    page=1,
                    snippet="utilization < 80% → Approve",
                    location="p.1",
                ),
                confidence=_conf("high", "Enterprise v2 decision matrix"),
            ),
            KnowledgeRule(
                id="R2",
                name="Utilization in refer band",
                business_rule=(
                    "If limit utilization is between 80% and 100%, refer to a credit officer "
                    "before booking."
                ),
                sequence=2,
                dependencies=["R1"],
                if_rule_fails=RuleFailure(
                    decision="refer", reason="Utilization requires supervisory review"
                ),
                source=SourceEvidence(
                    document_id="DOC-COUNTERPARTY_LIMIT_FRAMEWORK_V2",
                    document_name="counterparty_limit_framework_v2",
                    page=1,
                    snippet="80%–100% → Refer",
                    location="p.1",
                ),
                confidence=_conf("high", "Enterprise v2 decision matrix"),
            ),
            KnowledgeRule(
                id="R3",
                name="Utilization breach",
                business_rule=(
                    "If limit utilization exceeds 100% and no approved temporary excess exists, "
                    "block the trade."
                ),
                sequence=3,
                dependencies=["R2"],
                if_rule_fails=RuleFailure(
                    decision="block", reason="Limit breach without exception"
                ),
                source=SourceEvidence(
                    document_id="DOC-COUNTERPARTY_LIMIT_FRAMEWORK_V2",
                    document_name="counterparty_limit_framework_v2",
                    page=1,
                    snippet=">100% → Block unless an approved temporary excess exception exists",
                    location="p.1",
                ),
                confidence=_conf("high", "Enterprise v2 decision matrix"),
            ),
        ],
        thresholds_and_limits=[
            ThresholdLimit(
                name="utilization_amber",
                value="0.80",
                unit="ratio",
                description="Refer band starts at 80% utilization (enterprise v2)",
                confidence=_conf("high", "Explicit in POL-CPTY-LIMIT-2026-v2"),
            ),
            ThresholdLimit(
                name="utilization_hard",
                value="1.00",
                unit="ratio",
                description="Hard block above 100% without exception",
                confidence=_conf("high", "Explicit in enterprise decision matrix"),
            ),
        ],
        exceptions=[
            KnowledgeException(
                name="Temporary excess",
                if_exception_applies=(
                    "An approved temporary excess exception is in force for the counterparty "
                    "and tenor."
                ),
                if_exception_fails=(
                    "If the exception has expired or is not approved, apply hard block."
                ),
                decision="refer",
                confidence=_conf("high", "Named in enterprise decision matrix"),
            )
        ],
        decision_flow=DecisionFlow(
            source="approved",
            steps=["compute_exposure", "apply_collateral", "compare_limit", "decide"],
            nodes=[
                DecisionFlowStep(id="S1", label="Compute Exposure", next_steps=["S2"]),
                DecisionFlowStep(id="S2", label="Apply Collateral", next_steps=["S3"]),
                DecisionFlowStep(id="S3", label="Compare Limit", next_steps=["S4"]),
                DecisionFlowStep(id="S4", label="Decide"),
            ],
        ),
        final_decision_logic=FinalDecisionLogic(
            decision_order=["approve", "refer", "block"],
            possible_decisions=["approve", "refer", "block"],
        ),
        required_data_inputs=["limit_aed", "mtm_aed", "pfe_aed", "collateral_aed"],
        source=SourceEvidence(
            document_id="DOC-COUNTERPARTY_LIMIT_FRAMEWORK_V2",
            document_name="counterparty_limit_framework_v2",
            document_version="2",
            section="Decision matrix",
            page=1,
            snippet="utilization < 80% → Approve; 80%–100% → Refer; >100% → Block",
            location="p.1",
        ),
        governance=GovernanceMeta(
            owner="Treasury Risk",
            owning_function="Treasury Risk",
            steward="Treasury Risk",
            business_unit="Treasury",
            status="approved",
            version="1.0.0",
            created_at="2026-12-01T00:00:00Z",
            created_by="seed",
            last_changed_at="2026-12-14T00:00:00Z",
            last_changed_by="seed",
            last_reviewed_at="2026-12-14T00:00:00Z",
            last_reviewed_by="governance_lead",
            approved_at="2026-12-14T00:00:00Z",
            approved_by="governance_lead",
            effective_from="2026-06-01",
            expiry_date="2027-06-01",
            review_cadence="12_months",
            authoritative=True,
            shared_with_bus=["Risk"],
        ),
        confidence=_conf("high", "Seeded from authoritative enterprise v2 policy; human-approved."),
        audit_trail=[
            AuditEvent(
                ts="2026-12-14T00:00:00Z",
                actor="governance_lead",
                action="approve",
                detail="Seeded approved KP for demo",
                change_reason="demo_seed",
            )
        ],
        config_version="1.0.0",
        extractor="seed",
        source_fingerprint="seed-cpty-v2",
        use_cases=["UC-CPTY-LIMIT"],
    )


def _credit_decision() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-CREDIT-DECISION",
        name="Credit decision — personal loan",
        domain="credit",
        sub_domain="underwriting",
        status="approved",
        version="1.0.0",
        owner="Credit Risk",
        business_unit="Credit",
        confidence_overall="high",
        business_summary=(
            "Underwrite personal loan applications using bureau score, DTI and fraud screens."
        ),
        keywords=["credit", "personal loan", "DTI", "bureau score", "underwriting"],
        synonyms=["loan decision", "credit underwriting"],
        entities=[
            EntityAttribute(entity="Applicant", attributes=["customer_id", "income", "employment"]),
            EntityAttribute(entity="Application", attributes=["product", "amount_aed", "tenor"]),
            EntityAttribute(
                entity="CreditProfile", attributes=["bureau_score", "internal_score", "dti"]
            ),
        ],
        derived_terms=[
            DerivedTerm(
                term="Debt-to-Income (DTI)",
                business_formula="total_debt_service / monthly_income",
                uses=["total_debt_service", "monthly_income"],
            )
        ],
        decisions_supported=["approve", "refer", "decline"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Minimum bureau score",
                business_rule="Decline if bureau score is below the product minimum threshold (650).",
                sequence=1,
                if_rule_fails=RuleFailure(
                    decision="decline", reason="Bureau score below policy minimum"
                ),
                confidence=_conf("high", "Product policy threshold"),
            ),
            KnowledgeRule(
                id="R2",
                name="Debt-to-income gate",
                business_rule=(
                    "If DTI exceeds 45%, refer for manual underwriting; if DTI exceeds 55%, decline."
                ),
                sequence=2,
                dependencies=["R1"],
                if_rule_fails=RuleFailure(decision="refer", reason="DTI outside auto-approve band"),
                confidence=_conf(
                    "high", "Conflicts with outdated 50% flyer — enterprise policy prevails"
                ),
            ),
            KnowledgeRule(
                id="R3",
                name="Fraud signal",
                business_rule=(
                    "If an active fraud signal is present, route to manual review and do not "
                    "auto-approve."
                ),
                sequence=3,
                dependencies=["R2"],
                if_rule_fails=RuleFailure(
                    decision="refer", reason="Fraud signal requires manual review"
                ),
                confidence=_conf("high", "Cross-referenced fraud rules"),
            ),
        ],
        thresholds_and_limits=[
            ThresholdLimit(name="bureau_score_min", value="650", unit="score"),
            ThresholdLimit(name="dti_refer", value="0.45", unit="ratio"),
            ThresholdLimit(name="dti_decline", value="0.55", unit="ratio"),
        ],
        exceptions=[
            KnowledgeException(
                name="Manual review override",
                if_exception_applies=(
                    "Credit officer documents compensating factors and obtains dual approval."
                ),
                if_exception_fails="Without dual approval the decline/refer decision stands.",
                decision="approve",
            )
        ],
        decision_flow=DecisionFlow(
            steps=["score_applicant", "compute_dti", "check_fraud", "decide"],
            nodes=[
                DecisionFlowStep(id="S1", label="Score Applicant", next_steps=["S2"]),
                DecisionFlowStep(id="S2", label="Compute DTI", next_steps=["S3"]),
                DecisionFlowStep(id="S3", label="Check Fraud", next_steps=["S4"]),
                DecisionFlowStep(id="S4", label="Decide"),
            ],
        ),
        final_decision_logic=FinalDecisionLogic(
            decision_order=["approve", "refer", "decline"],
            possible_decisions=["approve", "refer", "decline"],
        ),
        source=SourceEvidence(
            document_id="DOC-CREDIT_DECISION_POLICY",
            document_name="credit_decision_policy",
            page=1,
            location="p.1",
        ),
        governance=GovernanceMeta(
            owner="Credit Risk",
            business_unit="Credit",
            status="approved",
            version="1.0.0",
            approved_at="2026-12-14T00:00:00Z",
            approved_by="governance_lead",
            effective_from="2026-04-01",
            expiry_date="2027-04-01",
            review_cadence="12_months",
            authoritative=True,
        ),
        confidence=_conf("high", "Seeded approved credit decision KP"),
        config_version="1.0.0",
        extractor="seed",
        source_fingerprint="seed-credit",
        use_cases=["UC-CREDIT-DECISION"],
    )


def _funding() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-FUNDING-LIQUIDITY-PLACEMENT",
        name="Funding and liquidity placement",
        domain="treasury",
        sub_domain="liquidity",
        status="approved",
        version="1.0.0",
        owner="Treasury ALM",
        business_unit="Treasury",
        confidence_overall="high",
        business_summary=(
            "Decide whether to place overnight, borrow, hold or escalate based on cash "
            "surplus/gap and LCR buffer."
        ),
        keywords=["funding", "liquidity", "LCR", "placement", "gap"],
        synonyms=["cash placement", "funding plan"],
        entities=[
            EntityAttribute(entity="CashPosition", attributes=["nostro_balance", "currency"]),
            EntityAttribute(entity="MaturityLadder", attributes=["tenor_bucket", "gap_aed"]),
            EntityAttribute(entity="HQLA", attributes=["hqla_aed", "encumbered"]),
        ],
        derived_terms=[
            DerivedTerm(
                term="Net cash",
                business_formula="nostros + expected_in - expected_out",
                uses=["nostros", "expected_in", "expected_out"],
            ),
            DerivedTerm(
                term="LCR headroom",
                business_formula="HQLA / net_outflows",
                uses=["HQLA", "net_outflows"],
            ),
        ],
        decisions_supported=["place_overnight", "borrow", "hold", "escalate"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Surplus overnight placement",
                business_rule=(
                    "If AED surplus at maturity and LCR is at or above the internal buffer, "
                    "prefer overnight placement with an approved counterparty."
                ),
                sequence=1,
                if_rule_fails=RuleFailure(decision="hold", reason="Insufficient LCR headroom"),
                confidence=_conf("high", "Funding strategy rules"),
            ),
            KnowledgeRule(
                id="R2",
                name="Funding gap",
                business_rule=(
                    "If a 1W–1M tenor bucket shows a funding gap beyond tolerance, borrow via "
                    "MM or repo before FX swap funding unless cheaper all-in after limit check."
                ),
                sequence=2,
                dependencies=["R1"],
                if_rule_fails=RuleFailure(decision="escalate", reason="Lines insufficient for gap"),
                confidence=_conf("high", "Funding strategy rules"),
            ),
            KnowledgeRule(
                id="R3",
                name="LCR buffer breach risk",
                business_rule=(
                    "If projected LCR falls below the internal buffer, hold surplus and escalate "
                    "to liquidity risk."
                ),
                sequence=3,
                dependencies=["R2"],
                if_rule_fails=RuleFailure(decision="escalate", reason="LCR buffer at risk"),
                confidence=_conf("medium", "Cross-doc with liquidity risk policy"),
            ),
        ],
        thresholds_and_limits=[
            ThresholdLimit(name="lcr_internal_buffer", value="1.10", unit="ratio"),
            ThresholdLimit(name="gap_tolerance_aed", value="5000000", unit="AED"),
        ],
        exceptions=[
            KnowledgeException(
                name="Intraday stress",
                if_exception_applies="Liquidity contingency playbook is activated by ALCO chair.",
                if_exception_fails="Without contingency activation, standard placement rules apply.",
                decision="escalate",
            )
        ],
        decision_flow=DecisionFlow(
            steps=["measure_cash", "build_ladder", "check_lcr", "decide_placement"]
        ),
        final_decision_logic=FinalDecisionLogic(
            decision_order=["place_overnight", "borrow", "hold", "escalate"],
            possible_decisions=["place_overnight", "borrow", "hold", "escalate"],
        ),
        source=SourceEvidence(
            document_id="DOC-FUNDING_STRATEGY_RULES",
            document_name="funding_strategy_rules",
            page=1,
            location="p.1",
        ),
        governance=GovernanceMeta(
            owner="Treasury ALM",
            business_unit="Treasury",
            status="approved",
            version="1.0.0",
            approved_at="2026-12-14T00:00:00Z",
            approved_by="governance_lead",
            effective_from="2026-01-01",
            expiry_date="2027-01-01",
            review_cadence="6_months",
            authoritative=True,
        ),
        confidence=_conf("high", "Seeded funding/liquidity KP"),
        config_version="1.0.0",
        extractor="seed",
        source_fingerprint="seed-funding",
        use_cases=["UC-FUNDING-LIQUIDITY"],
    )


def _fx_pnl() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-FX-DAILY-PNL-CONTROLS",
        name="FX daily PnL controls",
        domain="treasury",
        sub_domain="fx_pnl",
        status="approved",
        version="1.0.0",
        owner="FX Desk Control",
        business_unit="Treasury",
        confidence_overall="high",
        business_summary=(
            "Accept, investigate or escalate daily FX PnL based on attribution residual, "
            "valuation completeness and double-count recon."
        ),
        keywords=["FX", "PnL", "attribution", "valuation", "desk control"],
        synonyms=["daily profit and loss", "MTM PnL"],
        entities=[
            EntityAttribute(entity="FXTrade", attributes=["trade_id", "pair", "notional"]),
            EntityAttribute(
                entity="PnLAttribution", attributes=["realized", "unrealized", "carry", "other"]
            ),
            EntityAttribute(entity="ValuationRun", attributes=["run_id", "as_of", "rate_source"]),
        ],
        derived_terms=[
            DerivedTerm(
                term="Daily PnL",
                business_formula="realized + unrealized_mtm_change + carry",
                uses=["realized", "unrealized_mtm_change", "carry"],
            )
        ],
        decisions_supported=["accept", "investigate", "escalate"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Attribution residual tolerance",
                business_rule=(
                    "If the unexplained Other attribution bucket exceeds AED 50,000, investigate "
                    "before accepting daily PnL."
                ),
                sequence=1,
                if_rule_fails=RuleFailure(
                    decision="investigate", reason="Attribution residual above tolerance"
                ),
                confidence=_conf("high", "FX PnL control policy"),
            ),
            KnowledgeRule(
                id="R2",
                name="Valuation completeness",
                business_rule=(
                    "Do not accept daily PnL if the EOD valuation run is incomplete or rate "
                    "snapshot time skew exceeds 15 minutes."
                ),
                sequence=2,
                dependencies=["R1"],
                if_rule_fails=RuleFailure(
                    decision="escalate", reason="Valuation incomplete or skewed"
                ),
                confidence=_conf("high", "FX PnL control policy"),
            ),
            KnowledgeRule(
                id="R3",
                name="Double-count check",
                business_rule=(
                    "If the same economic trade appears in parallel booking systems without a "
                    "cancel/amend link, escalate for recon."
                ),
                sequence=3,
                dependencies=["R2"],
                if_rule_fails=RuleFailure(
                    decision="escalate", reason="Potential double count across systems"
                ),
                confidence=_conf("medium", "Operational control from parallel-system risk"),
            ),
        ],
        thresholds_and_limits=[
            ThresholdLimit(name="attribution_other_tolerance_aed", value="50000", unit="AED"),
            ThresholdLimit(name="rate_snapshot_skew_minutes", value="15", unit="minutes"),
        ],
        exceptions=[
            KnowledgeException(
                name="Known system outage",
                if_exception_applies=(
                    "Control tower logs a known feed outage and desk head signs off same day."
                ),
                if_exception_fails="Without same-day sign-off, escalate residual breaks.",
                decision="accept",
            )
        ],
        decision_flow=DecisionFlow(
            steps=["run_valuation", "attribute_pnl", "recon_check", "accept_or_escalate"]
        ),
        final_decision_logic=FinalDecisionLogic(
            decision_order=["accept", "investigate", "escalate"],
            possible_decisions=["accept", "investigate", "escalate"],
        ),
        source=SourceEvidence(
            document_id="DOC-FX_TRADING_LIMITS_PNL_CONTROL",
            document_name="fx_trading_limits_pnl_control",
            page=1,
            location="p.1",
        ),
        governance=GovernanceMeta(
            owner="FX Desk Control",
            business_unit="Treasury",
            status="approved",
            version="1.0.0",
            approved_at="2026-12-14T00:00:00Z",
            approved_by="governance_lead",
            effective_from="2026-01-01",
            expiry_date="2027-01-01",
            review_cadence="12_months",
            authoritative=True,
        ),
        confidence=_conf("high", "Seeded FX daily PnL controls KP"),
        config_version="1.0.0",
        extractor="seed",
        source_fingerprint="seed-fx",
        use_cases=["UC-FX-DAILY-PNL"],
    )


def _exposure_method() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-CPTY-EXPOSURE-MTM-PFE",
        name="Exposure methodology — MTM and PFE",
        domain="risk",
        sub_domain="methodology",
        status="approved",
        version="1.0.0",
        owner="Market Risk Methodology",
        business_unit="Risk",
        confidence_overall="high",
        business_summary=(
            "Define how current MTM and potential future exposure are calculated for limit "
            "utilization."
        ),
        keywords=["MTM", "PFE", "exposure", "methodology"],
        synonyms=["potential future exposure"],
        decisions_supported=["use_official_mtm", "flag_provisional"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Official EOD curves",
                business_rule=(
                    "Mark-to-market uses official EOD mid curves; provisional MTM cannot support "
                    "binding limit decisions."
                ),
                sequence=1,
                if_rule_fails=RuleFailure(
                    decision="flag_provisional", reason="Late or provisional MTM"
                ),
                confidence=_conf("high", "Methodology policy"),
            )
        ],
        thresholds_and_limits=[
            ThresholdLimit(name="pfe_factor_fx_swap", value="0.10", unit="ratio")
        ],
        decision_flow=DecisionFlow(steps=["select_curves", "compute_mtm", "apply_pfe_factor"]),
        governance=GovernanceMeta(
            owner="Market Risk Methodology",
            business_unit="Risk",
            status="approved",
            version="1.0.0",
            authoritative=True,
            approved_at="2026-12-14T00:00:00Z",
            approved_by="governance_lead",
            effective_from="2026-01-01",
            expiry_date="2027-01-01",
            review_cadence="12_months",
        ),
        confidence=_conf("high", "Seed"),
        source=SourceEvidence(
            document_id="DOC-EXPOSURE_METHODOLOGY_MTM_PFE",
            document_name="exposure_methodology_mtm_pfe",
        ),
        use_cases=["UC-CPTY-LIMIT"],
        extractor="seed",
        config_version="1.0.0",
    )


def _desk_note() -> KnowledgeProduct:
    return KnowledgeProduct(
        id="KP-CPTY-DESK-LIMIT-NOTE",
        name="DXB FX desk limit operating note",
        domain="treasury",
        sub_domain="limits",
        status="ready_for_review",
        version="0.1.0",
        owner="FX Desk Head",
        business_unit="Treasury",
        confidence_overall="low",
        business_summary=(
            "Informal DXB FX desk operating note allowing clear-to-trade under 85% utilization. "
            "CONFLICTS with enterprise 80% refer threshold."
        ),
        keywords=["desk note", "spare limit", "85%", "clear-to-trade"],
        synonyms=["spare limit"],
        decisions_supported=["approve", "refer"],
        rules=[
            KnowledgeRule(
                id="R1",
                name="Desk clear-to-trade band",
                business_rule=(
                    "Dealers may treat utilization under 85% as clear-to-trade without referral."
                ),
                sequence=1,
                if_rule_fails=RuleFailure(
                    decision="refer", reason="Above desk informal threshold"
                ),
                confidence=_conf("low", "Informal desk note — not Board policy"),
                source=SourceEvidence(
                    document_id="DOC-DXB_FX_DESK_LIMIT_NOTE",
                    document_name="dxb_fx_desk_limit_note",
                    page=1,
                    snippet="utilization under 85% as clear-to-trade",
                    location="p.1",
                ),
            )
        ],
        thresholds_and_limits=[
            ThresholdLimit(
                name="utilization_amber",
                value="0.85",
                unit="ratio",
                description="Informal desk refer threshold (CONFLICTS with enterprise 80%)",
                confidence=_conf("low", "Conflicts with KP-CPTY-LIMIT-HEADROOM"),
            )
        ],
        decision_flow=DecisionFlow(steps=["check_utilization", "desk_decide"]),
        governance=GovernanceMeta(
            owner="FX Desk Head",
            business_unit="Treasury",
            status="ready_for_review",
            version="0.1.0",
            authoritative=False,
            requires_supervisor=True,
            created_at="2026-12-14T00:00:00Z",
            created_by="seed",
            review_cadence="6_months",
            expiry_date="2027-06-01",
        ),
        confidence=_conf(
            "low", "Extracted from informal desk note; conflicts with enterprise policy"
        ),
        source=SourceEvidence(
            document_id="DOC-DXB_FX_DESK_LIMIT_NOTE",
            document_name="dxb_fx_desk_limit_note",
            page=1,
            location="p.1",
        ),
        use_cases=["UC-CPTY-LIMIT"],
        extractor="seed",
        config_version="1.0.0",
        source_fingerprint="seed-desk",
    )


def main() -> None:
    paths = write_seed_kps()
    for path in paths:
        print(f"wrote {path}")
    print(f"done {len(paths)}")


if __name__ == "__main__":
    main()
