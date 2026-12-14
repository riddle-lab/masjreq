"""Workstream C — Knowledge Product management tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.knowledge.conflicts import detect_conflicts
from data360.knowledge.documents import extract_text_from_bytes, ingest_document
from data360.knowledge.extractor.heuristic import HeuristicExtractor
from data360.knowledge.extractor.llm import LlmExtractor
from data360.knowledge.service import KnowledgeService, get_knowledge_service
from data360.knowledge.store import get_kp, list_kps, materialize_seed_kps, save_kp
from data360.knowledge.versioning import compare_kps, delta_by_ids


@pytest.fixture()
def kpm_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "data"
    root.mkdir()
    monkeypatch.setenv("DATA360_DATA_ROOT", str(root))
    from data360.config.settings import get_settings

    get_settings.cache_clear()
    get_knowledge_service.cache_clear()
    materialize_seed_kps(force=True)
    return root


@pytest.mark.unit
def test_seed_kps_materialize(kpm_root: Path) -> None:
    kps = list_kps()
    ids = {kp.id for kp in kps}
    assert "KP-CPTY-LIMIT-HEADROOM" in ids
    assert "KP-CREDIT-DECISION" in ids
    assert "KP-FUNDING-LIQUIDITY-PLACEMENT" in ids
    assert "KP-FX-DAILY-PNL-CONTROLS" in ids
    approved = get_kp("KP-CPTY-LIMIT-HEADROOM")
    assert approved is not None
    assert approved.status == "approved"
    assert any(t.value == "0.80" for t in approved.thresholds_and_limits)


@pytest.mark.unit
def test_pdf_docx_txt_extraction_from_ws_a_docs(kpm_root: Path) -> None:
    docs = Path("data/docs")
    txt = docs / "policies" / "counterparty_limit_framework_v2.txt"
    pdf = docs / "policies" / "counterparty_limit_framework_v1.pdf"
    docx = docs / "policies" / "counterparty_limit_framework_v2.docx"
    assert txt.exists() and pdf.exists() and docx.exists()

    t_text, _ = extract_text_from_bytes(txt.name, txt.read_bytes())
    assert "80%" in t_text or "0.80" in t_text or "80" in t_text

    p_text, p_pages = extract_text_from_bytes(pdf.name, pdf.read_bytes())
    assert "75%" in p_text or "75" in p_text
    assert p_pages

    d_text, _ = extract_text_from_bytes(docx.name, docx.read_bytes())
    assert "Available Headroom" in d_text or "80%" in d_text


@pytest.mark.unit
def test_heuristic_extract_repeatability(kpm_root: Path) -> None:
    path = Path("data/docs/policies/counterparty_limit_framework_v2.txt")
    doc = ingest_document(filename=path.name, data=path.read_bytes(), uploaded_by="test")
    extractor = HeuristicExtractor()
    first = extractor.extract(doc, config_version="1.0.0")
    second = extractor.extract(doc, config_version="1.0.0")
    assert first.manifest.repeatable_key == second.manifest.repeatable_key
    assert {kp.id for kp in first.knowledge_products} == {
        kp.id for kp in second.knowledge_products
    }
    assert any(kp.id == "KP-CPTY-LIMIT-HEADROOM" for kp in first.knowledge_products)


@pytest.mark.unit
def test_desk_note_conflict_80_vs_85(kpm_root: Path) -> None:
    findings = detect_conflicts()
    assert findings
    threshold = [
        f
        for f in findings
        if f.kind == "threshold_mismatch"
        and {"KP-CPTY-LIMIT-HEADROOM", "KP-CPTY-DESK-LIMIT-NOTE"}
        <= {f.left.kp_id, f.right.kp_id}
    ]
    assert threshold
    assert threshold[0].auto_merged is False
    values = {
        threshold[0].left.threshold.value if threshold[0].left.threshold else "",
        threshold[0].right.threshold.value if threshold[0].right.threshold else "",
    }
    assert "0.80" in values and "0.85" in values


@pytest.mark.unit
def test_v1_v2_delta(kpm_root: Path) -> None:
    materialize_seed_kps(force=True)
    delta = delta_by_ids("KP-CPTY-LIMIT-HEADROOM", "0.9.0")
    assert delta.reapproval_required
    changed = [s for s in delta.sections if s.change_type != "unchanged"]
    assert changed
    thr = next(s for s in delta.sections if s.section == "thresholds_and_limits")
    assert thr.change_type == "changed"


@pytest.mark.unit
def test_llm_extractor_uses_private_llm_seam(kpm_root: Path) -> None:
    path = Path("data/docs/guidelines/dxb_fx_desk_limit_note.txt")
    doc = ingest_document(filename=path.name, data=path.read_bytes())
    called: list[str] = []

    def fake_llm(prompt: str, *, purpose: str = "kp_extract") -> str:
        called.append(purpose)
        from data360.ai import ask_private_llm

        return ask_private_llm(prompt, purpose=purpose).text

    extractor = LlmExtractor(llm_complete=fake_llm)
    result = extractor.extract(doc)
    assert called == ["kp_extract"]
    assert result.knowledge_products
    assert "llm" in result.extractor_name


@pytest.mark.unit
def test_review_approve_and_catalog_default(kpm_root: Path) -> None:
    client = TestClient(create_app())
    # Ensure service uses tmp root
    get_knowledge_service.cache_clear()
    boot = client.post("/api/v1/knowledge/bootstrap")
    assert boot.status_code == 200

    desk = client.get("/api/v1/knowledge/kps/KP-CPTY-DESK-LIMIT-NOTE")
    assert desk.status_code == 200
    assert desk.json()["status"] == "ready_for_review"

    rejected = client.post(
        "/api/v1/knowledge/kps/KP-CPTY-DESK-LIMIT-NOTE/review",
        json={"action": "return", "actor": "governance_lead", "comment": "needs owner"},
    )
    assert rejected.status_code == 200

    catalog = client.get("/api/v1/knowledge/catalog/search?q=headroom")
    assert catalog.status_code == 200
    body = catalog.json()
    assert body["count"] >= 1
    assert all(i["status"] in {"approved", "published"} for i in body["items"])


@pytest.mark.unit
def test_mcp_resource_approved_only(kpm_root: Path) -> None:
    client = TestClient(create_app())
    get_knowledge_service.cache_clear()
    client.post("/api/v1/knowledge/bootstrap")
    desc = client.get("/api/v1/knowledge/mcp")
    assert desc.status_code == 200
    assert desc.json()["name"] == "data360_knowledge_products"

    ok = client.get("/api/v1/knowledge/mcp/resources/KP-CPTY-LIMIT-HEADROOM")
    assert ok.status_code == 200
    blocked = client.get("/api/v1/knowledge/mcp/resources/KP-CPTY-DESK-LIMIT-NOTE")
    assert blocked.status_code == 403


@pytest.mark.unit
def test_extract_api_on_policy_doc(kpm_root: Path) -> None:
    client = TestClient(create_app())
    get_knowledge_service.cache_clear()
    svc = KnowledgeService()
    imported = svc.import_policy_docs(Path("data/docs"))
    assert imported
    docs = client.get("/api/v1/knowledge/documents").json()["items"]
    v2 = next(d for d in docs if "v2" in d["filename"].lower() and "limit" in d["filename"].lower())
    discover = client.post(
        "/api/v1/knowledge/discover",
        json={"document_id": v2["id"]},
    )
    assert discover.status_code == 200
    manifest = discover.json()
    assert manifest["proposed_kps"]

    extract = client.post(
        "/api/v1/knowledge/extract",
        json={
            "document_id": v2["id"],
            "approved_boundaries": manifest["proposed_kps"],
            "persist": True,
            "use_llm": True,
        },
    )
    assert extract.status_code == 200
    assert extract.json()["saved"]


@pytest.mark.unit
def test_compare_kps_helper(kpm_root: Path) -> None:
    a = get_kp("KP-CPTY-LIMIT-HEADROOM")
    b = get_kp("KP-CPTY-LIMIT-HEADROOM")
    assert a and b
    b = b.model_copy(deep=True)
    b.version = "1.1.0"
    b.business_summary = "Changed summary for test"
    delta = compare_kps(a, b)
    assert any(s.section == "business_summary" and s.change_type == "changed" for s in delta.sections)
    save_kp(a)  # no-op safety
