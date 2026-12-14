"""Private AI / ML contracts (Workstream F)."""

from pydantic import BaseModel, Field


class PolicyDecision(BaseModel):
    decision_id: str
    policy: str
    allowed: bool
    reason: str
    checked_at: str
    provider: str
    pii_detected: list[str] = Field(default_factory=list)
    residency: str = "in_bank_only"


class ModelCard(BaseModel):
    model_id: str
    name: str
    kind: str  # llm | ml
    purpose: str
    training_data_summary: str
    metrics: dict = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    owner: str = "Data360 Private AI"
    version: str = "1.0.0"
    as_of: str = "2026-12-14T00:00:00Z"


class DriftView(BaseModel):
    model_id: str
    status: str  # stable | watch | drift
    psi: str = "0.08"
    notes: str = ""
    features_watched: list[str] = Field(default_factory=list)


class ExplainabilityBundle(BaseModel):
    model_id: str
    method: str
    top_features: list[dict] = Field(default_factory=list)
    narrative: str = ""


class ModelRegistryEntry(BaseModel):
    id: str
    name: str
    kind: str
    status: str = "ready"
    provider: str = "local"
    simulated_training: bool = True
    description: str = ""
    metrics: dict = Field(default_factory=dict)
    card: ModelCard | None = None
    drift: DriftView | None = None
    explainability: ExplainabilityBundle | None = None


class PredictRequest(BaseModel):
    model_id: str
    features: dict = Field(default_factory=dict)


class PredictResult(BaseModel):
    model_id: str
    prediction: dict
    explanation: ExplainabilityBundle | None = None
    policy: PolicyDecision | None = None
    as_of: str = "2026-12-14T00:00:00Z"


class LlmRequest(BaseModel):
    prompt: str
    purpose: str = "assistant"
    context_id: str | None = None
    allow_cloud: bool = False


class LlmResponse(BaseModel):
    text: str
    provider: str
    policy: PolicyDecision
    deterministic: bool = True
    model_id: str = "deterministic-local"
