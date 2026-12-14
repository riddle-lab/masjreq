"""Integration checks for the consolidated Data360 demo seed path."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app


@pytest.mark.integration
def test_demo_seed_and_hero_chat(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify seeded demo surfaces: BI gold + hero chat (no re-run under live lock)."""
    repo_data = Path(__file__).resolve().parents[2] / "data"
    monkeypatch.setenv("DATA360_DATA_ROOT", str(repo_data))
    from data360.config.settings import get_settings

    get_settings.cache_clear()

    marker = repo_data / ".demo_seeded"
    if not marker.exists():
        from data360.demo.seed import seed

        marker = seed()
    assert marker.exists()
    text = marker.read_text()
    assert "contexts=" in text or "contexts_published=" in text

    client = TestClient(create_app())
    today = client.get("/api/v1/bi/today")
    assert today.status_code == 200
    body = today.json()
    assert body.get("tiles")
    tiles = {t["use_case_id"]: t for t in body["tiles"]}
    assert tiles["UC-CPTY-LIMIT"]["primary_metric"]["value"] == "0.8234"
    assert tiles["UC-FX-DAILY-PNL"]["primary_metric"]["value"] == "-1200000.00"

    chat = client.post(
        "/api/v1/chat/ask",
        json={
            "question": "New USD 10M FX swap with Bank X: is there limit headroom?",
            "use_case_id": "UC-CPTY-LIMIT",
        },
    )
    assert chat.status_code == 200
    answer = chat.json()
    assert answer["decision"] == "refer"
    util = next(
        (
            m
            for m in answer.get("metrics", [])
            if "util" in str(m.get("id", "")).lower()
            or "util" in str(m.get("label", "")).lower()
        ),
        None,
    )
    assert util is not None
    assert str(util["value"]).startswith("0.82")
