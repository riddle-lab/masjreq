"""Audit trail for context chat answers."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from data360.config.settings import get_settings


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_audit_id() -> str:
    return f"AUD-{uuid.uuid4().hex[:12].upper()}"


def write_audit(event: dict[str, Any]) -> str:
    audit_id = event.get("audit_id") or new_audit_id()
    event = {**event, "audit_id": audit_id, "ts": event.get("ts") or _utc_now()}
    root = Path(get_settings().data_root) / "contexts" / "audit"
    root.mkdir(parents=True, exist_ok=True)
    path = root / "chat_audit.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, default=str) + "\n")
    return audit_id
