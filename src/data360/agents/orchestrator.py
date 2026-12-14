"""A2A-style orchestrator with visible hand-off trace."""

from __future__ import annotations

import re
from uuid import uuid4

from data360.agents.audit import record_invoke
from data360.agents.loader import get_agent, list_agents
from data360.agents.tools import run_tool
from data360.domain.agents import (
    AgentConfig,
    AgentInvokeRequest,
    AgentInvokeResult,
    TraceStep,
)

# Keyword → preferred primary agent
_ROUTE_HINTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"limit|headroom|csa|exposure|excess", re.I), "agent-limits-control"),
    (
        re.compile(
            r"fund|liquidity|nostro|placement|place it|surplus|maturity|gap|lcr|hqla",
            re.I,
        ),
        "agent-liquidity-funding",
    ),
    (re.compile(r"pnl|mtm|attribution|desk|portfolio", re.I), "agent-portfolio-intelligence"),
    (re.compile(r"trade|duplicate|booking|fmc|mt5|tradenet", re.I), "agent-trade-data"),
    (re.compile(r"rate|bloomberg|ice|market data|stale", re.I), "agent-market-data"),
    (re.compile(r"regulat|report|alm|basel", re.I), "agent-regulatory-reporting"),
    (re.compile(r"dq|quality|quarantine", re.I), "agent-dq"),
    (re.compile(r"lineage|impact", re.I), "agent-lineage"),
    (re.compile(r"mapping|migration|sqoop", re.I), "agent-mapping-migration"),
]


def route_primary(text: str, preferred: AgentConfig | None = None) -> AgentConfig:
    if preferred is not None:
        return preferred
    for pattern, agent_id in _ROUTE_HINTS:
        if pattern.search(text):
            agent = get_agent(agent_id)
            if agent is not None:
                return agent
    # Default treasury entry point
    fallback = get_agent("agent-limits-control") or list_agents()[0]
    return fallback


def _peer_for(primary: AgentConfig, text: str) -> AgentConfig | None:
    """Optional A2A hand-off to a specialist peer."""
    if primary.id == "agent-limits-control" and re.search(r"trade|swap|book", text, re.I):
        return get_agent("agent-trade-data")
    if primary.id == "agent-portfolio-intelligence" and re.search(r"rate|mtm", text, re.I):
        return get_agent("agent-market-data")
    if primary.id == "agent-liquidity-funding" and re.search(r"report|lcr", text, re.I):
        return get_agent("agent-regulatory-reporting")
    if primary.id == "agent-trade-data" and re.search(r"limit|headroom", text, re.I):
        return get_agent("agent-limits-control")
    if primary.category == "data_engineering" and re.search(r"lineage", text, re.I):
        return get_agent("agent-lineage")
    return None


def _select_tools(agent: AgentConfig, text: str) -> list[str]:
    names = [d.name for d in agent.allow_list.descriptors]
    if not names:
        return []
    # Prefer first two read tools; include an approval tool if high-impact language appears
    selected: list[str] = []
    for d in agent.allow_list.descriptors:
        if d.read_only and len(selected) < 2:
            selected.append(d.name)
    if re.search(r"approve|override|amend|publish|place|excess|execute", text, re.I):
        for d in agent.allow_list.descriptors:
            if d.requires_approval and d.name not in selected:
                selected.append(d.name)
                break
    if not selected:
        selected = names[:1]
    return selected[: agent.guardrails.max_tool_calls]


