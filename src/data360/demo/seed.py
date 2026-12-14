"""Idempotent demo seed (foundation: writes marker only)."""

from pathlib import Path

from data360.config.settings import get_settings


def seed() -> Path:
    settings = get_settings()
    root = Path(settings.data_root)
    root.mkdir(parents=True, exist_ok=True)
    marker = root / ".demo_seeded"
    marker.write_text(f"seed={settings.demo_seed}\nas_of={settings.demo_as_of}\n")
    return marker


def main() -> None:
    path = seed()
    print(f"Demo seed marker written: {path}")


if __name__ == "__main__":
    main()
