"""In-memory agent invoke audit log (demo)."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from data360.domain.agents import AgentInvokeResult

_LOCK = Lock()
_LOG: list[dict] = []


def record_invoke(result: AgentInvokeResult, input_text: str) -> str:
    audit_id = result.audit_id or str(uuid4())
    entry = {
        "audit_id": audit_id,
        "ts": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "agent_id": result.agent_id,
        "status": result.status,
        "input": input_text[:500],
        "summary": result.summary,
        "handoffs": list(result.handoffs),
        "pending_approvals": list(result.pending_approvals),
        "trace_steps": len(result.trace),
    }
    with _LOCK:
        _LOG.append(entry)
        if len(_LOG) > 200:
            del _LOG[:-200]
    return audit_id


def list_audit(limit: int = 50) -> list[dict]:
    with _LOCK:
        return list(reversed(_LOG[-limit:]))
