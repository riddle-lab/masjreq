"""Lakehouse / medallion API (Workstream B)."""

from __future__ import annotations

import asyncio
import queue
import threading
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from data360.domain.ids import DEMO_AS_OF
from data360.lakehouse.lineage_store import graph_fragment
from data360.lakehouse.models import (
    LakehouseStatus,
    PipelineRun,
    ProgressEvent,
    TableInfo,
    TablePreview,
)
from data360.lakehouse.paths import duckdb_path, lake_root
from data360.lakehouse.quality import QualityService
from data360.lakehouse.registry import DP_TABLE_MAP, catalog, enrich_product, get_product
from data360.lakehouse.runner import (
    get_run,
    last_run,
    list_runs,
    load_pipeline_definition,
    run_pipeline,
)
from data360.lakehouse.source_landscape import load_source_landscape
from data360.lakehouse.store import DeltaLiteStore

router = APIRouter()


class RunRequest(BaseModel):
    target: Literal["bronze", "silver", "gold", "all"] = "all"
    force_fixtures: bool = False


@router.get("/status")
def status() -> LakehouseStatus:
    store = DeltaLiteStore()
    layers: dict[str, dict[str, Any]] = {}
    for layer in ("bronze", "silver", "gold", "quarantine"):
        tables = store.list_tables(layer)
        layers[layer] = {
            "table_count": len(tables),
            "row_count": sum(int(t.get("row_count", 0)) for t in tables),
        }
    return LakehouseStatus(
        status="ready",
        workstream="lakehouse",
        ready=True,
        layers=layers,
        last_run=last_run(),
        duckdb_path=str(duckdb_path()),
        lake_root=str(lake_root()),
    )


@router.get("/")
def root() -> LakehouseStatus:
    return status()


@router.get("/pipeline")
def pipeline_definition() -> dict[str, Any]:
    return load_pipeline_definition().model_dump()


@router.post("/run", response_model=PipelineRun)
def run(body: RunRequest) -> PipelineRun:
    return run_pipeline(body.target, force_fixtures=body.force_fixtures)


@router.post("/run/stream")
async def run_stream(body: RunRequest) -> StreamingResponse:
    """SSE stream of stage progress for the Engineering UI."""
    q: queue.Queue[ProgressEvent | None] = queue.Queue()

    def _worker() -> None:
        try:

            def emit(event: ProgressEvent) -> None:
                q.put(event)

            run_pipeline(body.target, emit=emit, force_fixtures=body.force_fixtures)
        except Exception as exc:
            q.put(
                ProgressEvent(
                    run_id="error",
                    event="error",
                    message=str(exc),
                    ts=DEMO_AS_OF,
                )
            )
        finally:
            q.put(None)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    async def event_generator():
        while True:
            try:
                item = await asyncio.to_thread(q.get, True, 0.25)
            except queue.Empty:
                yield ": keepalive\n\n"
                continue
            if item is None:
                break
            payload = item.model_dump_json()
            yield f"event: {item.event}\ndata: {payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/runs")
def runs(limit: int = Query(default=20, ge=1, le=100)) -> list[PipelineRun]:
    return list_runs(limit=limit)


@router.get("/runs/{run_id}")
def run_detail(run_id: str) -> PipelineRun:
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"run not found: {run_id}")
    return run


@router.get("/tables")
def tables(layer: str | None = None) -> list[TableInfo]:
    store = DeltaLiteStore()
    quality_scores: dict[str, float] = {}
    try:
        card = QualityService(store).scorecard()
        for rule in card.rules:
            quality_scores[rule.table] = rule.score
    except Exception:
        pass
    out: list[TableInfo] = []
    for t in store.list_tables(layer):
        out.append(
            TableInfo(
                name=t["name"],
                layer=t["layer"],
                version=int(t.get("version", -1)),
                row_count=int(t.get("row_count", 0)),
                columns=list(t.get("columns") or []),
                path=str(t.get("path", "")),
                source_system=t.get("source_system"),
                updated_at=t.get("updated_at"),
                dq_score=quality_scores.get(t["name"]),
            )
        )
    return out


@router.get("/tables/{name}/preview")
def table_preview(
    name: str,
    layer: str = Query(default="gold"),
    limit: int = Query(default=50, ge=1, le=500),
    version: int | None = None,
) -> TablePreview:
    store = DeltaLiteStore()
    info = store.table_info(layer, name)
    if not info:
        raise HTTPException(status_code=404, detail=f"table not found: {layer}.{name}")
    rows = store.read_rows(layer, name, limit=limit, version=version)
    columns = list(info.get("columns") or (list(rows[0].keys()) if rows else []))
    return TablePreview(
        name=name,
        layer=layer,  # type: ignore[arg-type]
        version=int(info.get("version", -1)),
        columns=columns,
        rows=rows,
    )


@router.get("/data-products")
def data_products() -> list[dict[str, Any]]:
    store = DeltaLiteStore()
    card = QualityService(store).scorecard()
    freshness = DEMO_AS_OF
    return [
        enrich_product(p, freshness=freshness, quality_score=card.overall_score or 0.0)
        for p in catalog()
    ]


@router.get("/data-products/{dp_id}")
def data_product_detail(dp_id: str) -> dict[str, Any]:
    product = get_product(dp_id)
    if not product:
        raise HTTPException(status_code=404, detail=f"data product not found: {dp_id}")
    store = DeltaLiteStore()
    card = QualityService(store).scorecard()
    detail = enrich_product(product, freshness=DEMO_AS_OF, quality_score=card.overall_score or 0.0)
    table = DP_TABLE_MAP.get(dp_id)
    if table:
        detail["preview"] = store.read_rows("gold", table, limit=20)
        detail["lineage"] = graph_fragment(ref=f"gold.{table}")
    return detail


@router.get("/lineage")
def lineage(ref: str | None = None) -> dict[str, Any]:
    return graph_fragment(ref=ref)


@router.get("/quality")
def quality() -> dict[str, Any]:
    store = DeltaLiteStore()
    svc = QualityService(store)
    # Re-load last results by reading quarantine + history
    card = svc.scorecard()
    return {
        "scorecard": card.model_dump(),
        "rules": svc.rule_catalog(),
        "quarantine_sample": svc.list_quarantine(limit=50),
        "connector_slots": [
            {
                "id": "informatica-idq",
                "label": "Informatica IDQ",
                "status": "slot",
                "owner": "ws-f",
            },
            {"id": "atlan", "label": "Atlan", "status": "slot", "owner": "ws-f"},
            {"id": "collibra", "label": "Collibra", "status": "slot", "owner": "ws-f"},
            {"id": "alation", "label": "Alation", "status": "slot", "owner": "ws-f"},
        ],
    }


@router.get("/quarantine")
def quarantine(limit: int = Query(default=100, ge=1, le=500)) -> list[dict[str, Any]]:
    return QualityService(DeltaLiteStore()).list_quarantine(limit=limit)


@router.get("/source-defects")
def source_defects() -> dict[str, Any]:
    """Committed MANIFEST landscape (messy sources + injected defects) for the demo."""
    return load_source_landscape()
