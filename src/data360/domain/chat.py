"""Chat and BI metric contracts."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class MetricValue(BaseModel):
    id: str
    label: str
    value: str
    unit: str = "string"
    currency: str | None = None
    as_of: str | None = None
    dp_id: str | None = None
    formula_id: str | None = None


class Evidence(BaseModel):
    kind: Literal["rule", "query", "document", "lineage"]
    ref: str
    snippet: str


class ChatRequest(BaseModel):
    question: str
    use_case_id: str | None = None
    context_id: str | None = None
    persona: str | None = None


class ChatAnswer(BaseModel):
    decision: str | None = None
    summary: str
    context_id: str | None = None
    intent_id: str | None = None
    kp_ids: list[str] = Field(default_factory=list)
    dp_ids: list[str] = Field(default_factory=list)
    metrics: list[MetricValue] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    lineage_run_id: str | None = None
    audit_id: str | None = None
    status: str = "ok"
    detail: dict[str, Any] = Field(default_factory=dict)
