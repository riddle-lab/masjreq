"""Idempotent Data360 demo seed — sources → lakehouse → KP → contexts."""

from __future__ import annotations

from pathlib import Path

from data360.config.settings import get_settings


def _ensure_sources(root: Path) -> str:
    """Use committed WS-A fixtures; regenerate smoke profile only if missing."""
    manifest = root / "sources" / "MANIFEST.json"
    if manifest.exists():
        return "committed"
    from data360.simdata.pipeline import generate_all

    generate_all(data_root=root, profile="smoke")
    return "generated-smoke"


def _run_lakehouse() -> dict:
    from data360.lakehouse.runner import run_pipeline

    run = run_pipeline("all")
    return {
        "run_id": run.run_id,
        "status": run.status,
        "layers": list(run.layers),
    }


def _bootstrap_knowledge() -> dict:
    from data360.knowledge import store
    from data360.knowledge.config import ensure_default_configs
    from data360.knowledge.service import get_knowledge_service

    seeds = store.materialize_seed_kps(force=False)
    configs = ensure_default_configs()
    svc = get_knowledge_service()
    docs = svc.import_policy_docs()
    status = svc.status()
    return {
        "seeded_kps": seeds,
        "configs": configs,
        "imported_documents": docs,
        "status": status,
    }


def _bootstrap_contexts() -> dict:
    from data360.contexts.store import get_context_store

    store = get_context_store()
    contexts = store.list_contexts()
    published = [c.id for c in contexts if c.status in {"published", "review_required"}]
    # Re-publish any draft so demo chat can bind
    for ctx in contexts:
        if ctx.status == "draft":
            try:
                store.publish(ctx.id)
                published.append(ctx.id)
            except Exception:
                pass
    return {
        "count": len(contexts),
        "published": sorted(set(published)),
    }


def seed() -> Path:
    """Run the full demo bootstrap and write an idempotent marker file."""
    settings = get_settings()
    root = Path(settings.data_root)
    root.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        f"seed={settings.demo_seed}",
        f"as_of={settings.demo_as_of}",
    ]

    sources = _ensure_sources(root)
    lines.append(f"sources={sources}")

    try:
        lake = _run_lakehouse()
        lines.append(f"lakehouse={lake['status']}")
        lines.append(f"lakehouse_run_id={lake['run_id']}")
    except Exception as exc:
        lines.append(f"lakehouse_error={exc}")

    try:
        kp = _bootstrap_knowledge()
        lines.append(f"kps={kp['status'].get('kp_count', 0)}")
        lines.append(f"kps_approved={kp['status'].get('approved_count', 0)}")
        lines.append(f"docs={len(kp.get('imported_documents') or [])}")
    except Exception as exc:
        lines.append(f"knowledge_error={exc}")

    try:
        ctx = _bootstrap_contexts()
        lines.append(f"contexts={ctx['count']}")
        lines.append(f"contexts_published={','.join(ctx['published'])}")
    except Exception as exc:
        lines.append(f"contexts_error={exc}")

    marker = root / ".demo_seeded"
    marker.write_text("\n".join(lines) + "\n")
    return marker


def main() -> None:
    path = seed()
    print(f"Demo seed complete: {path}")
    print(path.read_text())


if __name__ == "__main__":
    main()
