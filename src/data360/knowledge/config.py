"""Domain-managed extraction prompt/config UI backing store (KP-02)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from data360.knowledge.paths import PACKAGE_CONFIG_DIR, config_runtime_dir

DOMAINS = ("Treasury", "Risk", "Credit", "Compliance")


class DomainExtractionConfig(BaseModel):
    domain: str
    version: str = "1.0.0"
    status: str = "approved"  # draft | approved | retired
    owner: str = ""
    taxonomy: list[str] = Field(default_factory=list)
    components_to_extract: list[str] = Field(
        default_factory=lambda: [
            "identity",
            "keywords",
            "entities",
            "rules",
            "thresholds",
            "exceptions",
            "decision_flow",
            "source_evidence",
        ]
    )
    boundary_guidance: str = ""
    prompt_template: str = ""
    notes: str = ""
    updated_at: str = ""
    updated_by: str = "system"
    history: list[dict[str, Any]] = Field(default_factory=list)


_DEFAULTS: dict[str, dict[str, Any]] = {
    "Treasury": {
        "owner": "Treasury Risk",
        "taxonomy": ["limits", "liquidity", "fx_pnl", "collateral"],
        "boundary_guidance": (
            "Keep counterparty limit headroom, CSA collateral, funding/liquidity placement, "
            "and FX daily PnL controls as separate cohesive KPs. Do not merge desk notes with "
            "enterprise Board policy into one KP — flag conflicts instead."
        ),
        "prompt_template": (
            "[SIMULATED DOMAIN PROMPT — Treasury]\n"
            "Extract cohesive multi-rule Knowledge Products for treasury policies. "
            "Capture decision matrix (approve/refer/block), utilization thresholds, "
            "exceptions for temporary excess, derived terms (Available Headroom), "
            "and source page/section evidence. Never invent rules absent from the document."
        ),
    },
    "Risk": {
        "owner": "Market Risk",
        "taxonomy": ["exposure", "methodology", "monitoring"],
        "boundary_guidance": (
            "Separate exposure methodology (MTM/PFE) from limit decisioning. "
            "Methodology KPs describe calculation; limit KPs describe decisions."
        ),
        "prompt_template": (
            "[SIMULATED DOMAIN PROMPT — Risk]\n"
            "Extract exposure methodology knowledge: MTM sources, PFE factors, "
            "currency conversion, de-duplication rules, and monitoring ownership."
        ),
    },
    "Credit": {
        "owner": "Credit Risk",
        "taxonomy": ["underwriting", "product", "thresholds"],
        "boundary_guidance": (
            "Personal loan underwriting is one KP; fraud rules are a separate Compliance/Credit KP. "
            "Ignore outdated marketing flyers for authoritative thresholds."
        ),
        "prompt_template": (
            "[SIMULATED DOMAIN PROMPT — Credit]\n"
            "Extract credit decision rules, DTI and bureau thresholds, product eligibility, "
            "and manual-review exceptions with source evidence."
        ),
    },
    "Compliance": {
        "owner": "Financial Crime",
        "taxonomy": ["fraud", "conduct", "regulatory"],
        "boundary_guidance": (
            "Fraud velocity and bureau-inquiry rules stay independent from underwriting KPs."
        ),
        "prompt_template": (
            "[SIMULATED DOMAIN PROMPT — Compliance]\n"
            "Extract fraud hard stops, soft flags, and escalation paths. Preserve severity language."
        ),
    },
}


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _config_path(domain: str) -> Path:
    return config_runtime_dir() / f"{domain.lower()}.yaml"


def ensure_default_configs(*, force: bool = False) -> list[str]:
    written: list[str] = []
    config_runtime_dir().mkdir(parents=True, exist_ok=True)
    # Prefer packaged seed if present
    if PACKAGE_CONFIG_DIR.exists():
        for path in PACKAGE_CONFIG_DIR.glob("*.yaml"):
            dest = config_runtime_dir() / path.name
            if dest.exists() and not force:
                continue
            dest.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            written.append(path.stem)
    for domain, meta in _DEFAULTS.items():
        path = _config_path(domain)
        if path.exists() and not force:
            continue
        cfg = DomainExtractionConfig(
            domain=domain,
            owner=meta["owner"],
            taxonomy=list(meta["taxonomy"]),
            boundary_guidance=meta["boundary_guidance"],
            prompt_template=meta["prompt_template"],
            updated_at=_utc_now(),
            notes="Domain-managed extraction config (simulated prompt; no external LLM required).",
        )
        path.write_text(
            yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False),
            encoding="utf-8",
        )
        written.append(domain.lower())
    return written


def list_configs() -> list[DomainExtractionConfig]:
    ensure_default_configs()
    configs: list[DomainExtractionConfig] = []
    for domain in DOMAINS:
        path = _config_path(domain)
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        configs.append(DomainExtractionConfig.model_validate(raw))
    return configs


def get_config(domain: str) -> DomainExtractionConfig:
    ensure_default_configs()
    path = _config_path(domain)
    if not path.exists():
        raise KeyError(f"Unknown domain config: {domain}")
    return DomainExtractionConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def update_config(
    domain: str,
    *,
    updates: dict[str, Any],
    actor: str = "governance_lead",
    bump_version: bool = True,
) -> DomainExtractionConfig:
    cfg = get_config(domain)
    previous = cfg.model_dump(mode="json")
    data = cfg.model_dump(mode="json")
    allowed = {
        "taxonomy",
        "components_to_extract",
        "boundary_guidance",
        "prompt_template",
        "notes",
        "owner",
        "status",
    }
    for key, value in updates.items():
        if key in allowed:
            data[key] = value
    if bump_version:
        parts = data["version"].split(".")
        try:
            parts = [str(int(parts[0])), str(int(parts[1]) + 1), "0"]
            data["version"] = ".".join(parts)
        except (ValueError, IndexError):
            data["version"] = f"{data['version']}.1"
    data["updated_at"] = _utc_now()
    data["updated_by"] = actor
    history = list(data.get("history") or [])
    history.append(
        {
            "ts": data["updated_at"],
            "actor": actor,
            "from_version": previous.get("version"),
            "to_version": data["version"],
            "changes": {k: updates[k] for k in updates if k in allowed},
        }
    )
    data["history"] = history[-20:]
    updated = DomainExtractionConfig.model_validate(data)
    _config_path(domain).write_text(
        yaml.safe_dump(updated.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    return updated


def active_config_version(domain: str | None = None) -> str:
    if domain:
        return get_config(domain).version
    # Composite stamp across domains for repeatability keys
    versions = [get_config(d).version for d in DOMAINS]
    return "cfg-" + "-".join(versions)


def config_public_payload() -> dict[str, Any]:
    ensure_default_configs()
    return {
        "domains": [c.model_dump(mode="json") for c in list_configs()],
        "note": (
            "Prompt templates are domain-owned and versioned. "
            "Config changes never silently modify already-approved KPs."
        ),
    }


def export_json() -> str:
    return json.dumps(config_public_payload(), indent=2)
