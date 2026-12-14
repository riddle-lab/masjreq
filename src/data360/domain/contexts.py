"""Context layer contracts."""

from typing import Literal

from pydantic import BaseModel, Field

ContextStatus = Literal["draft", "in_review", "published", "deprecated", "review_required"]
BindingType = Literal["direct", "multi", "derived", "knowledge_only"]
ConfidenceLevel = Literal["high", "medium", "low"]


class Intent(BaseModel):
    id: str
    name: str
    description: str = ""
    representative_questions: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class Binding(BaseModel):
    id: str
    intent_id: str
    binding_type: BindingType
    kp_id: str
    term: str
    dp_id: str | None = None
    attributes: list[str] = Field(default_factory=list)
    formula_id: str | None = None
    confidence: ConfidenceLevel = "medium"
    status: Literal["draft", "approved"] = "draft"
    owner: str | None = None
    version: str = "1.0.0"


class Formula(BaseModel):
    id: str
    name: str
    expression: str
    input_attributes: list[str] = Field(default_factory=list)
    result_type: Literal["decimal", "boolean", "string"] = "decimal"
    preview: str | None = None
    business_expression: str | None = None


class AssetRef(BaseModel):
    id: str
    version: str = "1.0.0"


class Context(BaseModel):
    id: str
    name: str
    business_unit: str = "Treasury"
    domain: str = "treasury"
    sub_domain: str = ""
    description: str = ""
    purpose: str = ""
    owner: str = ""
    steward: str = ""
    authorized_groups: list[str] = Field(default_factory=list)
    members: list[str] = Field(default_factory=list)
    effective_date: str | None = None
    review_cadence: str = "12_months"
    status: ContextStatus = "draft"
    version: str = "0.1.0"
    use_case_id: str | None = None
    impact_flag: str | None = None
    intents: list[Intent] = Field(default_factory=list)
    kp_refs: list[AssetRef] = Field(default_factory=list)
    dp_refs: list[AssetRef] = Field(default_factory=list)
    bindings: list[Binding] = Field(default_factory=list)
    formulas: list[Formula] = Field(default_factory=list)


class ValidationResult(BaseModel):
    ok: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    kind: str
    label: str
    meta: dict[str, str] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str


class ContextGraphView(BaseModel):
    context_id: str
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class Recommendation(BaseModel):
    kind: Literal["kp", "dp", "binding"]
    id: str
    label: str
    confidence: ConfidenceLevel
    rationale: str
    payload: dict = Field(default_factory=dict)
