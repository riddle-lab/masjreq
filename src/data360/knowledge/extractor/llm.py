"""Pluggable LLM extractor — uses Workstream F private LLM when available.

Default path remains deterministic/heuristic (no external API). When
``data360.ai.ask_private_llm`` is present it can assist discovery notes /
enrichment with purpose ``kp_extract``; structured KP construction still
goes through the heuristic extractor so demos stay repeatable.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from data360.knowledge.documents import StoredDocument, document_full_text
from data360.knowledge.extractor.base import (
    ExtractionManifest,
    ExtractionResult,
    ProposedKpBoundary,
)
from data360.knowledge.extractor.heuristic import HeuristicExtractor


def _default_private_llm(prompt: str, *, purpose: str = "kp_extract") -> str | None:
    """Call WS-F private LLM seam; return None if the package is not wired yet."""
    try:
        from data360.ai import ask_private_llm
    except ImportError:
        return None
    response = ask_private_llm(prompt, purpose=purpose, allow_cloud=False)
    return response.text


class LlmExtractor:
    """Clean seam for local/private LLM assist + heuristic structure."""

    name = "llm"

    def __init__(
        self,
        *,
        provider: Callable[..., dict[str, Any]] | None = None,
        fallback_heuristic: bool = True,
        llm_complete: Callable[..., str | None] | None = None,
    ) -> None:
        self._provider = provider
        self._fallback = fallback_heuristic
        self._heuristic = HeuristicExtractor()
        self._llm_complete = llm_complete or _default_private_llm

    def discover(
        self,
        document: StoredDocument,
        *,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionManifest:
        if self._provider is not None:
            payload = self._provider(
                "discover",
                document=document,
                config_version=config_version,
                domain=domain,
            )
            return ExtractionManifest.model_validate(payload)

        if not self._fallback:
            raise RuntimeError(
                "LLM extractor has no structured provider and heuristic fallback is disabled."
            )

        manifest = self._heuristic.discover(
            document, config_version=config_version, domain=domain
        )
        assist = self._llm_assist(document, stage="discover")
        if assist:
            manifest.notes.append(f"Private LLM assist (simulated/local): {assist}")
        else:
            manifest.notes.append(
                "Private LLM seam unavailable or empty — deterministic heuristic only "
                "(no external API)."
            )
        return manifest

    def extract(
        self,
        document: StoredDocument,
        *,
        approved_boundaries: list[ProposedKpBoundary] | None = None,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionResult:
        if self._provider is not None:
            payload = self._provider(
                "extract",
                document=document,
                approved_boundaries=approved_boundaries,
                config_version=config_version,
                domain=domain,
            )
            return ExtractionResult.model_validate(payload)

        if not self._fallback:
            raise RuntimeError(
                "LLM extractor has no structured provider and heuristic fallback is disabled."
            )

        result = self._heuristic.extract(
            document,
            approved_boundaries=approved_boundaries,
            config_version=config_version,
            domain=domain,
        )
        result.extractor_name = "llm+heuristic"
        assist = self._llm_assist(document, stage="extract")
        if assist:
            result.manifest.notes.append(f"Private LLM assist (simulated/local): {assist}")
            # Attach assist text onto first KP confidence rationale when present
            if result.knowledge_products:
                kp = result.knowledge_products[0]
                kp.confidence.rationale = (
                    f"{kp.confidence.rationale} | LLM assist: {assist[:240]}"
                ).strip(" |")
                kp.confidence.factors = [
                    *kp.confidence.factors,
                    "private_llm_assist=data360.ai.ask_private_llm",
                ]
        else:
            result.manifest.notes.append(
                "Private LLM seam unused — heuristic structured extraction (no external API)."
            )
            result.extractor_name = "llm+heuristic_fallback"
        return result

    def _llm_assist(self, document: StoredDocument, *, stage: str) -> str | None:
        text = document_full_text(document)
        prompt = (
            f"KP {stage} assist for document '{document.name}'.\n"
            f"Domain hint: {document.domain_hint or 'treasury'}.\n"
            f"Excerpt:\n{text[:2500]}\n\n"
            "Return concise business terms, thresholds and decision hints for Knowledge Product "
            "extraction. Do not invent rules absent from the excerpt."
        )
        try:
            return self._llm_complete(prompt, purpose="kp_extract")
        except Exception as exc:
            return f"(private LLM error handled: {exc})"
