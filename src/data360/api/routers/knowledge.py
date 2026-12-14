"""Knowledge Product management API (Workstream C)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from data360.knowledge.catalog import rag_payload, to_summaries
from data360.knowledge.review import ReviewRequest
from data360.knowledge.service import get_knowledge_service

router = APIRouter()


class ExtractRequest(BaseModel):
    document_id: str
    config_version: str | None = None
    domain: str | None = None
    approved_boundaries: list[dict[str, Any]] | None = None
    persist: bool = True
    use_llm: bool = False


class DiscoverRequest(BaseModel):
    document_id: str
    config_version: str | None = None
    domain: str | None = None
    use_llm: bool = False


class ShareRequest(BaseModel):
    to_bu: str
    granted_by: str = "governance_lead"
    purpose: str = ""


class ConfigUpdateRequest(BaseModel):
    updates: dict[str, Any] = Field(default_factory=dict)
    actor: str = "governance_lead"


class ConflictDecisionRequest(BaseModel):
    conflict_id: str
    decision: str
    authoritative_kp_id: str | None = None
    comment: str = ""
    actor: str = "governance_lead"


class RegenRequest(BaseModel):
    document_id: str
    kp_ids: list[str] | None = None


def _svc():
    return get_knowledge_service()


@router.get("/status")
def status() -> dict:
    return _svc().status()


@router.get("/")
def root() -> dict:
    return status()


@router.get("/kps")
def list_kps(
    domain: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    q: str = "",
    approved_effective_only: bool = False,
    persona: str | None = None,
) -> dict:
    kps = _svc().list_kps(
        domain=domain,
        status=status_filter,
        q=q,
        approved_effective_only=approved_effective_only,
        persona=persona,
    )
    return {"items": [s.model_dump(mode="json") for s in to_summaries(kps)], "count": len(kps)}


@router.get("/kps/{kp_id}")
def get_kp(kp_id: str) -> dict:
    try:
        kp = _svc().get_kp(kp_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return kp.model_dump(mode="json")


@router.get("/kps/{kp_id}/rag")
def get_kp_rag(kp_id: str) -> dict:
    try:
        kp = _svc().get_kp(kp_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return rag_payload(kp)


@router.post("/kps/{kp_id}/review")
def review_kp_endpoint(kp_id: str, body: ReviewRequest) -> dict:
    try:
        return _svc().review(kp_id, body)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reviews/pending")
def pending_reviews(supervisor_only: bool = False) -> dict:
    items = _svc().pending(supervisor_only=supervisor_only)
    return {"items": [kp.model_dump(mode="json") for kp in items], "count": len(items)}


@router.post("/documents")
async def upload_document(
    file: UploadFile = File(...),
    uploaded_by: str = Form(default="system"),
    domain_hint: str = Form(default=""),
    business_unit: str = Form(default="Treasury"),
) -> dict:
    data = await file.read()
    if not file.filename:
        raise HTTPException(status_code=400, detail="filename required")
    try:
        doc = _svc().upload_document(
            filename=file.filename,
            data=data,
            uploaded_by=uploaded_by,
            domain_hint=domain_hint,
            business_unit=business_unit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return doc.model_dump(mode="json")


@router.get("/documents")
def list_documents() -> dict:
    docs = _svc().list_documents()
    return {
        "items": [
            {
                "id": d.id,
                "name": d.name,
                "filename": d.filename,
                "fingerprint": d.fingerprint,
                "page_count": d.page_count,
                "uploaded_at": d.uploaded_at,
                "domain_hint": d.domain_hint,
                "business_unit": d.business_unit,
            }
            for d in docs
        ],
        "count": len(docs),
    }


@router.get("/documents/{document_id}")
def get_document(document_id: str) -> dict:
    try:
        return _svc().get_document(document_id).model_dump(mode="json")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/documents/{document_id}/side-view")
def document_side_view(document_id: str) -> dict:
    try:
        return _svc().document_side_view(document_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/discover")
def discover(body: DiscoverRequest) -> dict:
    try:
        manifest = _svc().discover(
            body.document_id,
            config_version=body.config_version,
            domain=body.domain,
            use_llm=body.use_llm,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return manifest.model_dump(mode="json")


@router.post("/extract")
def extract(body: ExtractRequest) -> dict:
    try:
        return _svc().extract(
            body.document_id,
            config_version=body.config_version,
            domain=body.domain,
            approved_boundaries=body.approved_boundaries,
            persist=body.persist,
            use_llm=body.use_llm,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/catalog/search")
def catalog_search(
    q: str = "",
    domain: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    keyword: str | None = None,
    entity: str | None = None,
    document_id: str | None = None,
    business_unit: str | None = None,
    kp_id: str | None = None,
    approved_effective_only: bool = True,
    persona: str | None = None,
) -> dict:
    from data360.knowledge.access import persona_business_unit

    kps = _svc().search(
        q=q,
        domain=domain,
        status=status_filter,
        keyword=keyword,
        entity=entity,
        document_id=document_id,
        business_unit=business_unit,
        kp_id=kp_id,
        approved_effective_only=approved_effective_only,
        persona_bu=persona_business_unit(persona),
    )
    return {
        "items": [rag_payload(kp) for kp in kps],
        "count": len(kps),
        "default_filter": "approved_effective_only" if approved_effective_only else "all",
    }


@router.get("/config")
def get_config() -> dict:
    return _svc().config()


@router.patch("/config/{domain}")
def patch_config(domain: str, body: ConfigUpdateRequest) -> dict:
    try:
        return _svc().update_domain_config(domain, body.updates, body.actor)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/conflicts")
def list_conflicts() -> dict:
    items = _svc().conflicts()
    return {"items": items, "count": len(items), "auto_merge": False}


@router.post("/conflicts/decide")
def decide_conflict(body: ConflictDecisionRequest) -> dict:
    try:
        return _svc().resolve_conflict(body.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/kps/{kp_id}/delta")
def kp_delta(kp_id: str, from_version: str, to_version: str | None = None) -> dict:
    try:
        return _svc().delta(kp_id, from_version, to_version)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/monitoring/fingerprints")
def fingerprint_scan() -> dict:
    items = _svc().fingerprint_scan()
    return {"items": items, "count": len(items)}


@router.post("/regenerate")
def selective_regenerate(body: RegenRequest) -> dict:
    try:
        return _svc().selective_regen(body.document_id, body.kp_ids)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/kps/{kp_id}/share")
def share_kp(kp_id: str, body: ShareRequest) -> dict:
    try:
        kp = _svc().share(kp_id, body.to_bu, body.granted_by, body.purpose)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return kp.model_dump(mode="json")


@router.post("/kps/{kp_id}/unshare")
def unshare_kp(kp_id: str, body: ShareRequest) -> dict:
    try:
        kp = _svc().unshare(kp_id, body.to_bu, body.granted_by)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return kp.model_dump(mode="json")


@router.get("/mcp")
def mcp_descriptor() -> dict:
    return _svc().mcp_descriptor()


@router.get("/mcp/resources")
def mcp_list(q: str = "", domain: str | None = None) -> dict:
    items = _svc().mcp_list(q=q, domain=domain)
    return {"resources": items, "count": len(items)}


@router.get("/mcp/resources/{kp_id}")
def mcp_read(kp_id: str) -> dict:
    try:
        return _svc().mcp_read(kp_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/bootstrap")
def bootstrap() -> dict:
    """Materialize seeds + import WS-A policy docs (idempotent)."""
    svc = _svc()
    from data360.knowledge import store
    from data360.knowledge.config import ensure_default_configs

    seeds = store.materialize_seed_kps(force=False)
    configs = ensure_default_configs()
    docs = svc.import_policy_docs()
    return {
        "seeded_kps": seeds,
        "configs": configs,
        "imported_documents": docs,
        "status": svc.status(),
    }
