"""Context chat orchestration API and authz checks."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.contexts.authz import is_authorized
from data360.contexts.runtime.orchestrator import ask
from data360.contexts.store import ContextStore, reset_context_store_for_tests
from data360.domain.chat import ChatRequest


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DATA360_DATA_ROOT", str(tmp_path))
    from data360.config.settings import get_settings

    get_settings.cache_clear()
    reset_context_store_for_tests(tmp_path / "contexts")
    return TestClient(create_app())


@pytest.mark.unit
def test_chat_hero_bank_x(client: TestClient) -> None:
    res = client.post(
        "/api/v1/chat/ask",
        json={
            "question": "New USD 10M FX swap with Bank X: is there limit headroom?",
            "use_case_id": "UC-CPTY-LIMIT",
            "persona": "treasury_manager",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["decision"] == "refer"
    assert body["context_id"] == "CTX-CPTY-LIMIT-001"
    assert body["show_your_work"]["approval_required"] is True
    util = next(m for m in body["metrics"] if m["id"] == "limit_utilization")
    assert util["value"] == "0.8234"
    assert body["audit_id"]


@pytest.mark.unit
def test_chat_all_heroes(client: TestClient) -> None:
    cases = [
        (
            "Is CUST-RET-5501 eligible for an AED 250k personal loan?",
            "UC-CREDIT-DECISION",
            "refer",
        ),
        (
            "AED surplus at maturity — place it, hold it, or fund a gap?",
            "UC-FUNDING-LIQUIDITY",
            "place_overnight",
        ),
        (
            "Why did USD/AED desk PnL move -1.2M AED today?",
            "UC-FX-DAILY-PNL",
            "escalate",
        ),
    ]
    for question, uc, decision in cases:
        res = client.post(
            "/api/v1/chat/ask",
            json={"question": question, "use_case_id": uc, "persona": "treasury_manager"},
        )
        assert res.status_code == 200, question
        assert res.json()["decision"] == decision, question


@pytest.mark.unit
def test_contexts_list_and_graph(client: TestClient) -> None:
    res = client.get("/api/v1/contexts/")
    assert res.status_code == 200
    assert len(res.json()["contexts"]) >= 4
    res = client.get("/api/v1/contexts/CTX-CPTY-LIMIT-001/graph")
    assert res.status_code == 200
    assert res.json()["context_id"] == "CTX-CPTY-LIMIT-001"
    assert res.json()["nodes"]


@pytest.mark.unit
def test_membership_not_authorization(tmp_path: Path) -> None:
    store = ContextStore(tmp_path / "contexts")
    ctx = store.get("CTX-CPTY-LIMIT-001")
    assert ctx is not None
    # data_engineer is not in authorized_groups for cpty context
    ok, reason = is_authorized(ctx, "data_engineer", enforce=True, action="consume")
    assert ok is False
    assert "membership is not authorization" in reason or "authorized_groups" in reason


@pytest.mark.unit
def test_chat_policy_band_question(client: TestClient) -> None:
    res = client.post(
        "/api/v1/chat/ask",
        json={
            "question": (
                "What utilization band requires a Refer decision "
                "under counterparty limit policy?"
            ),
            "persona": "treasury_manager",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "80" in body["summary"]
    assert "Refer" in body["summary"] or "refer" in body["summary"].lower()
    assert body["evidence"]
    assert body["audit_id"]
    assert body["lineage_run_id"]
    assert any(e["kind"] == "rule" for e in body["evidence"])


@pytest.mark.unit
def test_chat_ops_quarantine_question(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from data360.lakehouse import runner as runner_mod
    from data360.lakehouse.models import LayerStats, PipelineRun

    monkeypatch.setattr(
        runner_mod,
        "last_run",
        lambda: PipelineRun(
            run_id="audit-run",
            target="all",
            status="succeeded",
            started_at="2026-12-14T00:00:00Z",
            finished_at="2026-12-14T00:00:01Z",
            layers={
                "silver": LayerStats(
                    status="succeeded",
                    quarantined=215,
                    dq_score=0.9156,
                    message="audit stub",
                )
            },
        ),
    )
    res = client.post(
        "/api/v1/chat/ask",
        json={
            "question": "How many rows were quarantined in the last silver DQ run?",
            "persona": "data_engineer",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "215" in body["summary"]
    assert body["evidence"]
    assert body["audit_id"]
    assert body["bi"]
    quarantine_metric = next(m for m in body["metrics"] if m["id"] == "quarantine_rows")
    assert quarantine_metric["value"] == "215"


@pytest.mark.unit
def test_orchestrator_followup_template(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA360_DATA_ROOT", str(tmp_path))
    from data360.config.settings import get_settings

    get_settings.cache_clear()
    reset_context_store_for_tests(tmp_path / "contexts")
    answer = ask(
        ChatRequest(
            question="tell me a joke about databases",
            persona="treasury_manager",
        )
    )
    # Low-confidence free-form may still classify weakly; summary must be non-empty
    assert answer.summary
    assert answer.status in {"ok", "error", "forbidden"}


@pytest.mark.unit
def test_followup_prefers_ws_f_llm_seam(monkeypatch: pytest.MonkeyPatch) -> None:
    from data360.contexts.runtime import llm as llm_mod

    class _Resp:
        text = "Private AI follow-up (simulated)."
        provider = "deterministic"
        model_id = "llm-deterministic-local"
        deterministic = True

    def _fake_ask(prompt: str, **kwargs: object) -> _Resp:
        assert kwargs.get("purpose") == "context_chat"
        assert "Mashreq" in prompt or "Question" in prompt
        return _Resp()

    import sys
    import types

    fake_ai = types.ModuleType("data360.ai")
    fake_ai.ask_private_llm = _fake_ask  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "data360.ai", fake_ai)

    text, meta = llm_mod.complete_followup(
        "what else should I check?",
        "Using Counterparty Limit Context",
        context_id="CTX-CPTY-LIMIT-001",
    )
    assert text == "Private AI follow-up (simulated)."
    assert meta["via"] == "data360.ai.ask_private_llm"
