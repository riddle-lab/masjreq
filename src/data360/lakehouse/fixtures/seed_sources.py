"""Fallback source fixtures used only when Workstream A data is absent.

Prefer committed ``data/sources/`` from WS-A (detected via ``MANIFEST.json``).
When that is present this module is a no-op unless ``force=True``.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from data360.domain.ids import DEMO_AS_OF, DEMO_SEED
from data360.lakehouse.paths import sources_root

AS_OF_DATE = DEMO_AS_OF[:10]


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _fallback_definitions() -> dict[str, list[tuple[str, object]]]:
    """Minimal WS-A-shaped paths so medallion stays runnable without A."""
    return {
        "flexcube": [
            (
                "customer_master.csv",
                [
                    {
                        "cust_id": "CUST_8821",
                        "legal_name": "Bank X Interbank Dubai",
                        "cust_type": "FI",
                        "country": "AE",
                        "rating": "A",
                        "cif_status": "ACTIVE",
                        "address": "PO Box 6703 Dubai",
                    },
                    {
                        "cust_id": "CUST_9910",
                        "legal_name": "Bank Y Gulf Markets",
                        "cust_type": "FI",
                        "country": "AE",
                        "rating": "A-",
                        "cif_status": "ACTIVE",
                        "address": "PO Box 6992 Dubai",
                    },
                    {
                        "cust_id": "CUST_4402",
                        "legal_name": "ACME Corporate LLC",
                        "cust_type": "CORP",
                        "country": "AE",
                        "rating": "BBB",
                        "cif_status": "ACTIVE",
                        "address": "Dubai",
                    },
                    {
                        "cust_id": "CUST_5501",
                        "legal_name": "Rania Al Maktoum",
                        "cust_type": "RETAIL",
                        "country": "AE",
                        "rating": "",
                        "cif_status": "ACTIVE",
                        "address": "Dubai",
                    },
                ],
            ),
            (
                "elcm_limits.csv",
                [
                    {
                        "limit_id": "ELCM-BNKX-FX",
                        "cust_id": "CUST_8821",
                        "product": "FX_DERIV",
                        "tenor_bucket": "0-1Y",
                        "limit_aed": "50000000.00",
                        "utilized_aed": "37500000.00",
                        "currency": "AED",
                        "effective_from": "2026-01-01",
                        "review_date": "2027-01-01",
                    }
                ],
            ),
            (
                "credit_applications.json",
                {
                    "applications": [
                        {
                            "app_id": "APP-5500",
                            "cust_id": "CUST_5501",
                            "product": "PERSONAL_LOAN",
                            "amount_requested": "250000",
                            "ccy": "AED",
                            "income_monthly": "18000",
                            "employment_status": "",
                            "dti_internal": "0.38",
                            "submitted_at": "2026-12-02",
                            "duplicate_of": "",
                        }
                    ]
                },
            ),
        ],
        "finmechanics_fmc": [
            (
                "deals.csv",
                [
                    {
                        "trade_id": "FMC-FXS-88021",
                        "product": "FX_SWAP",
                        "cpty_code": "BNKX",
                        "pair": "USD/AED",
                        "notional": "10000000",
                        "ccy": "USD",
                        "near_date": "2026-12-14",
                        "far_date": "2027-03-14",
                        "near_rate": "3.6725",
                        "far_rate": "3.6810",
                        "book": "FX_DESK_DXB",
                        "trade_ts": "2026-12-10T09:15:00Z",
                        "status": "LIVE",
                        "mtm_aed": "1850000.00",
                        "pfe_factor": "0.10",
                    }
                ],
            ),
        ],
        "metatrader5": [
            (
                "fx_trades.csv",
                [
                    {
                        "ticket": "MT5-991002",
                        "symbol": "USD AED",
                        "type": "swap",
                        "volume": "10.00",
                        "notional_usd": "10000000",
                        "price_open": "3.6725",
                        "price_close": "",
                        "counterparty": "BX_DXB",
                        "open_time": "10/12/2026 13:15",
                        "magic": "88021",
                        "comment": "far_leg=14/03/2027",
                        "pnl_unrealized": "503250.00",
                        "account": "DXB-FX-01",
                    }
                ],
            ),
        ],
        "tradenet": [
            (
                "trades.csv",
                [
                    {
                        "tn_trade_id": "TN-FXS-PNL-DUP",
                        "product": "FX_SPOT",
                        "cpty": "BANK_Y",
                        "ccy_pair": "USD AED",
                        "amount": "2500000",
                        "ccy": "US$",
                        "rate": "3.6730",
                        "value_date": "14-12-2026",
                        "booked_at": "2026-12-13T15:02:00+04:00",
                        "trader": "ahmed.k",
                        "status": "CONFIRMED",
                    }
                ],
            ),
        ],
        "collateral_csa": [
            (
                "csa_schedule.csv",
                [
                    {
                        "csa_id": "CSA-BNKX-001",
                        "cpty_ref": "BNKX",
                        "threshold_aed": "",
                        "independent_amount_aed": "",
                        "mta_aed": "500000.00",
                        "eligible_collateral": "CASH_AED|CASH_USD|UAE_GOVT",
                        "margin_held_aed": "5000000.00",
                        "valuation_agent": "PARTY_A",
                        "as_of": AS_OF_DATE,
                    }
                ],
            ),
        ],
        "alm": [
            (
                "nostro_balances.csv",
                [
                    {
                        "account": "NOSTRO-AED-001",
                        "ccy": "AED",
                        "balance": "126250000.00",
                        "bank": "Correspondent Gulf",
                        "as_of": AS_OF_DATE,
                    }
                ],
            ),
            (
                "hqla_holdings.json",
                {
                    "holdings": [
                        {
                            "asset_id": "HQLA-UAE-001",
                            "description": "UAE T-Bill",
                            "level": "L1",
                            "market_value_aed": "85000000.00",
                            "encumbered": "",
                            "as_of": AS_OF_DATE,
                        }
                    ]
                },
            ),
            (
                "maturity_ladder.csv",
                [
                    {
                        "bucket": "ON",
                        "inflow_aed": "52520714.70",
                        "outflow_aed": "79136852.25",
                        "as_of": AS_OF_DATE,
                    }
                ],
            ),
        ],
        "bloomberg_ice": [
            (
                "fx_mids.csv",
                [
                    {
                        "pair": "USD/AED",
                        "mid": "3.6725",
                        "bid": "3.6723",
                        "ask": "3.6727",
                        "as_of": AS_OF_DATE,
                        "source": "ICE",
                        "snapshot_ts": "2026-12-14 16:00:00",
                    }
                ],
            ),
        ],
        "external_signals": [
            (
                "rating_watchlist.csv",
                [
                    {
                        "signal_id": "SIG-RATING-BNKY",
                        "entity_ref": "CUST_9910",
                        "signal_type": "RATING_DOWNGRADE",
                        "old_value": "A-",
                        "new_value": "BBB+",
                        "source": "EXT_WATCHLIST",
                        "observed_at": "2026-12-12T08:00:00Z",
                        "ingested_to_flexcube": "N",
                    }
                ],
            ),
        ],
        "credit_bureau": [
            (
                "bureau_extract.csv",
                [
                    {
                        "bureau_ref": "AE-BUREAU-5501",
                        "cust_id": "CUST_5501",
                        "score": "710",
                        "score_as_of": "2026-12-01",
                        "delinquency_24m": "0",
                        "inquiries_90d": "1",
                        "total_debt_aed": "85000.00",
                    }
                ],
            ),
        ],
    }


def list_fixture_files() -> list[str]:
    files: list[str] = []
    for system, items in _fallback_definitions().items():
        for name, _ in items:
            files.append(f"{system}/{name}")
    return files


def ensure_source_fixtures(*, force: bool = False, root: Path | None = None) -> Path:
    """Materialise fallback fixtures only when WS-A MANIFEST is missing."""
    src_root = root or sources_root()
    src_root.mkdir(parents=True, exist_ok=True)
    manifest = src_root / "MANIFEST.json"
    if manifest.exists() and not force:
        return src_root

    marker = src_root / ".fixtures_seed"
    for system, items in _fallback_definitions().items():
        system_dir = src_root / system
        system_dir.mkdir(parents=True, exist_ok=True)
        for name, payload in items:
            path = system_dir / name
            if path.exists() and not force:
                continue
            if name.endswith(".json"):
                _write_json(path, payload)
            else:
                assert isinstance(payload, list)
                _write_csv(path, payload)  # type: ignore[arg-type]

    if force or not marker.exists():
        marker.write_text(
            f"seed={DEMO_SEED}\nas_of={DEMO_AS_OF}\nowner=lakehouse-fixtures-fallback\n",
            encoding="utf-8",
        )
    return src_root
