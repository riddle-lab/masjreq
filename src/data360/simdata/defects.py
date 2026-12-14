"""Catalog of injected data-quality defects for the source manifest."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Defect:
    id: str
    system: str
    category: str
    description: str
    affected_entities: tuple[str, ...]
    expected_dq_signal: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Stable defect IDs so DQ demos and tests can assert by id.
DEFECTS: tuple[Defect, ...] = (
    Defect(
        id="DEF-ID-MISMATCH-BANKX",
        system="multi",
        category="customer_id_mismatch",
        description=(
            "Bank X appears as CUST_8821 (Flexcube), BX_DXB (MetaTrader5), "
            "and BNKX (FinMechanics FMC) without a shared golden key in raw feeds."
        ),
        affected_entities=("CPTY-BANKX-001", "CUST_8821", "BX_DXB", "BNKX"),
        expected_dq_signal="unresolved_party_aliases",
    ),
    Defect(
        id="DEF-DUP-FXSWAP-BANKX",
        system="finmechanics_fmc|metatrader5",
        category="duplicate_booking",
        description=(
            "Same economic USD/AED FX swap booked twice: FMC trade FMC-FXS-88021 "
            "and MT5 ticket MT5-991002 with different trade IDs."
        ),
        affected_entities=("FMC-FXS-88021", "MT5-991002", "CPTY-BANKX-001"),
        expected_dq_signal="duplicate_economic_trade",
    ),
    Defect(
        id="DEF-CSA-MISSING-THRESHOLD",
        system="collateral_csa",
        category="missing_collateral_csa",
        description="CSA schedule row for Bank X has null Independent Amount / threshold.",
        affected_entities=("CSA-BNKX-001", "CPTY-BANKX-001"),
        expected_dq_signal="null_csa_threshold",
    ),
    Defect(
        id="DEF-RATING-STALE-DRIFT",
        system="external_signals|flexcube",
        category="stale_rating_drift",
        description=(
            "External watchlist shows Bank Y downgraded to BBB+ while Flexcube "
            "customer master still holds A-."
        ),
        affected_entities=("CPTY-BANKY-002", "CUST_9910"),
        expected_dq_signal="rating_source_conflict",
    ),
    Defect(
        id="DEF-NULL-FIELDS",
        system="multi",
        category="nulls",
        description="Sparse nulls on maturity, MTM, employment_status, HQLA encumbrance flag.",
        affected_entities=("various",),
        expected_dq_signal="required_field_null",
    ),
    Defect(
        id="DEF-TZ-DATE-DRIFT",
        system="multi",
        category="timezone_date_format_drift",
        description=(
            "Trade timestamps mix UTC Z, Asia/Dubai offset, and DD/MM/YYYY vs YYYY-MM-DD."
        ),
        affected_entities=("tradenet", "metatrader5", "finmechanics_fmc"),
        expected_dq_signal="timestamp_parse_ambiguity",
    ),
    Defect(
        id="DEF-CCY-CODE-DRIFT",
        system="multi",
        category="currency_code_inconsistency",
        description="Currency codes alternate USD/US$/usd and AED/DH/aed across systems.",
        affected_entities=("USD", "AED"),
        expected_dq_signal="currency_code_normalize",
    ),
    Defect(
        id="DEF-LATE-EOD-MTM",
        system="finmechanics_fmc",
        category="late_arriving_eod",
        description="EOD MTM file for as-of-1 arrives after cut-off with valuation_status=LATE.",
        affected_entities=("FMC-EOD-LATE",),
        expected_dq_signal="late_eod_file",
    ),
    Defect(
        id="DEF-ORPHAN-TRADE",
        system="tradenet",
        category="orphan_trades",
        description="TradeNet ticket TN-ORPHAN-77 references counterparty CUST_MISSING_00.",
        affected_entities=("TN-ORPHAN-77", "CUST_MISSING_00"),
        expected_dq_signal="orphan_counterparty_ref",
    ),
    Defect(
        id="DEF-LIMIT-MASTER-GAP",
        system="flexcube",
        category="limit_master_gaps",
        description=(
            "ELCM limit rows use tenor buckets 0-1Y/1-5Y while desk books ON/1W/1M; "
            "ACME corporate has no FX_SWAP limit row."
        ),
        affected_entities=("CPTY-CORP-ACME-010", "ELCM"),
        expected_dq_signal="limit_product_tenor_gap",
    ),
    Defect(
        id="DEF-NOSTRO-GL-MISMATCH",
        system="flexcube|alm",
        category="cash_recon_break",
        description="AED nostro balance disagrees with Flexcube GL cash by ~1.25M AED.",
        affected_entities=("NOSTRO-AED-001", "GL-100100"),
        expected_dq_signal="nostro_gl_break",
    ),
    Defect(
        id="DEF-DOUBLE-COUNT-PNL",
        system="finmechanics_fmc|tradenet",
        category="parallel_system_double_count",
        description="FX spot booked in both FMC and TradeNet without cancel linkage.",
        affected_entities=("FMC-FXS-PNL-DUP", "TN-FXS-PNL-DUP"),
        expected_dq_signal="cross_system_double_count",
    ),
)


def defects_for_system(system: str) -> list[Defect]:
    out: list[Defect] = []
    for defect in DEFECTS:
        parts = defect.system.split("|")
        if defect.system == "multi" or system in parts:
            out.append(defect)
    return out


def defects_as_dicts() -> list[dict[str, Any]]:
    return [d.to_dict() for d in DEFECTS]
