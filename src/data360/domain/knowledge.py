"""Knowledge Product contracts (five-component KP schema)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

KpStatus = Literal[
    "draft",
    "extracted",
    "ready_for_review",
    "in_review",
    "approved",
    "published",
    "expiring_soon",
    "expired",
    "retired",
    "superseded",
]

ConfidenceLevel = Literal["high", "medium", "low"]


class ConfidenceScore(BaseModel):
    level: ConfidenceLevel = "medium"
    score: float = Field(default=0.5, ge=0.0, le=1.0)
    rationale: str = ""
    factors: list[str] = Field(default_factory=list)


class SourceEvidence(BaseModel):
    document_id: str = ""
    document_name: str = ""
    document_version: str = "1"
    section: str = ""
    page: int | None = None
    snippet: str = ""
    location: str = ""


class DerivedTerm(BaseModel):
    term: str
    definition: str = ""
    business_formula: str = ""
    uses: list[str] = Field(default_factory=list)


class EntityAttribute(BaseModel):
    entity: str
    attributes: list[str] = Field(default_factory=list)
    definition: str = ""


class RuleFailure(BaseModel):
    decision: str
    reason: str = ""


class KnowledgeRule(BaseModel):
    id: str
    name: str = ""
    business_rule: str
    uses: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    attributes: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    exceptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    sequence: int = 1
    if_rule_fails: RuleFailure | None = None
    source: SourceEvidence | None = None
    confidence: ConfidenceScore = Field(default_factory=ConfidenceScore)


class ThresholdLimit(BaseModel):
    name: str
    value: str
    unit: str = ""
    description: str = ""
    applies_to: str = ""
    confidence: ConfidenceScore = Field(default_factory=ConfidenceScore)
    source: SourceEvidence | None = None


class KnowledgeException(BaseModel):
    name: str
    if_exception_applies: str
    if_exception_fails: str = ""
    decision: str = ""
    confidence: ConfidenceScore = Field(default_factory=ConfidenceScore)
    source: SourceEvidence | None = None


class DecisionFlowStep(BaseModel):
    id: str
    label: str
    description: str = ""
    next_steps: list[str] = Field(default_factory=list)


class DecisionFlow(BaseModel):
    source: str = "extracted"
    steps: list[str] = Field(default_factory=list)
    nodes: list[DecisionFlowStep] = Field(default_factory=list)


class FinalDecisionLogic(BaseModel):
    decision_order: list[str] = Field(default_factory=list)
    possible_decisions: list[str] = Field(default_factory=list)


class GovernanceMeta(BaseModel):
    owner: str = ""
    owning_function: str = ""
    steward: str = ""
    business_unit: str = ""
    status: KpStatus = "draft"
    version: str = "0.1.0"
    created_at: str = ""
    created_by: str = ""
    last_changed_at: str = ""
    last_changed_by: str = ""
    last_reviewed_at: str = ""
    last_reviewed_by: str = ""
    approved_at: str = ""
    approved_by: str = ""
    effective_from: str = ""
    expiry_date: str = ""
    review_cadence: str = "12_months"
    authoritative: bool = False
    shared_with_bus: list[str] = Field(default_factory=list)
    requires_supervisor: bool = False


class AuditEvent(BaseModel):
    ts: str
    actor: str
    action: str
    detail: str = ""
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    change_reason: str = ""
    comment: str = ""


class KnowledgeProductSummary(BaseModel):
    id: str
    name: str
    domain: str
    status: KpStatus = "draft"
    version: str = "0.1.0"
    owner: str = ""
    business_summary: str = ""
    business_unit: str = ""
    confidence_overall: ConfidenceLevel = "medium"


class KnowledgeProduct(KnowledgeProductSummary):
    """Full KP card — five components, plain-English packaging."""

    sub_domain: str = ""
    category: str = ""
    taxonomy: list[str] = Field(default_factory=list)
    description: str = ""

    # Business concepts
    keywords: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    entities: list[EntityAttribute] = Field(default_factory=list)
    derived_terms: list[DerivedTerm] = Field(default_factory=list)

    # Business knowledge
    decisions_supported: list[str] = Field(default_factory=list)
    rules: list[KnowledgeRule] = Field(default_factory=list)
    thresholds_and_limits: list[ThresholdLimit] = Field(default_factory=list)
    exceptions: list[KnowledgeException] = Field(default_factory=list)
    decision_flow: DecisionFlow = Field(default_factory=DecisionFlow)
    final_decision_logic: FinalDecisionLogic = Field(default_factory=FinalDecisionLogic)
    required_data_inputs: list[str] = Field(default_factory=list)

    # Source evidence
    source: SourceEvidence = Field(default_factory=SourceEvidence)
    source_sections: list[SourceEvidence] = Field(default_factory=list)

    # Governance
    governance: GovernanceMeta = Field(default_factory=GovernanceMeta)
    confidence: ConfidenceScore = Field(default_factory=ConfidenceScore)
    audit_trail: list[AuditEvent] = Field(default_factory=list)

    # Packaging metadata (not shown in business UI by default)
    config_version: str = "1.0.0"
    extractor: str = "heuristic"
    source_fingerprint: str = ""
    use_cases: list[str] = Field(default_factory=list)
