"""Context definition and management APIs (Workstream D)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from data360.config.settings import get_settings
from data360.contexts.authz import filter_visible_contexts
from data360.contexts.fixtures import get_dp, get_kp, list_dps, list_kps
from data360.contexts.formulas import enrich_formula, validate_expression
from data360.contexts.recommendations import recommend_bindings, recommend_dps, recommend_kps
from data360.contexts.store import get_context_store
from data360.domain.contexts import (
    AssetRef,
    Binding,
    Context,
    Formula,
    Intent,
    Recommendation,
    ValidationResult,
)

router = APIRouter()


class ContextCreate(BaseModel):
    id: str | None = None
    name: str
    business_unit: str = "Treasury"
    domain: str = "treasury"
    sub_domain: str = ""
    description: str = ""
    purpose: str = ""
    owner: str = ""
    steward: str = ""
    authorized_groups: list[str] = Field(default_factory=lambda: ["treasury", "business"])
    members: list[str] = Field(default_factory=list)
    effective_date: str | None = None
    review_cadence: str = "12_months"
    use_case_id: str | None = None


class RefsUpdate(BaseModel):
    kp_refs: list[AssetRef] | None = None
    dp_refs: list[AssetRef] | None = None


class FormulaValidateRequest(BaseModel):
    expression: str
    result_type: str = "decimal"
    known_attributes: dict[str, str] | None = None


class ImpactRequest(BaseModel):
    asset_id: str
    new_version: str


@router.get("/status")
def status() -> dict:
    store = get_context_store()
    return {
        "status": "ok",
        "workstream": "contexts",
        "ready": True,
        "context_count": len(store.list_contexts()),
    }


@router.get("/")
def list_contexts(
    persona: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
) -> dict[str, Any]:
    settings = get_settings()
    store = get_context_store()
    items = store.list_contexts()
    items = filter_visible_contexts(items, persona, enforce=settings.auth_enforce)
    if status_filter:
        items = [c for c in items if c.status == status_filter]
    return {"contexts": [c.model_dump(mode="json") for c in items]}


@router.post("/", response_model=Context)
def create_context(body: ContextCreate) -> Context:
    store = get_context_store()
    try:
        return store.create(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/catalog/kps")
def catalog_kps(
    domain: str | None = None,
    q: str | None = None,
    status: str | None = Query(default="published"),
) -> dict[str, Any]:
    return {"kps": [k.model_dump(mode="json") for k in list_kps(domain=domain, status=status, q=q)]}


@router.get("/catalog/dps")
def catalog_dps(domain: str | None = None, q: str | None = None) -> dict[str, Any]:
    return {"dps": [d.model_dump(mode="json") for d in list_dps(domain=domain, q=q)]}


@router.get("/recommend")
def recommend(
    q: str = Query(..., min_length=1),
    domain: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    kps = recommend_kps(intent_text=q, domain=domain)
    dps = recommend_dps(intent_text=q, domain=domain)
    bindings = recommend_bindings(
        kp_ids=[k.id for k in kps[:4]],
        intent_id="INT-DRAFT",
        dp_ids=[d.id for d in dps] or None,
    )
    return {
        "kps": [r.model_dump(mode="json") for r in kps],
        "dps": [r.model_dump(mode="json") for r in dps],
        "bindings": [r.model_dump(mode="json") for r in bindings],
    }


@router.post("/formulas/validate")
def validate_formula(body: FormulaValidateRequest) -> dict[str, Any]:
    errors, warnings = validate_expression(
        body.expression,
        known_attributes=body.known_attributes,
        result_type=body.result_type,
    )
    preview = None
    if not errors:
        from data360.contexts.formulas import business_preview

        preview = business_preview(body.expression)
    return {"ok": not errors, "errors": errors, "warnings": warnings, "preview": preview}


@router.post("/impact")
def flag_impact(body: ImpactRequest) -> dict[str, Any]:
    store = get_context_store()
    impacted = store.flag_impact_from_asset(body.asset_id, body.new_version)
    return {"impacted": impacted, "asset_id": body.asset_id, "new_version": body.new_version}


@router.get("/{ctx_id}", response_model=Context)
def get_context(ctx_id: str) -> Context:
    ctx = get_context_store().get(ctx_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail=f"Context not found: {ctx_id}")
    return ctx


@router.patch("/{ctx_id}", response_model=Context)
def patch_context(ctx_id: str, body: dict[str, Any]) -> Context:
    store = get_context_store()
    try:
        return store.update(ctx_id, body)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{ctx_id}/intents", response_model=Context)
def add_intent(ctx_id: str, body: Intent) -> Context:
    try:
        return get_context_store().add_intent(ctx_id, body)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{ctx_id}/bindings", response_model=Context)
def add_binding(ctx_id: str, body: Binding) -> Context:
    try:
        return get_context_store().add_binding(ctx_id, body)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{ctx_id}/formulas", response_model=Context)
def add_formula(ctx_id: str, body: Formula) -> Context:
    try:
        return get_context_store().add_formula(ctx_id, enrich_formula(body))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{ctx_id}/refs", response_model=Context)
def put_refs(ctx_id: str, body: RefsUpdate) -> Context:
    try:
        return get_context_store().set_refs(ctx_id, kp_refs=body.kp_refs, dp_refs=body.dp_refs)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{ctx_id}/validate", response_model=ValidationResult)
def validate(ctx_id: str) -> ValidationResult:
    try:
        return get_context_store().validate(ctx_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{ctx_id}/publish", response_model=Context)
def publish(ctx_id: str) -> Context:
    try:
        return get_context_store().publish(ctx_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{ctx_id}/graph")
def graph(ctx_id: str) -> dict[str, Any]:
    try:
        return get_context_store().graph_view(ctx_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{ctx_id}/recommendations")
def context_recommendations(ctx_id: str) -> dict[str, list[Recommendation]]:
    ctx = get_context_store().get(ctx_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail=f"Context not found: {ctx_id}")
    text = " ".join(
        [ctx.name, ctx.description, ctx.purpose]
        + [i.name + " " + " ".join(i.keywords) for i in ctx.intents]
    )
    intent_id = ctx.intents[0].id if ctx.intents else "INT-DRAFT"
    kps = recommend_kps(intent_text=text, domain=ctx.domain)
    dps = recommend_dps(intent_text=text, domain=ctx.domain)
    bindings = recommend_bindings(
        kp_ids=[r.id for r in ctx.kp_refs] or [k.id for k in kps[:4]],
        intent_id=intent_id,
        dp_ids=[r.id for r in ctx.dp_refs] or None,
    )
    return {"kps": kps, "dps": dps, "bindings": bindings}


@router.get("/{ctx_id}/assets/kp/{kp_id}")
def kp_detail(ctx_id: str, kp_id: str) -> dict[str, Any]:
    if get_context_store().get(ctx_id) is None:
        raise HTTPException(status_code=404, detail=f"Context not found: {ctx_id}")
    kp = get_kp(kp_id)
    if kp is None:
        raise HTTPException(status_code=404, detail=f"KP not found: {kp_id}")
    return kp.model_dump(mode="json")


@router.get("/{ctx_id}/assets/dp/{dp_id}")
def dp_detail(ctx_id: str, dp_id: str) -> dict[str, Any]:
    if get_context_store().get(ctx_id) is None:
        raise HTTPException(status_code=404, detail=f"Context not found: {ctx_id}")
    dp = get_dp(dp_id)
    if dp is None:
        raise HTTPException(status_code=404, detail=f"DP not found: {dp_id}")
    return dp.model_dump(mode="json")
