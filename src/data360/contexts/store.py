"""Context definition persistence (YAML docs + embedded graph)."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

import yaml

from data360.config.settings import get_settings
from data360.contexts.formulas import enrich_formula
from data360.contexts.graph import GraphStore, rebuild_context_edges
from data360.contexts.validation import validate_context
from data360.domain.contexts import (
    AssetRef,
    Binding,
    Context,
    Formula,
    Intent,
    ValidationResult,
)

_LOCK = Lock()
_STORE: ContextStore | None = None


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _bump_version(version: str) -> str:
    parts = version.split(".")
    try:
        parts[-1] = str(int(parts[-1]) + 1)
        return ".".join(parts)
    except ValueError:
        return f"{version}.1"


class ContextStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "versions").mkdir(exist_ok=True)
        (self.root / "audit").mkdir(exist_ok=True)
        self.graph = GraphStore.load(self.root / "graph.json")
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        if any(self.root.glob("CTX-*.yaml")):
            return
        from data360.contexts.seed_contexts import seed_demo_contexts

        seed_demo_contexts(self)

    def _path(self, ctx_id: str) -> Path:
        return self.root / f"{ctx_id}.yaml"

    def list_contexts(self) -> list[Context]:
        items: list[Context] = []
        for path in sorted(self.root.glob("CTX-*.yaml")):
            items.append(Context.model_validate(yaml.safe_load(path.read_text())))
        return items

    def get(self, ctx_id: str) -> Context | None:
        path = self._path(ctx_id)
        if not path.exists():
            return None
        return Context.model_validate(yaml.safe_load(path.read_text()))

    def save(self, ctx: Context, *, sync_graph: bool = True) -> Context:
        path = self._path(ctx.id)
        path.write_text(
            yaml.safe_dump(ctx.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
        )
        if sync_graph:
            if not self.graph.has_node(ctx.id):
                self.graph.add_node(
                    ctx.id, "context", ctx.name, status=ctx.status, version=ctx.version
                )
            else:
                self.graph.nodes[ctx.id]["label"] = ctx.name
                self.graph.nodes[ctx.id]["meta"]["status"] = ctx.status
                self.graph.nodes[ctx.id]["meta"]["version"] = ctx.version
            rebuild_context_edges(
                self.graph,
                ctx.id,
                intents=[i.model_dump() for i in ctx.intents],
                kp_refs=[r.model_dump() for r in ctx.kp_refs],
                dp_refs=[r.model_dump() for r in ctx.dp_refs],
                bindings=[b.model_dump() for b in ctx.bindings],
                formulas=[f.model_dump() for f in ctx.formulas],
            )
            self.graph.save()
        return ctx

    def create(self, payload: dict[str, Any]) -> Context:
        ctx_id = payload.get("id") or f"CTX-CUSTOM-{_utc_now().replace(':', '').replace('-', '')}"
        if self.get(ctx_id):
            raise ValueError(f"Context already exists: {ctx_id}")
        ctx = Context(
            id=ctx_id,
            name=payload.get("name") or ctx_id,
            business_unit=payload.get("business_unit", "Treasury"),
            domain=payload.get("domain", "treasury"),
            sub_domain=payload.get("sub_domain", ""),
            description=payload.get("description", ""),
            purpose=payload.get("purpose", ""),
            owner=payload.get("owner", ""),
            steward=payload.get("steward", ""),
            authorized_groups=payload.get("authorized_groups") or ["treasury", "business"],
            members=payload.get("members") or [],
            effective_date=payload.get("effective_date") or _utc_now()[:10],
            review_cadence=payload.get("review_cadence", "12_months"),
            status="draft",
            version=payload.get("version", "0.1.0"),
            use_case_id=payload.get("use_case_id"),
        )
        return self.save(ctx)

    def update(self, ctx_id: str, patch: dict[str, Any]) -> Context:
        ctx = self.get(ctx_id)
        if ctx is None:
            raise KeyError(ctx_id)
        if ctx.status == "published":
            raise ValueError("Published contexts are immutable; create a new draft version")
        if ctx.status == "deprecated":
            raise ValueError("Deprecated contexts cannot be edited")
        data = ctx.model_dump()
        for key, value in patch.items():
            if key in {"id", "version"}:
                continue
            if key in data:
                data[key] = value
        updated = Context.model_validate(data)
        return self.save(updated)

    def add_intent(self, ctx_id: str, intent: Intent) -> Context:
        ctx = self._mutable(ctx_id)
        if any(i.id == intent.id for i in ctx.intents):
            raise ValueError(f"Intent already exists: {intent.id}")
        ctx.intents.append(intent)
        return self.save(ctx)

    def add_binding(self, ctx_id: str, binding: Binding) -> Context:
        ctx = self._mutable(ctx_id)
        if any(b.id == binding.id for b in ctx.bindings):
            raise ValueError(f"Binding already exists: {binding.id}")
        ctx.bindings.append(binding)
        # Ensure KP/DP refs exist
        if binding.kp_id and not any(r.id == binding.kp_id for r in ctx.kp_refs):
            ctx.kp_refs.append(AssetRef(id=binding.kp_id, version="1.0.0"))
        if binding.dp_id and not any(r.id == binding.dp_id for r in ctx.dp_refs):
            ctx.dp_refs.append(AssetRef(id=binding.dp_id, version="1.0.0"))
        return self.save(ctx)

    def add_formula(self, ctx_id: str, formula: Formula) -> Context:
        ctx = self._mutable(ctx_id)
        if any(f.id == formula.id for f in ctx.formulas):
            raise ValueError(f"Formula already exists: {formula.id}")
        enriched = enrich_formula(formula)
        ctx.formulas.append(enriched)
        return self.save(ctx)

    def set_refs(
        self,
        ctx_id: str,
        *,
        kp_refs: list[AssetRef] | None = None,
        dp_refs: list[AssetRef] | None = None,
    ) -> Context:
        ctx = self._mutable(ctx_id)
        if kp_refs is not None:
            ctx.kp_refs = kp_refs
        if dp_refs is not None:
            ctx.dp_refs = dp_refs
        return self.save(ctx)

    def validate(self, ctx_id: str) -> ValidationResult:
        ctx = self.get(ctx_id)
        if ctx is None:
            raise KeyError(ctx_id)
        return validate_context(ctx)

    def publish(self, ctx_id: str) -> Context:
        ctx = self._mutable(ctx_id)
        result = validate_context(ctx)
        if not result.ok:
            raise ValueError("; ".join(result.errors))
        version = ctx.version
        if ctx.version == "0.1.0" and ctx.status == "draft":
            version = _bump_version(ctx.version)
        if ctx.status in {"draft", "in_review", "review_required"}:
            version = _bump_version(ctx.version)
        published = ctx.model_copy(
            update={"status": "published", "version": version, "impact_flag": None}
        )
        # Snapshot immutable version
        snap = self.root / "versions" / f"{ctx.id}_v{published.version}.yaml"
        snap.write_text(
            yaml.safe_dump(published.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
        )
        self._audit(
            {
                "action": "publish",
                "context_id": ctx.id,
                "version": published.version,
                "ts": _utc_now(),
            }
        )
        return self.save(published)

    def flag_impact_from_asset(self, asset_id: str, new_version: str) -> list[str]:
        """When a KP/DP version changes, flag impacted published contexts REVIEW REQUIRED."""
        impacted: list[str] = []
        for ctx in self.list_contexts():
            refs = list(ctx.kp_refs) + list(ctx.dp_refs)
            hit = next((r for r in refs if r.id == asset_id), None)
            if not hit:
                continue
            if hit.version == new_version:
                continue
            if ctx.status == "published":
                updated = ctx.model_copy(
                    update={
                        "status": "review_required",
                        "impact_flag": f"REVIEW REQUIRED: {asset_id} moved to {new_version}",
                    }
                )
                self.save(updated)
                impacted.append(ctx.id)
                self._audit(
                    {
                        "action": "impact_flag",
                        "context_id": ctx.id,
                        "asset_id": asset_id,
                        "new_version": new_version,
                        "ts": _utc_now(),
                    }
                )
        return impacted

    def graph_view(self, ctx_id: str) -> dict[str, Any]:
        if self.get(ctx_id) is None:
            raise KeyError(ctx_id)
        return self.graph.to_view(ctx_id)

    def _mutable(self, ctx_id: str) -> Context:
        ctx = self.get(ctx_id)
        if ctx is None:
            raise KeyError(ctx_id)
        if ctx.status == "published":
            raise ValueError("Published contexts are immutable")
        return ctx

    def _audit(self, event: dict[str, Any]) -> None:
        path = self.root / "audit" / "events.jsonl"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event) + "\n")

    def reset_for_tests(self) -> None:
        """Wipe and reseed — test helper only."""
        if self.root.exists():
            shutil.rmtree(self.root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "versions").mkdir(exist_ok=True)
        (self.root / "audit").mkdir(exist_ok=True)
        self.graph = GraphStore(path=self.root / "graph.json")
        self.graph.save()
        from data360.contexts.seed_contexts import seed_demo_contexts

        seed_demo_contexts(self)


def get_context_store() -> ContextStore:
    global _STORE
    with _LOCK:
        if _STORE is None:
            root = Path(get_settings().data_root) / "contexts"
            _STORE = ContextStore(root)
        return _STORE


def reset_context_store_for_tests(tmp_root: Path) -> ContextStore:
    global _STORE
    with _LOCK:
        _STORE = ContextStore(tmp_root)
        _STORE.reset_for_tests()
        return _STORE
