"""Filesystem paths for KP packaging and uploaded documents."""

from __future__ import annotations

from pathlib import Path

from data360.config.settings import get_settings

PACKAGE_SEED_DIR = Path(__file__).resolve().parent / "seed"
PACKAGE_FIXTURE_DOCS = Path(__file__).resolve().parent / "fixtures" / "docs"
PACKAGE_CONFIG_DIR = Path(__file__).resolve().parent / "seed" / "config"


def data_root() -> Path:
    return Path(get_settings().data_root)


def kps_dir() -> Path:
    path = data_root() / "kps"
    path.mkdir(parents=True, exist_ok=True)
    return path


def documents_dir() -> Path:
    path = data_root() / "kps" / "documents"
    path.mkdir(parents=True, exist_ok=True)
    return path


def index_dir() -> Path:
    path = data_root() / "kps" / "_index"
    path.mkdir(parents=True, exist_ok=True)
    return path


def versions_dir() -> Path:
    path = data_root() / "kps" / "versions"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_runtime_dir() -> Path:
    path = data_root() / "kps" / "config"
    path.mkdir(parents=True, exist_ok=True)
    return path
