"""Workstream F — private AI gateway, policy, ML models."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from data360.ai.gateway import complete, predict
from data360.ai.llm_interface import ask_private_llm
from data360.ai.policy import check_residency, detect_pii
from data360.ai.registry import list_models
from data360.api.app import create_app
from data360.domain.ai import LlmRequest, PredictRequest


@pytest.mark.unit
def test_model_registry_has_llm_and_ml() -> None:
    models = list_models()
    kinds = {m.kind for m in models}
    assert "llm" in kinds
    assert "ml" in kinds
    ids = {m.id for m in models}
    assert "ml-mtm-pnl-anomaly" in ids
    assert "ml-funding-liquidity-forecast" in ids
    assert "ml-cpty-rating-drift" in ids


@pytest.mark.unit
def test_residency_blocks_cloud_and_detects_pii() -> None:
    assert "email" in detect_pii("contact risk@mashreq.example")
    blocked = check_residency(provider="grok", prompt="hello", allow_cloud=False)
    assert blocked.allowed is False
    allowed = check_residency(provider="deterministic", prompt="hello", allow_cloud=False)
    assert allowed.allowed is True


@pytest.mark.unit
def test_llm_interface_deterministic() -> None:
    response = ask_private_llm("Is there limit headroom for Bank X USD 10M?")
    assert response.provider == "deterministic"
    assert response.policy.allowed is True
    assert "82%" in response.text or "headroom" in response.text.lower()


@pytest.mark.unit
def test_predict_models() -> None:
    anomaly = predict(
        PredictRequest(
            model_id="ml-mtm-pnl-anomaly",
            features={"daily_pnl_aed": "-1200000", "mtm_change_aed": "-850000"},
        )
    )
    assert anomaly.prediction["anomaly"] is True
    assert anomaly.explanation is not None

    funding = predict(
        PredictRequest(
            model_id="ml-funding-liquidity-forecast",
            features={
                "nostro_aed": "185000000",
                "expected_out_aed": "197000000",
                "hqla_buffer": "0.15",
            },
        )
    )
    assert funding.prediction["recommendation"] == "borrow"

    rating = predict(
        PredictRequest(
            model_id="ml-cpty-rating-drift",
            features={"counterparty_id": "CPTY-BANKX-001", "external_notch_delta": -1},
        )
    )
    assert rating.prediction["warning"] is True


@pytest.mark.unit
def test_ai_api_routes() -> None:
    client = TestClient(create_app())
    assert client.get("/api/v1/ai/status").json()["ready"] is True
    models = client.get("/api/v1/ai/models").json()
    assert len(models) >= 5
    llm = client.post(
        "/api/v1/ai/llm",
        json={"prompt": "Funding placement for AED surplus", "allow_cloud": False},
    ).json()
    assert llm["deterministic"] is True
    assert llm["policy"]["policy"] == "no_data_leaves_the_bank"
    pred = client.post(
        "/api/v1/ai/predict",
        json={"model_id": "ml-cpty-rating-drift", "features": {"external_notch_delta": -2}},
    ).json()
    assert pred["prediction"]["warning"] is True
    # Force a blocked cloud attempt into the policy log
    complete(LlmRequest(prompt="leak attempt", allow_cloud=False, purpose="assistant"))
    # Switch settings path: call check via API by requesting allow_cloud with provider
    # Policy log should be non-empty after predict/llm
    policies = client.get("/api/v1/ai/policy").json()
    assert isinstance(policies, list)
    assert len(policies) >= 1
