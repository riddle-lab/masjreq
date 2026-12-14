"""Counterparty universe: golden demo names plus synthetic fillers."""

from __future__ import annotations

from dataclasses import dataclass

from data360.simdata.constants import GOLDEN, SEED
from data360.simdata.rng import make_rng, pick

# Fictional Mashreq-flavoured names (not real bank legal names).
BANK_STEMS = (
    "Gulf Horizon",
    "Emirates Pearl",
    "Desert Falcon",
    "Marina Capital",
    "Oasis Interbank",
    "Crescent Markets",
    "Al Noor Treasury",
    "Barakah Funding",
    "Sahara Liquidity",
    "Indigo Gulf Bank",
    "Pearl Harbour FI",  # intentional odd name for demo uniqueness
    "Zayed Trade House",
    "Fujairah Markets",
    "Ras Al Khaimah FI",
    "Dibba Clearing",
)

CORP_STEMS = (
    "ACME Trading LLC",
    "Falcon Logistics PJSC",
    "Sunrise Energy FZE",
    "Palm Retail Group",
    "Nexus Construction LLC",
    "Amber Food Holdings",
    "Cedar Telecom FZCO",
    "Atlas Shipping LLC",
)


@dataclass(frozen=True, slots=True)
class Counterparty:
    golden_id: str
    legal_name: str
    role: str  # bank | corp | retail
    flexcube_id: str
    fmc_id: str
    mt5_id: str
    tradenet_id: str
    finiq_id: str
    rating_internal: str
    country: str = "AE"


def _hero_counterparties() -> list[Counterparty]:
    return [
        Counterparty(
            golden_id="CPTY-BANKX-001",
            legal_name="Bank X Interbank Dubai",
            role="bank",
            flexcube_id="CUST_8821",
            fmc_id="BNKX",
            mt5_id="BX_DXB",
            tradenet_id="BANKX",
            finiq_id="BANK_X",
            rating_internal="A",
        ),
        Counterparty(
            golden_id="CPTY-BANKY-002",
            legal_name="Bank Y Gulf Markets",
            role="bank",
            flexcube_id="CUST_9910",
            fmc_id="BNKY",
            mt5_id="BY_DXB",
            tradenet_id="BANK_Y",
            finiq_id="BANK_Y",
            rating_internal="A-",  # Flexcube stale; external feed BBB+
        ),
        Counterparty(
            golden_id="CPTY-CORP-ACME-010",
            legal_name="ACME Corporate LLC",
            role="corp",
            flexcube_id="CUST_4402",
            fmc_id="ACME",
            mt5_id="ACME_DXB",
            tradenet_id="ACME",
            finiq_id="ACME_LLC",
            rating_internal="BBB",
        ),
        Counterparty(
            golden_id="CUST-RET-5501",
            legal_name="Rania Al Maktoum (retail demo)",
            role="retail",
            flexcube_id="CUST_5501",
            fmc_id="RET5501",
            mt5_id="RET5501",
            tradenet_id="RET5501",
            finiq_id="RET5501",
            rating_internal="n/a",
        ),
    ]


def build_counterparties(count: int) -> list[Counterparty]:
    heroes = _hero_counterparties()
    if count <= len(heroes):
        return heroes[:count]
    rng = make_rng(SEED, "counterparties", count)
    ratings = ("AAA", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-", "BB+")
    out = list(heroes)
    used_flex: set[str] = {c.flexcube_id for c in heroes}
    i = 0
    while len(out) < count:
        i += 1
        role = "bank" if rng.random() < 0.55 else "corp"
        stem = pick(rng, BANK_STEMS if role == "bank" else CORP_STEMS)
        flex = f"CUST_{7000 + i}"
        while flex in used_flex:
            i += 1
            flex = f"CUST_{7000 + i}"
        used_flex.add(flex)
        code = f"SYN{i:04d}"
        out.append(
            Counterparty(
                golden_id=f"CPTY-SYN-{i:04d}",
                legal_name=f"{stem} {i}",
                role=role,
                flexcube_id=flex,
                fmc_id=code,
                mt5_id=f"{code}_DXB",
                tradenet_id=code,
                finiq_id=code,
                rating_internal=pick(rng, ratings),
            )
        )
    # Sanity: golden aliases still present
    for gid, aliases in GOLDEN.items():
        assert any(c.golden_id == gid for c in out), gid
        assert aliases
    return out


def by_golden(counterparties: list[Counterparty], golden_id: str) -> Counterparty:
    for cpty in counterparties:
        if cpty.golden_id == golden_id:
            return cpty
    raise KeyError(golden_id)
