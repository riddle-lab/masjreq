"""Private AI API — model registry, predict, LLM, policy log."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from data360.ai.gateway import complete, predict
from data360.ai.policy import list_policy_decisions
from data360.ai.registry import get_model, list_models
from data360.config.settings import get_settings
from data360.domain.ai import (
    LlmRequest,
    LlmResponse,
    ModelRegistryEntry,
    PolicyDecision,
    PredictRequest,
    PredictResult,
)

router = APIRouter()


@router.get("/status")
def status() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "workstream": "ai",
        "ready": True,
        "provider": settings.assistant_provider,
        "policy": "no_data_leaves_the_bank",
        "model_count": len(list_models()),
    }


@router.get("/models", response_model=list[ModelRegistryEntry])
def get_models() -> list[ModelRegistryEntry]:
    return list_models()


@router.get("/models/{model_id}", response_model=ModelRegistryEntry)
def get_one_model(model_id: str) -> ModelRegistryEntry:
    model = get_model(model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Unknown model")
    return model


@router.post("/predict", response_model=PredictResult)
def post_predict(body: PredictRequest) -> PredictResult:
    try:
        return predict(body)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown model") from exc


@router.post("/llm", response_model=LlmResponse)
def post_llm(body: LlmRequest) -> LlmResponse:
    """LLM interface for Workstreams C/D (and UI sandbox)."""
    return complete(body)


@router.get("/policy", response_model=list[PolicyDecision])
def get_policy_log(limit: int = 50) -> list[PolicyDecision]:
    return list_policy_decisions(limit=limit)


@router.get("/policy/summary")
def policy_summary() -> dict:
    decisions = list_policy_decisions(limit=100)
    blocked = sum(1 for d in decisions if not d.allowed)
    return {
        "policy": "no_data_leaves_the_bank",
        "decisions": len(decisions),
        "blocked": blocked,
        "message": "Private AI keeps prompts and features inside the bank perimeter.",
    }
