"""Knowledge Product contracts (subset for foundation)."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class KnowledgeProductSummary(BaseModel):
    id: str
    name: str
    domain: str
    status: str = "draft"
    version: str = "0.1.0"
    owner: str = ""
    business_summary: str = ""


class KnowledgeProduct(KnowledgeProductSummary):
    sub_domain: str = ""
    decisions_supported: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    rules: list[dict[str, Any]] = Field(default_factory=list)
    thresholds_and_limits: list[dict[str, Any]] = Field(default_factory=list)
    exceptions: list[dict[str, Any]] = Field(default_factory=list)
    confidence: dict[str, Any] = Field(default_factory=dict)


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
