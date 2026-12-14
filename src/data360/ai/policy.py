"""PII / data-residency guard — no data leaves the bank."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from data360.domain.ai import PolicyDecision

_LOCK = Lock()
_DECISIONS: list[PolicyDecision] = []

_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("emirates_id", re.compile(r"\b784-\d{4}-\d{7}-\d\b")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone_ae", re.compile(r"\b(?:\+971|00971|0)?5\d{8}\b")),
    ("iban", re.compile(r"\bAE\d{21}\b", re.I)),
    ("card_pan", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
]


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def detect_pii(text: str) -> list[str]:
    found: list[str] = []
    for label, pattern in _PII_PATTERNS:
        if pattern.search(text):
            found.append(label)
    return found


def check_residency(
    *,
    provider: str,
    prompt: str,
    allow_cloud: bool = False,
    purpose: str = "assistant",
) -> PolicyDecision:
    """Enforce in-bank residency. Cloud providers blocked unless explicitly allowed."""
    pii = detect_pii(prompt)
    cloud_providers = {"grok", "gemini", "openai", "cloud"}
    is_cloud = provider.lower() in cloud_providers
    allowed = True
    reasons: list[str] = []

    if is_cloud and not allow_cloud:
        allowed = False
        reasons.append(
            f"Provider '{provider}' would send data outside the bank; blocked by residency policy."
        )
    if is_cloud and allow_cloud and pii:
        allowed = False
        reasons.append(
            f"Cloud provider requested but PII detected ({', '.join(pii)}); blocked."
        )
    if not reasons:
        if pii:
            reasons.append(
                f"PII tags noted ({', '.join(pii)}) — kept in-bank with local provider."
            )
        else:
            reasons.append("Residency OK — processing stays inside the bank perimeter.")

    decision = PolicyDecision(
        decision_id=str(uuid4()),
        policy="no_data_leaves_the_bank",
        allowed=allowed,
        reason=" ".join(reasons),
        checked_at=_now(),
        provider=provider,
        pii_detected=pii,
        residency="in_bank_only",
    )
    with _LOCK:
        _DECISIONS.append(decision)
        if len(_DECISIONS) > 200:
            del _DECISIONS[:-200]
    _ = purpose
    return decision


def list_policy_decisions(limit: int = 50) -> list[PolicyDecision]:
    with _LOCK:
        return list(reversed(_DECISIONS[-limit:]))
