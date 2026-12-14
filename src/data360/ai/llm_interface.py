"""LLM interface Workstreams C and D can call."""

from __future__ import annotations

from data360.ai.gateway import complete
from data360.domain.ai import LlmRequest, LlmResponse


def ask_private_llm(
    prompt: str,
    *,
    purpose: str = "assistant",
    context_id: str | None = None,
    allow_cloud: bool = False,
) -> LlmResponse:
    """Shared entry point for knowledge extract assists and context chat fallbacks."""
    return complete(
        LlmRequest(
            prompt=prompt,
            purpose=purpose,
            context_id=context_id,
            allow_cloud=allow_cloud,
        )
    )
