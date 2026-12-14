import pytest
from fastapi.testclient import TestClient

import data360
from data360.api.app import create_app
from data360.config.settings import Settings
from data360.domain.ids import UseCaseId
from data360.identity.personas import DEMO_PERSONAS


@pytest.mark.unit
def test_package_version_exists() -> None:
    assert data360.__version__


@pytest.mark.unit
def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER"):
        monkeypatch.delenv(var, raising=False)
    settings = Settings(_env_file=None)
    assert settings.postgres_db == "data360"
    assert settings.storage_backend == "local"
    assert "dbname=data360" in settings.database_dsn


@pytest.mark.unit
def test_use_case_ids() -> None:
    assert UseCaseId.CPTY_LIMIT.value == "UC-CPTY-LIMIT"
    assert len(UseCaseId) == 4


@pytest.mark.unit
def test_demo_personas_cover_both_sides() -> None:
    sides = {p.side for p in DEMO_PERSONAS}
    assert sides == {"business", "engineering"}


@pytest.mark.unit
def test_health_and_stub_routers() -> None:
    client = TestClient(create_app())
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/auth/demo-personas").json()["personas"]
    lake = client.get("/api/v1/lakehouse/status").json()
    assert lake["workstream"] == "lakehouse"
    assert lake["status"] in {"ready", "stub"}
    assert client.get("/api/v1/knowledge/status").json()["workstream"] == "knowledge"
    assert client.get("/api/v1/contexts/status").json()["workstream"] == "contexts"
    assert client.get("/api/v1/chat/status").json()["workstream"] == "chat"
    assert client.get("/api/v1/bi/today").status_code == 200
    connectors = client.get("/api/v1/connectors/").json()
    assert len(connectors) >= 8
    assert client.get("/api/v1/agents/status").json()["status"] == "ok"
    ai_status = client.get("/api/v1/ai/status").json()
    assert ai_status["workstream"] == "ai"
    assert ai_status["status"] == "ok"


@pytest.mark.unit
def test_login_and_chat_stub() -> None:
    client = TestClient(create_app())
    login = client.post("/api/v1/auth/login", json={"persona": "treasury_manager"})
    assert login.status_code == 200
    assert login.json()["landing"] == "/b/today"
    chat = client.post("/api/v1/chat/ask", json={"question": "Headroom for Bank X?"})
    assert chat.status_code == 200
    # Workstream D wires chat runtime: status is ok (was foundation stub).
    body = chat.json()
    assert body["status"] == "ok"
    assert body["decision"] in {"approve", "refer", "block"}
    assert client.get("/api/v1/contexts/status").json()["ready"] is True
