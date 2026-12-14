"""Portable agent contracts."""

from pydantic import BaseModel, Field


class ToolAllowList(BaseModel):
    tools: list[str] = Field(default_factory=list)
    read_only: bool = True


class AgentConfig(BaseModel):
    id: str
    name: str
    description: str = ""
    runtime_hints: list[str] = Field(default_factory=list)
    allow_list: ToolAllowList = Field(default_factory=ToolAllowList)
    portable: bool = True
