"""Workstream F — connector registry and sync transforms."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from data360.api.app import create_app
from data360.connectors.registry import ConnectorRegistry
from data360.domain.connectors import CONNECTOR_IDS


@pytest.mark.unit
def test_registry_lists_all_simulated_connectors() -> None:
    registry = ConnectorRegistry()
    descriptors = registry.list()
    ids = {d.id for d in descriptors}
    assert set(CONNECTOR_IDS) <= ids
    assert all(d.simulated for d in descriptors)
    assert all(d.capabilities for d in descriptors)


@pytest.mark.unit
def test_each_connector_sync_returns_native_diff() -> None:
    registry = ConnectorRegistry()
    for connector_id in CONNECTOR_IDS:
        result = registry.sync(connector_id)
        assert result is not None
        assert result.status == "succeeded"
        assert result.simulated is True
        assert result.records > 0
        assert result.diff
        assert result.native_payload_sample.get("simulated") is True
        assert "format" in result.native_payload_sample


@pytest.mark.unit
def test_connectors_api_badges_and_sync() -> None:
    client = TestClient(create_app())
    assert client.get("/api/v1/connectors/status").json()["ready"] is True
    listed = client.get("/api/v1/connectors/").json()
    assert len(listed) >= 8
    badges = client.get("/api/v1/connectors/badges").json()
    assert len(badges) == len(listed)
    sync = client.post("/api/v1/connectors/collibra/sync").json()
    assert sync["status"] == "succeeded"
    assert sync["diff"]
    assert "collibra" in sync["native_payload_sample"]["format"]
    detail = client.get("/api/v1/connectors/collibra").json()
    assert detail["last_sync_at"]
    assert detail["badge"]["health"] == "healthy"
