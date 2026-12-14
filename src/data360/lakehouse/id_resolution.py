"""Cross-system counterparty / customer ID resolution to golden copy."""

from __future__ import annotations

from data360.domain.ids import GOLDEN_COUNTERPARTIES

# Invert alias map once.
_ALIAS_TO_GOLDEN: dict[str, str] = {}
for golden, aliases in GOLDEN_COUNTERPARTIES.items():
    _ALIAS_TO_GOLDEN[golden] = golden
    for alias in aliases:
        _ALIAS_TO_GOLDEN[alias.upper()] = golden
        _ALIAS_TO_GOLDEN[alias] = golden


def resolve_counterparty_id(raw: str | None) -> str | None:
    if raw is None:
        return None
    key = str(raw).strip()
    if not key:
        return None
    if key in _ALIAS_TO_GOLDEN:
        return _ALIAS_TO_GOLDEN[key]
    upper = key.upper()
    if upper in _ALIAS_TO_GOLDEN:
        return _ALIAS_TO_GOLDEN[upper]
    return None


def alias_map() -> dict[str, str]:
    return dict(_ALIAS_TO_GOLDEN)


DISPLAY_NAMES: dict[str, str] = {
    "CPTY-BANKX-001": "Bank X (DIFC)",
    "CPTY-BANKY-002": "Bank Y PJSC",
    "CPTY-CORP-ACME-010": "ACME Trading LLC",
    "CUST-RET-5501": "Retail customer 5501",
}
