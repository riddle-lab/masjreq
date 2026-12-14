"""MCP-resource style endpoint/tool descriptor so agents can retrieve KPs (KP-09)."""

from __future__ import annotations

from typing import Any

from data360.knowledge import store
from data360.knowledge.catalog import rag_payload, search_catalog


def mcp_tool_descriptor() -> dict[str, Any]:
    """Framework-independent tool/resource descriptor for portable agents."""
    return {
        "name": "data360_knowledge_products",
        "kind": "mcp_resource",
        "version": "1.0.0",
        "description": (
            "Retrieve governed Knowledge Products (approved/effective by default) "
            "for treasury, credit, funding/liquidity and FX PnL decisioning."
        ),
        "mime_type": "application/json",
        "uri_template": "data360://knowledge/kps/{kp_id}",
        "list_uri": "data360://knowledge/kps",
        "actions": [
            {
                "name": "list_kps",
                "method": "GET",
                "path": "/api/v1/knowledge/mcp/resources",
                "description": "List approved effective KP resources",
            },
            {
                "name": "get_kp",
                "method": "GET",
                "path": "/api/v1/knowledge/mcp/resources/{kp_id}",
                "description": "Fetch one KP as RAG-ready JSON",
            },
            {
                "name": "search_kps",
                "method": "GET",
                "path": "/api/v1/knowledge/catalog/search",
                "description": "Search KPs by keyword/entity/domain with combined filters",
            },
        ],
        "input_schema": {
            "type": "object",
            "properties": {
                "kp_id": {"type": "string"},
                "q": {"type": "string"},
                "domain": {"type": "string"},
                "keyword": {"type": "string"},
                "entity": {"type": "string"},
            },
        },
        "security": {
            "auth": "demo_persona_token",
            "default_filter": "approved_effective_only",
            "bu_scoped": True,
        },
        "simulated": True,
        "notes": (
            "This is an MCP-resource style descriptor for the demo. "
            "Workstream F wires portable agents to these endpoints."
        ),
    }


def list_mcp_resources(*, q: str = "", domain: str | None = None) -> list[dict[str, Any]]:
    kps = search_catalog(q=q, domain=domain, approved_effective_only=True)
    return [
        {
            "uri": f"data360://knowledge/kps/{kp.id}",
            "name": kp.name,
            "description": kp.business_summary,
            "mimeType": "application/json",
            "annotations": {
                "domain": kp.domain,
                "version": kp.version,
                "status": kp.status,
                "owner": kp.owner,
            },
        }
        for kp in kps
    ]


def read_mcp_resource(kp_id: str) -> dict[str, Any]:
    kp = store.get_kp(kp_id)
    if kp is None:
        raise KeyError(f"Unknown KP: {kp_id}")
    if kp.status not in {"approved", "published"}:
        raise PermissionError(
            f"KP {kp_id} is not approved/effective (status={kp.status}). "
            "MCP default returns only approved currently-effective KPs."
        )
    return {
        "uri": f"data360://knowledge/kps/{kp.id}",
        "mimeType": "application/json",
        "text": rag_payload(kp),
    }
