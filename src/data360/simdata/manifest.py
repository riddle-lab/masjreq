"""Build MANIFEST.json describing every source file and injected defects."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from data360.simdata.constants import AS_OF, SEED, SYSTEMS
from data360.simdata.defects import DEFECTS, defects_as_dicts, defects_for_system
from data360.simdata.writers import write_json


def build_manifest(
    *,
    profile: str,
    sizes: dict[str, int],
    files_by_system: dict[str, list[str]],
    document_files: list[str],
    ground_truth_file: str,
) -> dict[str, Any]:
    systems_block = []
    for system in SYSTEMS:
        files = files_by_system.get(system, [])
        systems_block.append(
            {
                "id": system,
                "files": files,
                "injected_defect_ids": [d.id for d in defects_for_system(system)],
            }
        )

    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "as_of": AS_OF,
        "seed": SEED,
        "profile": profile,
        "sizes": sizes,
        "systems": systems_block,
        "documents": document_files,
        "ground_truth": ground_truth_file,
        "defects": defects_as_dicts(),
        "defect_count": len(DEFECTS),
        "notes": (
            "Raw extracts are intentionally messy. Silver/Gold harmonization and DQ "
            "should resolve aliases to golden IDs and surface defect_ids listed here."
        ),
    }


def write_manifest(root: Path, manifest: dict[str, Any]) -> str:
    path = root / "sources" / "MANIFEST.json"
    write_json(path, manifest)
    return str(path.relative_to(root)).replace("\\", "/")
