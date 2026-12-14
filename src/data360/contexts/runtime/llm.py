"""Pluggable assistant for free-form follow-ups.

Primary path for hero questions remains the governed deterministic evaluators.
For free-form follow-ups we prefer Workstream F's `data360.ai.ask_private_llm`
(POST /api/v1/ai/llm under the hood) when that package is present, and always
fall back to an in-process deterministic template (no external API required).
"""

from __future__ import annotations

from typing import Any, Protocol

from data360.config.settings import get_settings


class AssistantProvider(Protocol):
    def complete(
        self,
        question: str,
        context_summary: str,
        *,
        context_id: str | None = None,
    ) -> str: ...


class DeterministicAssistant:
    """Always-available path — no external API."""

    def complete(
        self,
        question: str,
        context_summary: str,
        *,
        context_id: str | None = None,
    ) -> str:
        _ = context_id
        return (
            "I can answer the governed demo questions for counterparty limits, credit, "
            "funding/liquidity, and FX daily PnL. "
            f"You asked: “{question.strip()[:180]}”. "
            f"{context_summary} "
            "Try a hero question (for example Bank X USD 10M headroom, CUST-RET-5501 loan, "
            "AED surplus placement, or USD/AED desk PnL)."
        )


def _via_private_llm(
    question: str,
    context_summary: str,
    *,
    context_id: str | None,
) -> tuple[str, dict[str, Any]] | None:
    """Call WS-F seam when available. Returns None if the package is absent."""
    try:
        from data360.ai import ask_private_llm
    except ImportError:
        return None

    prompt = (
        "You are Data360 context chat for a Mashreq treasury demo. "
        "Prefer published context evidence; do not invent limits or exposures.\n"
        f"Context: {context_summary}\n"
        f"Question: {question}\n"
        "Answer briefly in plain English:"
    )
    try:
        response = ask_private_llm(
            prompt,
            purpose="context_chat",
            context_id=context_id,
            allow_cloud=False,
        )
    except Exception:
        return None

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        return None
    meta = {
        "via": "data360.ai.ask_private_llm",
        "provider": getattr(response, "provider", "private_llm"),
        "model_id": getattr(response, "model_id", None),
        "deterministic": getattr(response, "deterministic", True),
        "simulated": True,
    }
    return text, meta


def complete_followup(
    question: str,
    context_summary: str,
    *,
    context_id: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Free-form follow-up: WS-F private LLM if present, else local deterministic template."""
    settings = get_settings()
    # Optional: try Ollama only when explicitly configured AND F seam is missing —
    # F's gateway already covers ollama when integrated.
    hit = _via_private_llm(question, context_summary, context_id=context_id)
    if hit is not None:
        return hit

    text = DeterministicAssistant().complete(
        question, context_summary, context_id=context_id
    )
    return text, {
        "via": "contexts.runtime.llm.DeterministicAssistant",
        "provider": settings.assistant_provider or "deterministic",
        "simulated": True,
        "note": "WS-F data360.ai not importable yet; local deterministic fallback",
    }


def get_assistant() -> AssistantProvider:
    """Backward-compatible helper — wraps complete_followup."""

    class _Adapter:
        def complete(
            self,
            question: str,
            context_summary: str,
            *,
            context_id: str | None = None,
        ) -> str:
            text, _meta = complete_followup(
                question, context_summary, context_id=context_id
            )
            return text

    return _Adapter()
