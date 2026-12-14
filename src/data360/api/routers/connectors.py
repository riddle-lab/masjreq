"""Simulated connectors — registry, sync, badges for Workstream F."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from data360.connectors.registry import get_registry
from data360.domain.connectors import (
    CONNECTOR_IDS,
    ConnectorBadge,
    ConnectorDescriptor,
    ConnectorSyncResult,
)

router = APIRouter()


class ConnectorConfigPatch(BaseModel):
    config: dict = Field(default_factory=dict)


@router.get("/status")
def status() -> dict:
    registry = get_registry()
    return {
        "status": "ok",
        "workstream": "connectors",
        "ready": True,
        "simulated": True,
        "connector_count": len(registry.list()),
        "message": "Meet them where they are — existing tools absorbed without scrapping.",
    }


@router.get("/", response_model=list[ConnectorDescriptor])
def list_connectors() -> list[ConnectorDescriptor]:
    return get_registry().list()


@router.get("/badges", response_model=list[ConnectorBadge])
def list_badges() -> list[ConnectorBadge]:
    """Embeddable badges for governance / catalog / lineage UIs (WS-B/C/D)."""
    return get_registry().badges()


@router.get("/{connector_id}", response_model=ConnectorDescriptor)
def get_connector(connector_id: str) -> ConnectorDescriptor:
    adapter = get_registry().get(connector_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail="Unknown connector")
    return adapter.descriptor()


@router.patch("/{connector_id}/config", response_model=ConnectorDescriptor)
def patch_config(connector_id: str, body: ConnectorConfigPatch) -> ConnectorDescriptor:
    updated = get_registry().update_config(connector_id, body.config)
    if updated is None:
        raise HTTPException(status_code=404, detail="Unknown connector")
    return updated


@router.post("/{connector_id}/sync", response_model=ConnectorSyncResult)
def sync_connector(connector_id: str) -> ConnectorSyncResult:
    if connector_id not in CONNECTOR_IDS and get_registry().get(connector_id) is None:
        raise HTTPException(status_code=404, detail="Unknown connector")
    result = get_registry().sync(connector_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Unknown connector")
    return result
