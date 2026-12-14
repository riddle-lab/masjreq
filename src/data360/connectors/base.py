"""Base types for SIMULATED connector adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any, ClassVar
from uuid import uuid4

from data360.connectors.fixtures import (
    AS_OF,
    BANK_EXISTING_INVENTORY,
    DATA360_DATA_PRODUCTS,
    DATA360_KNOWLEDGE_PRODUCTS,
    DATA360_LINEAGE_EDGES,
)
from data360.domain.connectors import (
    ConnectorBadge,
    ConnectorDescriptor,
    ConnectorSyncResult,
    SyncDiffItem,
)


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class SimulatedAdapter(ABC):
    """Base for clearly-labelled SIMULATED enterprise connectors."""

    id: ClassVar[str]
    name: ClassVar[str]
    category: ClassVar[str]
    vendor: ClassVar[str]
    capabilities: ClassVar[list[str]]
    description: ClassVar[str]
    default_config: ClassVar[dict[str, Any]]

    def __init__(self) -> None:
        self._last_sync_at: str | None = None
        self._last_records: int = 0
        self._health: str = "healthy"
        self._status: str = "configured"
        self._config: dict[str, Any] = dict(self.default_config)

    @property
    def simulated(self) -> bool:
        return True

    def descriptor(self) -> ConnectorDescriptor:
        inventory = BANK_EXISTING_INVENTORY.get(self.id, [])
        badge = ConnectorBadge(
            connector_id=self.id,
            label=self.name,
            health=self._health if self._last_sync_at else "never_synced",
            last_sync_at=self._last_sync_at,
            simulated=True,
            category=self.category,
            records_synced=self._last_records,
        )
        return ConnectorDescriptor(
            id=self.id,
            name=self.name,
            category=self.category,
            status=self._status,
            description=self.description,
            simulated=True,
            vendor=self.vendor,
            capabilities=list(self.capabilities),
            health=self._health,
            last_sync_at=self._last_sync_at,
            connection_config=dict(self._config),
            inventory_summary={
                "existing_tool_assets": len(inventory),
                "sample": inventory[:3],
                "as_of": AS_OF,
                "label": "SIMULATED inventory of tools the bank already runs",
            },
            badge=badge,
            message=(
                "Meet them where they are — absorb existing tool inventory into Data360 "
                "without scrapping Axon/IDQ/Atlan/Collibra/Alation/CDP/UC/Sqoop."
            ),
        )

    def update_config(self, patch: dict[str, Any]) -> ConnectorDescriptor:
        for key, value in patch.items():
            if key in self._config:
                self._config[key] = value
        self._status = "configured"
        return self.descriptor()

    def sync(self) -> ConnectorSyncResult:
        started = utc_now()
        native, diffs = self.transform()
        finished = utc_now()
        self._last_sync_at = finished
        self._last_records = len(diffs)
        self._health = "healthy"
        self._status = "synced"
        return ConnectorSyncResult(
            connector_id=self.id,
            status="succeeded",
            records=len(diffs),
            message=(
                f"SIMULATED sync with {self.name}: transformed Data360 DPs/KPs to native "
                f"{self.vendor} shape and merged bank inventory."
            ),
            detail={
                "simulated": True,
                "run_id": str(uuid4()),
                "capabilities_used": list(self.capabilities),
                "existing_inventory_absorbed": len(BANK_EXISTING_INVENTORY.get(self.id, [])),
            },
            started_at=started,
            finished_at=finished,
            direction="bidirectional",
            native_payload_sample=native,
            diff=diffs,
            simulated=True,
        )

    @abstractmethod
    def transform(self) -> tuple[dict[str, Any], list[SyncDiffItem]]:
        """Map Data360 metadata ↔ native tool shape; return sample + diff."""

    def _dp_diffs(self, native_type: str, id_prefix: str) -> list[SyncDiffItem]:
        items: list[SyncDiffItem] = []
        for dp in DATA360_DATA_PRODUCTS:
            items.append(
                SyncDiffItem(
                    entity_type=native_type,
                    native_id=f"{id_prefix}{dp['id']}",
                    data360_id=dp["id"],
                    action="pushed",
                    summary=f"Push DP {dp['id']} ({dp['name']}) as {native_type}",
                )
            )
        return items

    def _kp_diffs(self, native_type: str, id_prefix: str) -> list[SyncDiffItem]:
        items: list[SyncDiffItem] = []
        for kp in DATA360_KNOWLEDGE_PRODUCTS:
            items.append(
                SyncDiffItem(
                    entity_type=native_type,
                    native_id=f"{id_prefix}{kp['id']}",
                    data360_id=kp["id"],
                    action="pushed",
                    summary=f"Push KP {kp['id']} terms → {native_type}",
                )
            )
        return items

    def _lineage_diffs(self, native_type: str) -> list[SyncDiffItem]:
        return [
            SyncDiffItem(
                entity_type=native_type,
                native_id=f"{edge['from_id']}->{edge['to_id']}",
                data360_id=edge["to_id"],
                action="updated",
                summary=f"Sync lineage via {edge['job']}",
            )
            for edge in DATA360_LINEAGE_EDGES
        ]

    def _import_existing(self, entity_type: str) -> list[SyncDiffItem]:
        return [
            SyncDiffItem(
                entity_type=entity_type,
                native_id=str(asset.get("id")),
                data360_id=None,
                action="imported",
                summary=f"Absorb existing {asset.get('name')} into Data360 catalog",
            )
            for asset in BANK_EXISTING_INVENTORY.get(self.id, [])
        ]
