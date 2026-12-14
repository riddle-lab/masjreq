"""Persist and query lineage events (table + column level)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from data360.domain.lineage import LineageEvent, NodeRef
from data360.lakehouse.paths import lake_root
from data360.lakehouse.registry import DP_TABLE_MAP


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _path() -> Path:
    p = lake_root() / "lineage" / "events.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def append_event(
    *,
    action: str,
    inputs: list[dict[str, str]],
    outputs: list[dict[str, str]],
    job: str,
    actor: str = "system",
    columns: list[dict[str, str]] | None = None,
) -> LineageEvent:
    event = LineageEvent(
        event_id=str(uuid.uuid4()),
        ts=_utc_now(),
        action=action,
        inputs=[NodeRef(**i) for i in inputs],
        outputs=[NodeRef(**o) for o in outputs],
        job=job,
        actor=actor,
    )
    record = event.model_dump()
    if columns:
        record["columns"] = columns
    with _path().open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return event


def load_events(limit: int = 500) -> list[dict[str, Any]]:
    path = _path()
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[dict[str, Any]] = []
    for line in lines[-limit:]:
        if line.strip():
            out.append(json.loads(line))
    return out


def record_medallion_lineage(run_id: str) -> None:
    """Emit standard bronze→silver→gold lineage plus DP publish edges."""
    bronze_sources = [
        ("source:flexcube/customer_master.csv", "bronze.flexcube__customer_master"),
        ("source:finmechanics_fmc/deals.csv", "bronze.finmechanics_fmc__deals"),
        ("source:metatrader5/fx_trades.csv", "bronze.metatrader5__fx_trades"),
        ("source:tradenet/trades.csv", "bronze.tradenet__trades"),
        ("source:collateral_csa/csa_schedule.csv", "bronze.collateral_csa__csa_schedule"),
        ("source:alm/nostro_balances.csv", "bronze.alm__nostro_balances"),
        ("source:bloomberg_ice/fx_mids.csv", "bronze.bloomberg_ice__fx_mids"),
    ]
    for src, bronze in bronze_sources:
        append_event(
            action="transform",
            inputs=[{"kind": "table", "id": src}],
            outputs=[{"kind": "table", "id": bronze}],
            job=f"bronze.ingest:{run_id}",
        )

    silver_maps = [
        (
            ["bronze.flexcube__customer_master", "bronze.external_signals__rating_watchlist"],
            "silver.counterparty_golden",
            [
                {"from": "cust_id", "to": "golden_id", "transform": "id_resolution"},
                {"from": "rating", "to": "rating_internal", "transform": "copy"},
            ],
        ),
        (
            [
                "bronze.finmechanics_fmc__deals",
                "bronze.metatrader5__fx_trades",
                "bronze.tradenet__trades",
            ],
            "silver.trades_harmonized",
            [
                {
                    "from": "cpty_code|counterparty|cpty",
                    "to": "golden_id",
                    "transform": "id_resolution",
                },
                {"from": "pair|symbol|ccy_pair", "to": "pair", "transform": "normalize_pair"},
                {"from": "*", "to": "booking_key", "transform": "dedupe_key"},
            ],
        ),
        (
            ["bronze.flexcube__elcm_limits"],
            "silver.limits",
            [{"from": "cust_id", "to": "golden_id", "transform": "id_resolution"}],
        ),
        (
            ["bronze.collateral_csa__csa_schedule"],
            "silver.collateral_csa",
            [{"from": "cpty_ref", "to": "golden_id", "transform": "id_resolution"}],
        ),
    ]
    for inputs, output, cols in silver_maps:
        append_event(
            action="transform",
            inputs=[{"kind": "table", "id": i} for i in inputs],
            outputs=[{"kind": "table", "id": output}],
            job=f"silver.harmonize:{run_id}",
            columns=cols,
        )

    for dp_id, table in DP_TABLE_MAP.items():
        append_event(
            action="publish",
            inputs=[{"kind": "table", "id": "silver.trade_positions"}],
            outputs=[
                {"kind": "table", "id": f"gold.{table}"},
                {"kind": "dp", "id": dp_id},
            ],
            job=f"gold.publish:{run_id}",
        )


def graph_fragment(ref: str | None = None) -> dict[str, Any]:
    events = load_events()
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    def _add(node_id: str, kind: str) -> None:
        if node_id not in nodes:
            layer = None
            if node_id.startswith("bronze."):
                layer = "bronze"
            elif node_id.startswith("silver."):
                layer = "silver"
            elif node_id.startswith("gold.") or kind == "dp":
                layer = "gold"
            elif node_id.startswith("source:"):
                layer = "source"
            nodes[node_id] = {"id": node_id, "kind": kind, "layer": layer}

    for ev in events:
        for inp in ev.get("inputs", []):
            _add(inp["id"], inp.get("kind", "table"))
        for out in ev.get("outputs", []):
            _add(out["id"], out.get("kind", "table"))
        for inp in ev.get("inputs", []):
            for out in ev.get("outputs", []):
                edges.append(
                    {
                        "from": inp["id"],
                        "to": out["id"],
                        "job": ev.get("job", ""),
                        "action": ev.get("action", ""),
                    }
                )

    if ref:
        # Keep nodes connected to ref
        keep = {ref}
        changed = True
        while changed:
            changed = False
            for e in edges:
                if e["from"] in keep and e["to"] not in keep:
                    keep.add(e["to"])
                    changed = True
                if e["to"] in keep and e["from"] not in keep:
                    keep.add(e["from"])
                    changed = True
        nodes = {k: v for k, v in nodes.items() if k in keep}
        edges = [e for e in edges if e["from"] in keep and e["to"] in keep]

    return {"nodes": list(nodes.values()), "edges": edges, "events": events[-50:]}
