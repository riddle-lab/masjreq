"""Read-only view of committed source MANIFEST defects (demo landscape)."""

from __future__ import annotations

import json
from typing import Any

from data360.lakehouse.paths import sources_root

# Map injected defect categories onto the four demo use cases for narration.
_CATEGORY_USE_CASE: dict[str, str] = {
    "customer_id_mismatch": "UC-CPTY-LIMIT",
    "duplicate_booking": "UC-CPTY-LIMIT",
    "missing_collateral_csa": "UC-CPTY-LIMIT",
    "stale_rating_drift": "UC-CPTY-LIMIT",
    "limit_master_gaps": "UC-CPTY-LIMIT",
    "orphan_trades": "UC-CPTY-LIMIT",
    "cash_recon_break": "UC-FUNDING-LIQUIDITY",
    "parallel_system_double_count": "UC-FX-DAILY-PNL",
    "nulls": "UC-CREDIT-DECISION",
    "timezone_date_format_drift": "UC-FX-DAILY-PNL",
    "currency_code_inconsistency": "UC-FX-DAILY-PNL",
    "late_arriving_eod": "UC-FX-DAILY-PNL",
}


def _normalize_category(raw: str) -> str:
    return raw.strip().lower().replace("-", "_").replace(" ", "_")


def load_source_landscape() -> dict[str, Any]:
    path = sources_root() / "MANIFEST.json"
    if not path.is_file():
        return {
            "as_of": None,
            "seed": None,
            "profile": None,
            "defect_count": 0,
            "systems": [],
            "defects": [],
            "manifest_path": str(path),
            "ready": False,
        }

    payload = json.loads(path.read_text(encoding="utf-8"))
    systems = [
        {
            "id": s.get("id"),
            "files": list(s.get("files") or []),
            "injected_defect_ids": list(s.get("injected_defect_ids") or []),
        }
        for s in payload.get("systems") or []
    ]
    defects: list[dict[str, Any]] = []
    for raw in payload.get("defects") or []:
        category = str(raw.get("category") or "")
        defects.append(
            {
                "id": raw.get("id"),
                "system": raw.get("system"),
                "category": category,
                "description": raw.get("description"),
                "affected_entities": list(raw.get("affected_entities") or []),
                "expected_dq_signal": raw.get("expected_dq_signal"),
                "use_case_id": _CATEGORY_USE_CASE.get(_normalize_category(category)),
            }
        )

    return {
        "as_of": payload.get("as_of"),
        "seed": payload.get("seed"),
        "profile": payload.get("profile"),
        "defect_count": int(payload.get("defect_count") or len(defects)),
        "systems": systems,
        "defects": defects,
        "manifest_path": str(path),
        "ready": True,
    }
