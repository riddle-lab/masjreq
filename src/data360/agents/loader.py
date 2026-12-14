"""Load declarative agent YAML definitions into AgentConfig models."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from data360.domain.agents import (
    AgentConfig,
    AgentGuardrails,
    HumanApprovalPolicy,
    ToolAllowList,
    ToolDescriptor,
)

DEFINITIONS_DIR = Path(__file__).resolve().parent / "definitions"


def _tool_from_yaml(raw: dict[str, Any]) -> ToolDescriptor:
    return ToolDescriptor(
        name=raw["name"],
        description=raw.get("description", ""),
        input_schema=raw.get("input_schema") or {},
        read_only=bool(raw.get("read_only", True)),
        requires_approval=bool(raw.get("requires_approval", False)),
        impact=str(raw.get("impact", "low")),
    )


def load_agent_file(path: Path) -> AgentConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid agent YAML: {path}")
    tools_raw = data.get("tools") or []
    descriptors = [_tool_from_yaml(t) for t in tools_raw]
    guard = data.get("guardrails") or {}
    approval = data.get("human_approval") or {}
    return AgentConfig(
        id=data["id"],
        name=data["name"],
        description=data.get("description", ""),
        role=(data.get("role") or "").strip(),
        model=data.get("model", "deterministic-local"),
        autonomy_level=data.get("autonomy_level", "assisted"),
        runtime_hints=list(data.get("runtime_hints") or []),
        allow_list=ToolAllowList(
            tools=[d.name for d in descriptors],
            read_only=all(d.read_only for d in descriptors) if descriptors else True,
            descriptors=descriptors,
        ),
        context_bindings=list(data.get("context_bindings") or []),
        guardrails=AgentGuardrails(
            no_sql_writes=bool(guard.get("no_sql_writes", True)),
            no_shell=bool(guard.get("no_shell", True)),
            pii_redaction=bool(guard.get("pii_redaction", True)),
            data_residency=str(guard.get("data_residency", "in_bank_only")),
            max_tool_calls=int(guard.get("max_tool_calls", 12)),
        ),
        human_approval=HumanApprovalPolicy(
            required_for=list(approval.get("required_for") or []),
            approver_roles=list(
                approval.get("approver_roles") or ["governance_lead", "risk_manager"]
            ),
        ),
        portable=True,
        category=data.get("category", "treasury"),
        simulated=False,
    )


@lru_cache
def load_all_agents() -> dict[str, AgentConfig]:
    agents: dict[str, AgentConfig] = {}
    for path in sorted(DEFINITIONS_DIR.glob("*.yaml")):
        cfg = load_agent_file(path)
        agents[cfg.id] = cfg
    return agents


def get_agent(agent_id: str) -> AgentConfig | None:
    return load_all_agents().get(agent_id)


def list_agents() -> list[AgentConfig]:
    return list(load_all_agents().values())
