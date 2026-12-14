"""Per-KP independent YAML packaging (no monolithic KP JSON at runtime)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import structlog
import yaml
from pydantic import ValidationError

from data360.domain.knowledge import KnowledgeProduct
from data360.knowledge.paths import PACKAGE_SEED_DIR, kps_dir, versions_dir

log = structlog.get_logger(__name__)


def _kp_path(kp_id: str, root: Path | None = None) -> Path:
    base = root or kps_dir()
    return base / f"{kp_id}.yaml"


def dump_kp(kp: KnowledgeProduct) -> str:
    payload = kp.model_dump(mode="json")
    return yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)


def load_kp_file(path: Path) -> KnowledgeProduct:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid KP YAML (expected mapping): {path}")
    return KnowledgeProduct.model_validate(raw)


def save_kp(kp: KnowledgeProduct, *, archive_version: bool = True) -> Path:
    path = _kp_path(kp.id)
    if archive_version and path.exists():
        try:
            existing = load_kp_file(path)
            archive = versions_dir() / f"{kp.id}__v{existing.version.replace('.', '_')}.yaml"
            if not archive.exists():
                shutil.copy2(path, archive)
        except (OSError, ValidationError, ValueError) as exc:
            log.warning("kp_archive_failed", kp_id=kp.id, error=str(exc))
    path.write_text(dump_kp(kp), encoding="utf-8")
    return path


def get_kp(kp_id: str) -> KnowledgeProduct | None:
    path = _kp_path(kp_id)
    if not path.exists():
        return None
    return load_kp_file(path)


def list_kp_ids() -> list[str]:
    return sorted(p.stem for p in kps_dir().glob("KP-*.yaml"))


def list_kps() -> list[KnowledgeProduct]:
    products: list[KnowledgeProduct] = []
    for kp_id in list_kp_ids():
        try:
            kp = get_kp(kp_id)
            if kp is not None:
                products.append(kp)
        except (ValidationError, ValueError, OSError) as exc:
            log.warning("kp_load_failed", kp_id=kp_id, error=str(exc))
    return products


def delete_kp(kp_id: str) -> bool:
    path = _kp_path(kp_id)
    if not path.exists():
        return False
    path.unlink()
    return True


def materialize_seed_kps(*, force: bool = False) -> list[str]:
    """Copy packaged seed YAMLs into data/kps/ (idempotent)."""
    written: list[str] = []
    if not PACKAGE_SEED_DIR.exists():
        return written
    kps_dir().mkdir(parents=True, exist_ok=True)
    for path in sorted(PACKAGE_SEED_DIR.glob("KP-*.yaml")):
        dest = _kp_path(path.stem)
        if dest.exists() and not force:
            continue
        shutil.copy2(path, dest)
        written.append(path.stem)
        log.info("kp_seed_materialized", kp_id=path.stem, path=str(dest))
    seed_versions = PACKAGE_SEED_DIR / "versions"
    if seed_versions.exists():
        versions_dir().mkdir(parents=True, exist_ok=True)
        for path in sorted(seed_versions.glob("*.yaml")):
            dest = versions_dir() / path.name
            if dest.exists() and not force:
                continue
            shutil.copy2(path, dest)
    return written


def load_version(kp_id: str, version: str) -> KnowledgeProduct | None:
    name = f"{kp_id}__v{version.replace('.', '_')}.yaml"
    archive = versions_dir() / name
    if archive.exists():
        return load_kp_file(archive)
    seed_archive = PACKAGE_SEED_DIR / "versions" / name
    if seed_archive.exists():
        return load_kp_file(seed_archive)
    # Fall back to current if versions match
    current = get_kp(kp_id)
    if current and current.version == version:
        return current
    return None


def list_versions(kp_id: str) -> list[dict[str, Any]]:
    versions: list[dict[str, Any]] = []
    for path in sorted(versions_dir().glob(f"{kp_id}__v*.yaml")):
        try:
            kp = load_kp_file(path)
            versions.append({"version": kp.version, "status": kp.status, "path": path.name})
        except (ValidationError, ValueError, OSError):
            continue
    current = get_kp(kp_id)
    if current:
        versions.append(
            {
                "version": current.version,
                "status": current.status,
                "path": f"{kp_id}.yaml",
                "current": True,
            }
        )
    return versions
