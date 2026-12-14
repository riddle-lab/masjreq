"""Simulated connectors — foundation lists catalog only."""

from fastapi import APIRouter, HTTPException

from data360.domain.connectors import CONNECTOR_IDS, ConnectorDescriptor, ConnectorSyncResult

router = APIRouter()

_CATALOG = [
    ConnectorDescriptor(id="axon", name="Informatica Axon", category="governance"),
    ConnectorDescriptor(id="informatica-idq", name="Informatica IDQ", category="quality"),
    ConnectorDescriptor(id="atlan", name="Atlan", category="catalog"),
    ConnectorDescriptor(id="collibra", name="Collibra", category="governance"),
    ConnectorDescriptor(id="alation", name="Alation", category="catalog"),
    ConnectorDescriptor(id="cloudera", name="Cloudera Data Platform", category="platform"),
    ConnectorDescriptor(id="unity-catalog", name="Unity Catalog", category="catalog"),
    ConnectorDescriptor(id="sqoop", name="Sqoop", category="ingestion"),
]


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "connectors", "ready": False}


@router.get("/", response_model=list[ConnectorDescriptor])
def list_connectors() -> list[ConnectorDescriptor]:
    return _CATALOG


@router.get("/{connector_id}", response_model=ConnectorDescriptor)
def get_connector(connector_id: str) -> ConnectorDescriptor:
    for item in _CATALOG:
        if item.id == connector_id:
            return item
    raise HTTPException(status_code=404, detail="Unknown connector")


@router.post("/{connector_id}/sync", response_model=ConnectorSyncResult)
def sync_connector(connector_id: str) -> ConnectorSyncResult:
    if connector_id not in CONNECTOR_IDS:
        raise HTTPException(status_code=404, detail="Unknown connector")
    return ConnectorSyncResult(
        connector_id=connector_id,
        status="stub",
        records=0,
        message="Connector sync not implemented yet (foundation stub).",
    )
