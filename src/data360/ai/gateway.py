"""Model gateway abstraction — deterministic by default, optional Ollama."""

from __future__ import annotations

from data360.ai.models import anomaly, funding, rating_drift
from data360.ai.policy import check_residency
from data360.ai.providers import deterministic as det_provider
from data360.ai.providers import ollama as ollama_provider
from data360.ai.registry import get_model
from data360.config.settings import get_settings
from data360.domain.ai import LlmRequest, LlmResponse, PredictRequest, PredictResult
from data360.domain.ids import DEMO_AS_OF

_ML_PREDICTORS = {
    "ml-mtm-pnl-anomaly": anomaly.predict,
    "ml-funding-liquidity-forecast": funding.predict,
    "ml-cpty-rating-drift": rating_drift.predict,
}


def complete(request: LlmRequest) -> LlmResponse:
    settings = get_settings()
    preferred = settings.assistant_provider.lower()
    if request.allow_cloud and settings.assistant_require_cloud:
        preferred = preferred if preferred in {"grok", "gemini"} else "grok"

    # Policy check against the provider we *intend* to use
    provider = preferred
    if provider in {"grok", "gemini", "openai", "cloud"} and not request.allow_cloud:
        provider = "deterministic"

    policy = check_residency(
        provider=provider,
        prompt=request.prompt,
        allow_cloud=request.allow_cloud,
        purpose=request.purpose,
    )
    if not policy.allowed:
        # Force local deterministic with an explicit refusal narrative
        text = (
            "Blocked by private AI policy (no data leaves the bank). "
            + policy.reason
            + " Falling back to in-bank deterministic assistant."
        )
        fallback_policy = check_residency(
            provider="deterministic",
            prompt=request.prompt,
            allow_cloud=False,
            purpose=request.purpose,
        )
        return LlmResponse(
            text=text + " " + det_provider.complete(request.prompt, request.purpose),
            provider="deterministic",
            policy=fallback_policy,
            deterministic=True,
            model_id="llm-deterministic-local",
        )

    if provider == "ollama":
        ollama_text = ollama_provider.complete(request.prompt, request.purpose)
        if ollama_text:
            return LlmResponse(
                text=ollama_text,
                provider="ollama",
                policy=policy,
                deterministic=False,
                model_id="llm-ollama-local",
            )
        # Fall through to deterministic
        provider = "deterministic"
        policy = check_residency(
            provider="deterministic",
            prompt=request.prompt,
            allow_cloud=False,
            purpose=request.purpose,
        )

    text = det_provider.complete(request.prompt, request.purpose)
    return LlmResponse(
        text=text,
        provider="deterministic",
        policy=policy,
        deterministic=True,
        model_id="llm-deterministic-local",
    )


def predict(request: PredictRequest) -> PredictResult:
    model = get_model(request.model_id)
    if model is None or request.model_id not in _ML_PREDICTORS:
        raise KeyError(request.model_id)
    # Features stay local — residency check on serialized features
    blob = str(request.features)
    policy = check_residency(
        provider="local-ml", prompt=blob, allow_cloud=False, purpose="ml_predict"
    )
    prediction, explanation = _ML_PREDICTORS[request.model_id](request.features)
    return PredictResult(
        model_id=request.model_id,
        prediction=prediction,
        explanation=explanation,
        policy=policy,
        as_of=DEMO_AS_OF,
    )
