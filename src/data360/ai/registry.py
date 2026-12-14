"""Model registry — LLMs + private ML models."""

from __future__ import annotations

from functools import lru_cache

from data360.ai.models import anomaly, funding, rating_drift
from data360.domain.ai import (
    DriftView,
    ExplainabilityBundle,
    ModelCard,
    ModelRegistryEntry,
)
from data360.domain.ids import DEMO_AS_OF


def _llm_entries() -> list[ModelRegistryEntry]:
    return [
        ModelRegistryEntry(
            id="llm-deterministic-local",
            name="Deterministic local assistant",
            kind="llm",
            status="ready",
            provider="deterministic",
            simulated_training=False,
            description="Default demo LLM — rule/SQL grounded answers, never leaves the laptop.",
            metrics={"latency_ms_p50": "5", "groundedness": "high"},
            card=ModelCard(
                model_id="llm-deterministic-local",
                name="Deterministic local assistant",
                kind="llm",
                purpose="Context chat and KP assist without cloud keys",
                training_data_summary="N/A — deterministic templates over Data360 contracts",
                metrics={"latency_ms_p50": "5"},
                limitations=["Not generative; covers seeded Mashreq treasury scenarios"],
                as_of=DEMO_AS_OF,
            ),
            drift=DriftView(
                model_id="llm-deterministic-local",
                status="stable",
                psi="0.00",
                notes="Template provider — no statistical drift",
                features_watched=[],
            ),
            explainability=ExplainabilityBundle(
                model_id="llm-deterministic-local",
                method="template_match",
                top_features=[{"feature": "keyword_route", "weight": "1.0"}],
                narrative="Routes by treasury keywords to fixed grounded answers.",
            ),
        ),
        ModelRegistryEntry(
            id="llm-ollama-local",
            name="Ollama local model (optional)",
            kind="llm",
            status="optional",
            provider="ollama",
            simulated_training=False,
            description="Optional on-prem Ollama plug-in; falls back to deterministic if down.",
            metrics={"requires": "OLLAMA_BASE_URL"},
            card=ModelCard(
                model_id="llm-ollama-local",
                name="Ollama local model",
                kind="llm",
                purpose="Local generative assist when Ollama is running",
                training_data_summary="External open weights pulled by Ollama — stays on host",
                metrics={},
                limitations=["Unavailable unless Ollama daemon is running"],
                as_of=DEMO_AS_OF,
            ),
            drift=None,
            explainability=None,
        ),
    ]


@lru_cache
def list_models() -> list[ModelRegistryEntry]:
    return [
        *_llm_entries(),
        anomaly.registry_entry(),
        funding.registry_entry(),
        rating_drift.registry_entry(),
    ]


def get_model(model_id: str) -> ModelRegistryEntry | None:
    for m in list_models():
        if m.id == model_id:
            return m
    return None
