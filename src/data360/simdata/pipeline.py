"""End-to-end simdata generation pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from data360.simdata.constants import PROFILES, default_data_root
from data360.simdata.documents import generate_documents
from data360.simdata.generators import generate_sources
from data360.simdata.ground_truth import write_ground_truth
from data360.simdata.manifest import build_manifest, write_manifest


def generate_all(
    data_root: Path | None = None,
    *,
    profile: str = "smoke",
    sources: bool = True,
    documents: bool = True,
    ground_truth: bool = True,
) -> dict[str, Any]:
    """Generate simulated sources, policy docs, ground truth, and manifest."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile {profile!r}; expected one of {sorted(PROFILES)}")
    root = Path(data_root) if data_root is not None else default_data_root()
    root.mkdir(parents=True, exist_ok=True)
    sizes = dict(PROFILES[profile])

    files_by_system: dict[str, list[str]] = {}
    document_files: list[str] = []
    gt_file = ""

    if sources:
        files_by_system = generate_sources(root, profile=profile, sizes=sizes)
    if documents:
        document_files = generate_documents(root)
    if ground_truth:
        gt_file = write_ground_truth(root)

    manifest = build_manifest(
        profile=profile,
        sizes=sizes,
        files_by_system=files_by_system,
        document_files=document_files,
        ground_truth_file=gt_file,
    )
    manifest_path = write_manifest(root, manifest)

    return {
        "data_root": str(root),
        "profile": profile,
        "sizes": sizes,
        "manifest": manifest_path,
        "systems": {k: len(v) for k, v in files_by_system.items()},
        "documents": len(document_files),
        "ground_truth": gt_file,
        "defect_count": manifest["defect_count"],
    }
