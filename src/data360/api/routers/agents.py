"""Portable agents API — configs, invoke, export, audit."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from data360.agents.audit import list_audit
from data360.agents.loader import get_agent, list_agents
from data360.agents.orchestrator import invoke_agent
from data360.agents.portability import export_agent
from data360.domain.agents import (
    AgentConfig,
    AgentExportBundle,
    AgentInvokeRequest,
    AgentInvokeResult,
)

router = APIRouter()


@router.get("/status")
def status() -> dict:
    agents = list_agents()
    return {
        "status": "ok",
        "workstream": "agents",
        "ready": True,
        "agent_count": len(agents),
        "categories": sorted({a.category for a in agents}),
    }


@router.get("/", response_model=list[AgentConfig])
def get_agents() -> list[AgentConfig]:
    return list_agents()


@router.get("/audit")
def get_audit(limit: int = 50) -> dict:
    return {"entries": list_audit(limit=limit)}


@router.get("/{agent_id}", response_model=AgentConfig)
def get_one(agent_id: str) -> AgentConfig:
    agent = get_agent(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Unknown agent")
    return agent


@router.post("/{agent_id}/invoke", response_model=AgentInvokeResult)
def post_invoke(agent_id: str, body: AgentInvokeRequest) -> AgentInvokeResult:
    if get_agent(agent_id) is None:
        raise HTTPException(status_code=404, detail="Unknown agent")
    return invoke_agent(agent_id, body)


@router.post("/orchestrate", response_model=AgentInvokeResult)
def post_orchestrate(body: AgentInvokeRequest) -> AgentInvokeResult:
    """Router picks the primary agent from the prompt (A2A orchestrator entry)."""
    return invoke_agent(None, body)


@router.get("/{agent_id}/export", response_model=AgentExportBundle)
def get_export(agent_id: str) -> AgentExportBundle:
    agent = get_agent(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Unknown agent")
    return export_agent(agent)
