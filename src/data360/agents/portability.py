"""Export the same agent definition to multiple runtimes."""

from __future__ import annotations

from data360.domain.agents import AgentConfig, AgentExportBundle


def export_agent(agent: AgentConfig) -> AgentExportBundle:
    tools = [
        {
            "name": d.name,
            "description": d.description,
            "inputSchema": d.input_schema or {"type": "object", "properties": {}},
        }
        for d in agent.allow_list.descriptors
    ]
    openai_tools = [
        {
            "type": "function",
            "function": {
                "name": d.name,
                "description": d.description,
                "parameters": d.input_schema or {"type": "object", "properties": {}},
            },
        }
        for d in agent.allow_list.descriptors
    ]
    mcp_manifest = {
        "name": f"data360-{agent.id}",
        "version": "1.0.0",
        "description": agent.description,
        "tools": tools,
        "resources": [{"uri": f"context://{c}", "name": c} for c in agent.context_bindings],
    }
    google_adk = {
        "agent_id": agent.id,
        "display_name": agent.name,
        "instruction": agent.role,
        "model": agent.model,
        "tools": [{"mcp_server": "data360-mcp", "tool": t["name"]} for t in tools],
        "a2a": {"enabled": True, "peers": []},
        "runtime": "agentspace",
    }
    databricks_genie = {
        "genie_space": "treasury",
        "agent_name": agent.name,
        "system_prompt": agent.role,
        "warehouse_tools": [d.name for d in agent.allow_list.descriptors if d.read_only],
        "unity_catalog": "main.treasury",
        "ai_gateway": True,
    }
    langgraph = {
        "graph_id": agent.id,
        "nodes": [
            {"id": "start", "type": "router"},
            {"id": "tools", "type": "tool_node",
             "tools": [d.name for d in agent.allow_list.descriptors]},
            {"id": "approval", "type": "human_in_the_loop"},
            {"id": "end", "type": "end"},
        ],
        "edges": [
            ["start", "tools"],
            ["tools", "approval"],
            ["approval", "end"],
        ],
        "state_schema": {"messages": "list", "pending_approvals": "list"},
    }
    return AgentExportBundle(
        agent_id=agent.id,
        formats={
            "mcp_server_manifest": mcp_manifest,
            "openai_compatible_tools": {"tools": openai_tools},
            "google_adk_agentspace": google_adk,
            "databricks_genie_agent": databricks_genie,
            "langgraph_graph": langgraph,
            "canonical_yaml_fields": agent.model_dump(),
        },
    )
