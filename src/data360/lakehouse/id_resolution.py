"""Cross-system counterparty / customer ID resolution to golden copy."""

from __future__ import annotations

from functools import lru_cache

from data360.domain.ids import GOLDEN_COUNTERPARTIES


@lru_cache(maxsize=1)
def _alias_to_golden() -> dict[str, str]:
    mapping: dict[str, str] = {}
    # Contracts baseline.
    for golden, aliases in GOLDEN_COUNTERPARTIES.items():
        mapping[golden] = golden
        mapping[golden.upper()] = golden
        for alias in aliases:
            mapping[alias] = golden
            mapping[alias.upper()] = golden

    # Prefer richer WS-A counterparty universe when available.
    try:
        from data360.simdata.constants import GOLDEN as SIM_GOLDEN
        from data360.simdata.counterparties import build_counterparties

        for golden, aliases in SIM_GOLDEN.items():
            mapping[golden] = golden
            for alias in aliases:
                mapping[str(alias)] = golden
                mapping[str(alias).upper()] = golden
        for cpty in build_counterparties():
            mapping[cpty.golden_id] = cpty.golden_id
            for alias in (
                cpty.flexcube_id,
                cpty.fmc_id,
                cpty.mt5_id,
                cpty.tradenet_id,
                cpty.finiq_id,
                cpty.legal_name,
            ):
                if alias:
                    mapping[str(alias)] = cpty.golden_id
                    mapping[str(alias).upper()] = cpty.golden_id
    except Exception:
        # simdata optional at import time; contracts map still works
        pass
    return mapping


def resolve_counterparty_id(raw: str | None) -> str | None:
    if raw is None:
        return None
    key = str(raw).strip()
    if not key:
        return None
    table = _alias_to_golden()
    if key in table:
        return table[key]
    upper = key.upper()
    if upper in table:
        return table[upper]
    # Soft match: strip spaces / underscores
    compact = upper.replace(" ", "").replace("_", "")
    for alias, golden in table.items():
        if alias.upper().replace(" ", "").replace("_", "") == compact:
            return golden
    return None


def alias_map() -> dict[str, str]:
    return dict(_alias_to_golden())


DISPLAY_NAMES: dict[str, str] = {
    "CPTY-BANKX-001": "Bank X Interbank Dubai",
    "CPTY-BANKY-002": "Bank Y Gulf Markets",
    "CPTY-CORP-ACME-010": "ACME Corporate LLC",
    "CUST-RET-5501": "Retail customer 5501",
}
