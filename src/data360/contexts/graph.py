"""Embedded BU context graph (networkx-style semantics, no graph DB service).

Persists nodes/edges as JSON under the data root. Physically one common graph;
logically isolated by Context node membership (FR-CTX-12..14).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class GraphStore:
    """Lightweight directed multigraph with typed nodes and edges."""

    nodes: dict[str, dict[str, Any]] = field(default_factory=dict)
    edges: list[dict[str, str]] = field(default_factory=list)
    path: Path | None = None

    def add_node(self, node_id: str, kind: str, label: str, **meta: Any) -> None:
        self.nodes[node_id] = {"id": node_id, "kind": kind, "label": label, "meta": meta}

    def has_node(self, node_id: str) -> bool:
        return node_id in self.nodes

    def add_edge(self, source: str, target: str, relation: str) -> None:
        if not self.has_node(source) or not self.has_node(target):
            raise ValueError(f"Cannot add edge {source}-[{relation}]->{target}: missing node")
        edge = {"source": source, "target": target, "relation": relation}
        if edge not in self.edges:
            self.edges.append(edge)

    def neighbors(self, node_id: str, relation: str | None = None) -> list[str]:
        out: list[str] = []
        for edge in self.edges:
            if edge["source"] != node_id:
                continue
            if relation and edge["relation"] != relation:
                continue
            out.append(edge["target"])
        return out

    def subgraph_for_context(self, context_id: str) -> GraphStore:
        """Return the logical subgraph anchored at a Context node (no cross-context leak)."""
        if not self.has_node(context_id):
            return GraphStore()
        keep: set[str] = {context_id}
        frontier = [context_id]
        while frontier:
            current = frontier.pop()
            for nxt in self.neighbors(current):
                # Never traverse into another Context node (isolation).
                if self.nodes[nxt]["kind"] == "context" and nxt != context_id:
                    continue
                if nxt not in keep:
                    keep.add(nxt)
                    frontier.append(nxt)
        sub = GraphStore()
        for nid in keep:
            node = self.nodes[nid]
            sub.add_node(nid, node["kind"], node["label"], **node.get("meta", {}))
        for edge in self.edges:
            if edge["source"] in keep and edge["target"] in keep:
                # Drop edges that would attach a foreign context.
                if (
                    self.nodes[edge["target"]]["kind"] == "context"
                    and edge["target"] != context_id
                ):
                    continue
                sub.edges.append(dict(edge))
        return sub

    def remove_context_subgraph(self, context_id: str) -> None:
        """Drop context-owned edges/nodes that are not shared assets (KP/DP)."""
        owned_kinds = {"intent", "binding", "formula", "term"}
        to_drop = {context_id}
        for edge in list(self.edges):
            if edge["source"] == context_id:
                target = edge["target"]
                kind = self.nodes.get(target, {}).get("kind")
                if kind in owned_kinds:
                    to_drop.add(target)
        self.edges = [
            e for e in self.edges if e["source"] not in to_drop and e["target"] not in to_drop
        ]
        for nid in to_drop:
            self.nodes.pop(nid, None)

    def to_view(self, context_id: str) -> dict[str, Any]:
        sub = self.subgraph_for_context(context_id)
        return {
            "context_id": context_id,
            "nodes": [
                {
                    "id": n["id"],
                    "kind": n["kind"],
                    "label": n["label"],
                    "meta": {k: str(v) for k, v in (n.get("meta") or {}).items()},
                }
                for n in sub.nodes.values()
            ],
            "edges": list(sub.edges),
        }

    def save(self, path: Path | None = None) -> Path:
        target = path or self.path
        if target is None:
            raise ValueError("No path configured for graph persistence")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"nodes": self.nodes, "edges": self.edges}
        target.write_text(json.dumps(payload, indent=2, sort_keys=True))
        self.path = target
        return target

    @classmethod
    def load(cls, path: Path) -> GraphStore:
        if not path.exists():
            store = cls(path=path)
            store.save()
            return store
        payload = json.loads(path.read_text())
        return cls(nodes=payload.get("nodes", {}), edges=payload.get("edges", []), path=path)

    def upsert_shared_asset(self, node_id: str, kind: str, label: str, **meta: Any) -> None:
        """KP/DP nodes are shared references — create once, reuse across contexts."""
        if self.has_node(node_id):
            self.nodes[node_id]["label"] = label
            self.nodes[node_id]["meta"].update(meta)
        else:
            self.add_node(node_id, kind, label, **meta)


def rebuild_context_edges(
    store: GraphStore,
    context_id: str,
    intents: Iterable[dict[str, Any]],
    kp_refs: Iterable[dict[str, str]],
    dp_refs: Iterable[dict[str, str]],
    bindings: Iterable[dict[str, Any]],
    formulas: Iterable[dict[str, Any]],
) -> None:
    """Re-materialize edges for one context from its definition document."""
    store.remove_context_subgraph(context_id)
    # Context node itself may have been removed — re-add from caller if needed.
    if not store.has_node(context_id):
        store.add_node(context_id, "context", context_id)

    for kp in kp_refs:
        store.upsert_shared_asset(kp["id"], "kp", kp["id"], version=kp.get("version", "1.0.0"))
        store.add_edge(context_id, kp["id"], "USES_KP")

    for dp in dp_refs:
        store.upsert_shared_asset(dp["id"], "dp", dp["id"], version=dp.get("version", "1.0.0"))
        store.add_edge(context_id, dp["id"], "USES_DP")

    for intent in intents:
        iid = intent["id"]
        store.add_node(iid, "intent", intent.get("name", iid))
        store.add_edge(context_id, iid, "HAS_INTENT")

    for formula in formulas:
        fid = formula["id"]
        store.add_node(
            fid,
            "formula",
            formula.get("name", fid),
            expression=formula.get("expression", ""),
        )
        store.add_edge(context_id, fid, "HAS_FORMULA")

    for binding in bindings:
        bid = binding["id"]
        store.add_node(
            bid,
            "binding",
            binding.get("term", bid),
            binding_type=binding.get("binding_type", "direct"),
            confidence=binding.get("confidence", "medium"),
        )
        store.add_edge(context_id, bid, "HAS_BINDING")
        intent_id = binding.get("intent_id")
        if intent_id and store.has_node(intent_id):
            store.add_edge(bid, intent_id, "FOR_INTENT")
        term = binding.get("term")
        if term:
            term_id = f"TERM::{context_id}::{term}"
            store.add_node(term_id, "term", term)
            store.add_edge(bid, term_id, "USES_TERM")
        kp_id = binding.get("kp_id")
        if kp_id and store.has_node(kp_id):
            store.add_edge(bid, kp_id, "FROM_KP")
        dp_id = binding.get("dp_id")
        if dp_id and store.has_node(dp_id):
            store.add_edge(bid, dp_id, "USES_DP")
            for attr in binding.get("attributes") or []:
                attr_id = f"ATTR::{dp_id}::{attr}"
                store.upsert_shared_asset(attr_id, "attribute", attr, dp_id=dp_id)
                store.add_edge(bid, attr_id, "USES_ATTRIBUTE")
        formula_id = binding.get("formula_id")
        if formula_id and store.has_node(formula_id):
            store.add_edge(bid, formula_id, "HAS_FORMULA")