def invoke_agent(
    agent_id: str | None,
    request: AgentInvokeRequest,
) -> AgentInvokeResult:
    preferred = get_agent(agent_id) if agent_id else None
    if agent_id and preferred is None:
        return AgentInvokeResult(
            agent_id=agent_id or "unknown",
            status="failed",
            summary="Unknown agent",
            audit_id=str(uuid4()),
        )

    primary = route_primary(request.input, preferred)
    trace: list[TraceStep] = []
    handoffs: list[str] = []
    pending: list[str] = []
    outputs: dict = {"tool_results": []}
    step = 1

    trace.append(
        TraceStep(
            step=step,
            agent_id="orchestrator",
            action="route",
            detail=f"Routed to {primary.id} ({primary.name})",
            status="ok",
        )
    )
    step += 1

    for tool_name in _select_tools(primary, request.input):
        descriptor = next((d for d in primary.allow_list.descriptors if d.name == tool_name), None)
        needs_approval = bool(descriptor and descriptor.requires_approval)
        if needs_approval and not request.approve_high_impact:
            pending.append(tool_name)
            trace.append(
                TraceStep(
                    step=step,
                    agent_id=primary.id,
                    action="await_approval",
                    tool=tool_name,
                    detail=f"High-impact tool '{tool_name}' blocked pending human approval",
                    status="pending_approval",
                    requires_approval=True,
                    approved=False,
                )
            )
            step += 1
            continue
        if request.dry_run:
            trace.append(
                TraceStep(
                    step=step,
                    agent_id=primary.id,
                    action="dry_run_tool",
                    tool=tool_name,
                    detail="Sandbox dry-run — tool not executed",
                    status="ok",
                    requires_approval=needs_approval,
                    approved=True if needs_approval else None,
                )
            )
            step += 1
            continue
        result = run_tool(tool_name, {})
        outputs["tool_results"].append({"tool": tool_name, "result": result})
        trace.append(
            TraceStep(
                step=step,
                agent_id=primary.id,
                action="tool_call",
                tool=tool_name,
                detail=f"Executed bounded tool '{tool_name}'",
                status="ok",
                requires_approval=needs_approval,
                approved=True if needs_approval else None,
            )
        )
        step += 1

    peer = _peer_for(primary, request.input)
    if peer is not None:
        handoffs.append(peer.id)
        trace.append(
            TraceStep(
                step=step,
                agent_id=primary.id,
                action="a2a_handoff",
                detail=f"A2A hand-off → {peer.id} ({peer.name})",
                status="ok",
            )
        )
        step += 1
        peer_tools = _select_tools(peer, request.input)[:1]
        for tool_name in peer_tools:
            if request.dry_run:
                trace.append(
                    TraceStep(
                        step=step,
                        agent_id=peer.id,
                        action="dry_run_tool",
                        tool=tool_name,
                        detail="Peer sandbox dry-run",
                        status="ok",
                    )
                )
            else:
                result = run_tool(tool_name, {})
                outputs["tool_results"].append(
                    {"tool": tool_name, "agent": peer.id, "result": result}
                )
                trace.append(
                    TraceStep(
                        step=step,
                        agent_id=peer.id,
                        action="tool_call",
                        tool=tool_name,
                        detail=f"Peer executed '{tool_name}'",
                        status="ok",
                    )
                )
            step += 1

    status = "pending_approval" if pending else "succeeded"
    summary = _summarize(primary, request.input, outputs, pending, handoffs)
    result = AgentInvokeResult(
        agent_id=primary.id,
        status=status,
        summary=summary,
        output=outputs,
        trace=trace,
        handoffs=handoffs,
        audit_id=str(uuid4()),
        pending_approvals=pending,
    )
    result.audit_id = record_invoke(result, request.input)
    return result


def _summarize(
    primary: AgentConfig,
    text: str,
    outputs: dict,
    pending: list[str],
    handoffs: list[str],
) -> str:
    bits = [f"{primary.name} handled the request."]
    if outputs.get("tool_results"):
        bits.append(f"Ran {len(outputs['tool_results'])} bounded tool(s).")
    if handoffs:
        bits.append(f"A2A hand-offs: {', '.join(handoffs)}.")
    if pending:
        bits.append(f"Awaiting human approval for: {', '.join(pending)}.")
    if re.search(r"headroom|limit", text, re.I):
        bits.append("Bank X utilization ~82% — refer before booking USD 10M.")
    if re.search(r"fund|liquidity|placement", text, re.I):
        bits.append("AED ON gap vs 1W surplus — place surplus / cover overnight.")
    if re.search(r"pnl", text, re.I):
        bits.append("USD/AED desk daily PnL -1.2M AED with attribution available.")
    return " ".join(bits)
