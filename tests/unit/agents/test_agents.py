"""Workstream F — portable agents, orchestrator, export."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from data360.agents.loader import list_agents
from data360.agents.orchestrator import invoke_agent
from data360.agents.portability import export_agent
from data360.agents.tools import ToolDeniedError, run_tool
from data360.api.app import create_app
from data360.domain.agents import AgentInvokeRequest


@pytest.mark.unit
def test_builtin_agents_loaded_from_yaml() -> None:
    agents = list_agents()
    ids = {a.id for a in agents}
    assert "agent-trade-data" in ids
    assert "agent-limits-control" in ids
    assert "agent-liquidity-funding" in ids
    assert "agent-dq" in ids
    assert "agent-lineage" in ids
    assert "agent-mapping-migration" in ids
    assert all(a.allow_list.tools for a in agents)
    assert all(a.guardrails.no_sql_writes and a.guardrails.no_shell for a in agents)


@pytest.mark.unit
def test_bounded_tools_deny_unknown() -> None:
    with pytest.raises(ToolDeniedError):
        run_tool("shell_exec", {"cmd": "rm -rf /"})
    result = run_tool("get_limit_headroom", {"counterparty_id": "CPTY-BANKX-001"})
    assert result["utilization"] == "0.82"


@pytest.mark.unit
def test_orchestrator_trace_and_approval_gate() -> None:
    blocked = invoke_agent(
        "agent-limits-control",
        AgentInvokeRequest(
            input="Request temporary excess for Bank X and check headroom",
            approve_high_impact=False,
        ),
    )
    assert blocked.status == "pending_approval"
    assert blocked.pending_approvals
    assert blocked.trace
    assert blocked.audit_id

    approved = invoke_agent(
        "agent-limits-control",
        AgentInvokeRequest(
            input="Request temporary excess for Bank X swap booking",
            approve_high_impact=True,
        ),
    )
    assert approved.status == "succeeded"
    assert not approved.pending_approvals


@pytest.mark.unit
def test_portability_export_formats() -> None:
    agent = next(a for a in list_agents() if a.id == "agent-trade-data")
    bundle = export_agent(agent)
    assert "mcp_server_manifest" in bundle.formats
    assert "openai_compatible_tools" in bundle.formats
    assert "google_adk_agentspace" in bundle.formats
    assert "databricks_genie_agent" in bundle.formats
    assert "langgraph_graph" in bundle.formats


@pytest.mark.unit
def test_agents_api() -> None:
    client = TestClient(create_app())
    assert client.get("/api/v1/agents/status").json()["ready"] is True
    listed = client.get("/api/v1/agents/").json()
    assert len(listed) >= 9
    invoke = client.post(
        "/api/v1/agents/agent-portfolio-intelligence/invoke",
        json={"input": "Explain USD/AED PnL move", "dry_run": True},
    ).json()
    assert invoke["trace"]
    orch = client.post(
        "/api/v1/agents/orchestrate",
        json={"input": "AED surplus at maturity — place it?"},
    ).json()
    assert orch["agent_id"] == "agent-liquidity-funding"
    exported = client.get("/api/v1/agents/agent-trade-data/export").json()
    assert "formats" in exported
