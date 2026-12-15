"""Source landscape / MANIFEST defects API."""

from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.lakehouse.source_landscape import load_source_landscape


def test_load_source_landscape_includes_bank_x_id_mismatch() -> None:
    payload = load_source_landscape()
    assert payload["ready"] is True
    assert payload["defect_count"] == 12
    ids = {d["id"] for d in payload["defects"]}
    assert "DEF-ID-MISMATCH-BANKX" in ids
    assert "DEF-DUP-FXSWAP-BANKX" in ids
    bank_x = next(d for d in payload["defects"] if d["id"] == "DEF-ID-MISMATCH-BANKX")
    assert bank_x["use_case_id"] == "UC-CPTY-LIMIT"
    assert "CUST_8821" in bank_x["affected_entities"]


def test_source_defects_endpoint() -> None:
    client = TestClient(create_app())
    res = client.get("/api/v1/lakehouse/source-defects")
    assert res.status_code == 200
    body = res.json()
    assert body["defect_count"] == 12
    assert any(d["id"] == "DEF-ID-MISMATCH-BANKX" for d in body["defects"])
    assert len(body["systems"]) >= 8
