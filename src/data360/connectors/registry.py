"""In-process connector registry (SIMULATED adapters)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from data360.connectors.adapters import ALL_ADAPTERS
from data360.connectors.base import SimulatedAdapter
from data360.domain.connectors import ConnectorBadge, ConnectorDescriptor, ConnectorSyncResult


class ConnectorRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, SimulatedAdapter] = {
            cls.id: cls() for cls in ALL_ADAPTERS  # type: ignore[attr-defined]
        }

    def list(self) -> list[ConnectorDescriptor]:
        return [a.descriptor() for a in self._adapters.values()]

    def get(self, connector_id: str) -> SimulatedAdapter | None:
        return self._adapters.get(connector_id)

    def sync(self, connector_id: str) -> ConnectorSyncResult | None:
        adapter = self._adapters.get(connector_id)
        if adapter is None:
            return None
        return adapter.sync()

    def update_config(self, connector_id: str, patch: dict[str, Any]) -> ConnectorDescriptor | None:
        adapter = self._adapters.get(connector_id)
        if adapter is None:
            return None
        return adapter.update_config(patch)

    def badges(self) -> list[ConnectorBadge]:
        out: list[ConnectorBadge] = []
        for adapter in self._adapters.values():
            desc = adapter.descriptor()
            if desc.badge is not None:
                out.append(desc.badge)
        return out


@lru_cache
def get_registry() -> ConnectorRegistry:
    return ConnectorRegistry()
