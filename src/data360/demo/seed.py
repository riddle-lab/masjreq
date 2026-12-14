"""Idempotent demo seed (foundation marker + workstream hooks)."""

from pathlib import Path

from data360.config.settings import get_settings


def seed() -> Path:
    settings = get_settings()
    root = Path(settings.data_root)
    root.mkdir(parents=True, exist_ok=True)
    marker = root / ".demo_seeded"
    marker.write_text(f"seed={settings.demo_seed}\nas_of={settings.demo_as_of}\n")

    # Workstream D: ensure context graph + four published demo contexts exist.
    try:
        from data360.contexts.store import get_context_store

        store = get_context_store()
        marker.write_text(
            marker.read_text()
            + f"contexts={len(store.list_contexts())}\n"
        )
    except Exception as exc:
        marker.write_text(marker.read_text() + f"contexts_error={exc}\n")

    return marker


def main() -> None:
    path = seed()
    print(f"Demo seed marker written: {path}")


if __name__ == "__main__":
    main()
