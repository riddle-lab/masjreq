"""Lineage event contract."""

from pydantic import BaseModel, Field


class NodeRef(BaseModel):
    kind: str
    id: str


class LineageEvent(BaseModel):
    event_id: str
    ts: str
    action: str
    inputs: list[NodeRef] = Field(default_factory=list)
    outputs: list[NodeRef] = Field(default_factory=list)
    job: str = ""
    actor: str = "system"
