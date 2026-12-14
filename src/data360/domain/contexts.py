"""Context layer contracts."""

from typing import Literal

from pydantic import BaseModel, Field


class Intent(BaseModel):
    id: str
    name: str
    description: str = ""
    representative_questions: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class Binding(BaseModel):
    id: str
    intent_id: str
    binding_type: Literal["direct", "multi", "derived", "knowledge_only"]
    kp_id: str
    term: str
    dp_id: str | None = None
    attributes: list[str] = Field(default_factory=list)
    formula_id: str | None = None
    confidence: Literal["high", "medium", "low"] = "medium"
    status: Literal["draft", "approved"] = "draft"


class Formula(BaseModel):
    id: str
    name: str
    expression: str
    input_attributes: list[str] = Field(default_factory=list)
    result_type: Literal["decimal", "boolean", "string"] = "decimal"
    preview: str | None = None


class Context(BaseModel):
    id: str
    name: str
    business_unit: str = "Treasury"
    domain: str = "treasury"
    description: str = ""
    owner: str = ""
    status: str = "draft"
    version: str = "0.1.0"
    intents: list[Intent] = Field(default_factory=list)
    kp_refs: list[dict[str, str]] = Field(default_factory=list)
    dp_refs: list[dict[str, str]] = Field(default_factory=list)
    bindings: list[Binding] = Field(default_factory=list)
    formulas: list[Formula] = Field(default_factory=list)
