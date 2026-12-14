"""Connector contracts."""

from pydantic import BaseModel, Field

CONNECTOR_IDS = [
    "axon",
    "informatica-idq",
    "atlan",
    "collibra",
    "alation",
    "cloudera",
    "unity-catalog",
    "sqoop",
]


class ConnectorDescriptor(BaseModel):
    id: str
    name: str
    category: str
    status: str = "configured"
    description: str = ""


class ConnectorSyncResult(BaseModel):
    connector_id: str
    status: str
    records: int = 0
    message: str = ""
    detail: dict = Field(default_factory=dict)
