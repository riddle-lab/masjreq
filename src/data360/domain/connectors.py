"""Connector contracts (Workstream F — additive extensions for demo)."""

from enum import StrEnum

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
    # Bonus adapters (still simulated) for restricted plane / CDC story
    "oracle-26ai",
    "confluent-kafka",
]


class ConnectorCapability(StrEnum):
    IMPORT_METADATA = "import_metadata"
    EXPORT_DP_KP = "export_dp_kp"
    SYNC_LINEAGE = "sync_lineage"
    RUN_DQ = "run_dq"
    PUSH_GLOSSARY = "push_glossary"


class ConnectorBadge(BaseModel):
    """Embeddable health badge for governance / catalog / lineage UIs."""

    connector_id: str
    label: str
    health: str  # healthy | degraded | offline | never_synced
    last_sync_at: str | None = None
    simulated: bool = True
    category: str = ""
    records_synced: int = 0


class ConnectorDescriptor(BaseModel):
    id: str
    name: str
    category: str
    status: str = "configured"
    description: str = ""
    simulated: bool = True
    vendor: str = ""
    capabilities: list[str] = Field(default_factory=list)
    health: str = "healthy"
    last_sync_at: str | None = None
    connection_config: dict = Field(default_factory=dict)
    inventory_summary: dict = Field(default_factory=dict)
    badge: ConnectorBadge | None = None
    message: str = "Meet them where they are — absorb existing tools without scrapping them."


class SyncDiffItem(BaseModel):
    entity_type: str
    native_id: str
    data360_id: str | None = None
    action: str  # created | updated | unchanged | pushed | imported
    summary: str = ""


class ConnectorSyncResult(BaseModel):
    connector_id: str
    status: str
    records: int = 0
    message: str = ""
    detail: dict = Field(default_factory=dict)
    started_at: str | None = None
    finished_at: str | None = None
    direction: str = "bidirectional"
    native_payload_sample: dict = Field(default_factory=dict)
    diff: list[SyncDiffItem] = Field(default_factory=list)
    simulated: bool = True
