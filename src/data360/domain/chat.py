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


class BiPayload(BaseModel):
    """Small table/chart payload for hybrid BI rendering in chat UI."""

    kind: Literal["table", "chart"] = "table"
    title: str = ""
    columns: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    series: list[dict[str, Any]] = Field(default_factory=list)


class ShowYourWork(BaseModel):
    context_id: str | None = None
    intent_id: str | None = None
    kp_ids: list[str] = Field(default_factory=list)
    dp_ids: list[str] = Field(default_factory=list)
    bindings: list[str] = Field(default_factory=list)
    query_description: str = ""
    lineage: list[str] = Field(default_factory=list)
    audit_id: str | None = None
    as_of: str | None = None
    approval_required: bool = False
    approval_reason: str | None = None


class ChatAnswer(BaseModel):
    decision: str | None = None
    summary: str
    context_id: str | None = None
    intent_id: str | None = None
    kp_ids: list[str] = Field(default_factory=list)
    dp_ids: list[str] = Field(default_factory=list)
    metrics: list[MetricValue] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    bi: list[BiPayload] = Field(default_factory=list)
    show_your_work: ShowYourWork | None = None
    lineage_run_id: str | None = None
    audit_id: str | None = None
    status: str = "ok"
    detail: dict[str, Any] = Field(default_factory=dict)
