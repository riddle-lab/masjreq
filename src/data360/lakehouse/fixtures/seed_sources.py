"""Deterministic Mashreq-flavoured messy source extracts (WS-A seam).

If ``data/sources/<system>/`` already contains files (from Workstream A),
those are preferred. Otherwise this module materialises small fixtures so the
medallion pipeline is executable in isolation.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from data360.domain.ids import DEMO_AS_OF, DEMO_SEED
from data360.lakehouse.paths import sources_root

AS_OF_DATE = DEMO_AS_OF[:10]  # 2026-12-14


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


def _fixture_definitions() -> dict[str, list[tuple[str, object]]]:
    """system -> list of (relative_filename, rows_or_payload)."""
    return {
        "flexcube": [
            (
                "customers.csv",
                [
                    {
                        "cust_id": "CUST_8821",
                        "legal_name": "Bank X DIFC Branch",
                        "segment": "BANK",
                        "country": "AE",
                        "rating_internal": "A-",
                        "rating_as_of": "2026-10-01",
                        "status": "ACTIVE",
                    },
                    {
                        "cust_id": "CUST_9910",
                        "legal_name": "Bank Y PJSC",
                        "segment": "BANK",
                        "country": "AE",
                        "rating_internal": "BBB+",
                        "rating_as_of": "2026-09-15",
                        "status": "ACTIVE",
                    },
                    {
                        "cust_id": "CUST_4402",
                        "legal_name": "ACME Trading LLC",
                        "segment": "CORP",
                        "country": "AE",
                        "rating_internal": "BB",
                        "rating_as_of": "2026-08-01",
                        "status": "ACTIVE",
                    },
                    {
                        "cust_id": "CUST_5501",
                        "legal_name": "Aisha Al Maktoum",
                        "segment": "RETAIL",
                        "country": "AE",
                        "rating_internal": "",
                        "rating_as_of": "",
                        "status": "ACTIVE",
                    },
                ],
            ),
            (
                "elcm_limits.csv",
                [
                    {
                        "limit_id": "LIM-8821-FX",
                        "cust_id": "CUST_8821",
                        "product": "FX_SWAP",
                        "tenor_bucket": "0-1Y",
                        "limit_ccy": "AED",
                        "limit_amt": "50000000",
                        "utilised_amt": "0",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "limit_id": "LIM-9910-FX",
                        "cust_id": "CUST_9910",
                        "product": "FX_SPOT",
                        "tenor_bucket": "ON/1W/1M",
                        "limit_ccy": "AED",
                        "limit_amt": "20000000",
                        "utilised_amt": "18500000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "limit_id": "LIM-4402-MM",
                        "cust_id": "CUST_4402",
                        "product": "MM",
                        "tenor_bucket": "0-1Y",
                        "limit_ccy": "AED",
                        "limit_amt": "10000000",
                        "utilised_amt": "2500000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "limit_id": "LIM-5501-PL",
                        "cust_id": "CUST_5501",
                        "product": "PERSONAL_LOAN",
                        "tenor_bucket": "1-5Y",
                        "limit_ccy": "AED",
                        "limit_amt": "300000",
                        "utilised_amt": "0",
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
            (
                "accounts.csv",
                [
                    {
                        "account_id": "ACC-5501-CA",
                        "cust_id": "CUST_5501",
                        "product": "CURRENT",
                        "ccy": "AED",
                        "balance": "18500.00",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "account_id": "ACC-5501-SA",
                        "cust_id": "CUST_5501",
                        "product": "SAVINGS",
                        "ccy": "AED",
                        "balance": "42000.00",
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
            (
                "nostro_balances.csv",
                [
                    {
                        "nostro_id": "NOSTRO-USD-CITI",
                        "ccy": "USD",
                        "balance": "12500000.00",
                        "value_date": AS_OF_DATE,
                        "gl_code": "110101",
                    },
                    {
                        "nostro_id": "NOSTRO-AED-CB",
                        "ccy": "AED",
                        "balance": "48000000.00",
                        "value_date": AS_OF_DATE,
                        "gl_code": "110102",
                    },
                    {
                        "nostro_id": "NOSTRO-EUR-DB",
                        "ccy": "EUR",
                        "balance": "3200000.00",
                        "value_date": AS_OF_DATE,
                        "gl_code": "110103",
                    },
                ],
            ),
        ],
        "fmc": [
            (
                "fx_trades.csv",
                [
                    {
                        "trade_id": "FMC-FX-1001",
                        "book": "FX_DESK_DXB",
                        "desk": "USD_AED",
                        "cpty": "BNKX",
                        "product": "FX_SWAP",
                        "pair": "USD/AED",
                        "buy_sell": "BUY",
                        "notional": "10000000",
                        "ccy": "USD",
                        "trade_date": "2026-12-10",
                        "value_date": "2026-12-12",
                        "maturity": "2027-03-12",
                        "rate": "3.6725",
                        "mtm_aed": "1850000",
                        "status": "LIVE",
                    },
                    {
                        "trade_id": "FMC-FX-1002",
                        "book": "FX_DESK_DXB",
                        "desk": "USD_AED",
                        "cpty": "BANK_Y",
                        "product": "FX_SPOT",
                        "pair": "USD/AED",
                        "buy_sell": "SELL",
                        "notional": "5000000",
                        "ccy": "USD",
                        "trade_date": "2026-12-13",
                        "value_date": "2026-12-15",
                        "maturity": "2026-12-15",
                        "rate": "3.6730",
                        "mtm_aed": "-420000",
                        "status": "LIVE",
                    },
                    {
                        "trade_id": "FMC-MM-2001",
                        "book": "MM_DESK",
                        "desk": "FUNDING",
                        "cpty": "ACME_LLC",
                        "product": "MM_PLACEMENT",
                        "pair": "",
                        "buy_sell": "LEND",
                        "notional": "2500000",
                        "ccy": "AED",
                        "trade_date": "2026-12-14",
                        "value_date": "2026-12-14",
                        "maturity": "2026-12-21",
                        "rate": "0.045",
                        "mtm_aed": "2500000",
                        "status": "LIVE",
                    },
                ],
            ),
            (
                "deal_book.csv",
                [
                    {
                        "deal_id": "FMC-REPO-301",
                        "product": "REPO",
                        "cpty": "BNKX",
                        "ccy": "AED",
                        "notional": "8000000",
                        "value_date": AS_OF_DATE,
                        "maturity": "2026-12-21",
                        "rate": "0.042",
                        "collateral_isin": "AE000A0XXXX1",
                    },
                    {
                        "deal_id": "FMC-MM-2001",
                        "product": "MM",
                        "cpty": "ACME_LLC",
                        "ccy": "AED",
                        "notional": "2500000",
                        "value_date": "2026-12-15",  # off-by-one vs trade
                        "maturity": "2026-12-21",
                        "rate": "0.045",
                        "collateral_isin": "",
                    },
                ],
            ),
        ],
        "mt5": [
            (
                "positions.json",
                [
                    {
                        "ticket": "MT5-77881",
                        "symbol": "USDAED",
                        "cpty_code": "BX_DXB",
                        "volume": 10.0,
                        "volume_unit": "M",
                        "side": "buy",
                        "open_price": 3.6725,
                        "open_time": "2026-12-10T09:15:00Z",
                        "swap_far_date": "2027-03-12",
                        "unrealized_pnl_aed": 1850000.0,
                        "comment": "dup of FMC-FX-1001",
                    },
                    {
                        "ticket": "MT5-77902",
                        "symbol": "EURUSD",
                        "cpty_code": "BX_DXB",
                        "volume": 2.5,
                        "volume_unit": "M",
                        "side": "sell",
                        "open_price": 1.0820,
                        "open_time": "2026-12-12T14:00:00Z",
                        "swap_far_date": "2026-12-19",
                        "unrealized_pnl_aed": -95000.0,
                        "comment": "",
                    },
                ],
            ),
        ],
        "tradenet": [
            (
                "fx_book.csv",
                [
                    {
                        "tn_trade_id": "TN-FX-55",
                        "counterparty": "BANK_Y",
                        "pair": "USD/AED",
                        "notional_usd": "5000000",
                        "rate": "3.6730",
                        "trade_dt": "13/12/2026",
                        "value_dt": "15/12/2026",
                        "desk": "USD_AED",
                        "status": "CONFIRMED",
                    },
                    {
                        "tn_trade_id": "TN-FX-56",
                        "counterparty": "BNKX",
                        "pair": "GBP/USD",
                        "notional_usd": "1500000",
                        "rate": "1.2650",
                        "trade_dt": "14/12/2026",
                        "value_dt": "16/12/2026",
                        "desk": "G10",
                        "status": "CONFIRMED",
                    },
                ],
            ),
        ],
        "finiq": [
            (
                "structured_deals.csv",
                [
                    {
                        "deal_ref": "FQ-ACME-01",
                        "client": "ACME_LLC",
                        "product": "DUAL_CCY_DEPOSIT",
                        "notional": "1000000",
                        "ccy": "USD",
                        "strike": "3.7000",
                        "maturity": "2027-01-14",
                        "mtm_aed": "120000",
                    }
                ],
            ),
        ],
        "bloomberg": [
            (
                "eod_mids.csv",
                [
                    {
                        "ticker": "USDAED Curncy",
                        "pair": "USD/AED",
                        "mid": "3.6728",
                        "asof_ts": "2026-12-14T15:00:00Z",
                    },
                    {
                        "ticker": "EURUSD Curncy",
                        "pair": "EUR/USD",
                        "mid": "1.0815",
                        "asof_ts": "2026-12-14T15:00:00Z",
                    },
                    {
                        "ticker": "GBPUSD Curncy",
                        "pair": "GBP/USD",
                        "mid": "1.2648",
                        "asof_ts": "2026-12-14T15:00:00Z",
                    },
                    {
                        "ticker": "USDINR Curncy",
                        "pair": "USD/INR",
                        "mid": "83.45",
                        "asof_ts": "2026-12-14T15:00:00Z",
                    },
                    {
                        "ticker": "SOFRRATE Index",
                        "pair": "SOFR",
                        "mid": "0.0432",
                        "asof_ts": "2026-12-14T15:00:00Z",
                    },
                ],
            ),
        ],
        "ice": [
            (
                "fibor_stub.csv",
                [
                    {
                        "index": "FIBOR_ON",
                        "tenor": "ON",
                        "rate": "0.0440",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "index": "FIBOR_1W",
                        "tenor": "1W",
                        "rate": "0.0445",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "index": "FIBOR_1M",
                        "tenor": "1M",
                        "rate": "0.0455",
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
        ],
        "csa": [
            (
                "collateral_schedule.csv",
                [
                    {
                        "csa_id": "CSA-BNKX",
                        "cpty_alias": "BNKX",
                        "threshold_aed": "1000000",
                        "mta_aed": "250000",
                        "margin_held_aed": "2500000",
                        "eligible": "CASH,UST",
                        "currency": "AED",
                    },
                    {
                        "csa_id": "CSA-BANKY",
                        "cpty_alias": "BANK_Y",
                        "threshold_aed": "",  # missing threshold (messy)
                        "mta_aed": "100000",
                        "margin_held_aed": "500000",
                        "eligible": "CASH",
                        "currency": "AED",
                    },
                ],
            ),
        ],
        "external": [
            (
                "rating_watchlist.csv",
                [
                    {
                        "entity_code": "BNKX",
                        "agency": "S&P",
                        "rating": "BBB+",
                        "outlook": "NEGATIVE",
                        "event_date": "2026-12-12",
                        "note": "downgrade not yet in Flexcube",
                    },
                    {
                        "entity_code": "BANK_Y",
                        "agency": "Moodys",
                        "rating": "Baa2",
                        "outlook": "STABLE",
                        "event_date": "2026-11-01",
                        "note": "",
                    },
                ],
            ),
        ],
        "alm": [
            (
                "cashflow_ladder.csv",
                [
                    {
                        "bucket": "ON",
                        "inflow_aed": "12000000",
                        "outflow_aed": "9000000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "bucket": "1W",
                        "inflow_aed": "8000000",
                        "outflow_aed": "11000000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "bucket": "1M",
                        "inflow_aed": "15000000",
                        "outflow_aed": "14000000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "bucket": "3M",
                        "inflow_aed": "22000000",
                        "outflow_aed": "",  # incomplete bucket
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
            (
                "hqla_holdings.csv",
                [
                    {
                        "isin": "AE000A0XXXX1",
                        "description": "UAE T-Bill",
                        "level": "L1",
                        "market_value_aed": "35000000",
                        "encumbered": "",  # missing flag
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "isin": "US912828XXXX",
                        "description": "UST 2Y",
                        "level": "L1",
                        "market_value_aed": "18000000",
                        "encumbered": "N",
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
        ],
        "gl": [
            (
                "fx_pnl_entries.csv",
                [
                    {
                        "gl_account": "510101",
                        "desk": "USD_AED",
                        "amount_aed": "920000",
                        "pnl_type": "REALIZED",
                        "as_of": AS_OF_DATE,
                        "source_ref": "FMC-FX-1001",
                    },
                    {
                        "gl_account": "510102",
                        "desk": "USD_AED",
                        "amount_aed": "1850000",
                        "pnl_type": "UNREALIZED",
                        "as_of": AS_OF_DATE,
                        "source_ref": "FMC-FX-1001",
                    },
                    {
                        "gl_account": "510199",
                        "desk": "USD_AED",
                        "amount_aed": "-1200000",
                        "pnl_type": "UNREALIZED",
                        "as_of": AS_OF_DATE,
                        "source_ref": "UNMAPPED",  # mapping gap
                    },
                ],
            ),
            (
                "cash_gl.csv",
                [
                    {
                        "gl_code": "110101",
                        "ccy": "USD",
                        "balance_aed": "45850000",
                        "as_of": AS_OF_DATE,
                    },
                    {
                        "gl_code": "110102",
                        "ccy": "AED",
                        "balance_aed": "47500000",  # mismatch vs nostro
                        "as_of": AS_OF_DATE,
                    },
                ],
            ),
        ],
        "bureau": [
            (
                "credit_bureau.csv",
                [
                    {
                        "bureau_ref": "AECB-5501",
                        "cust_id": "CUST_5501",
                        "score": "710",
                        "score_date": "2026-12-01",
                        "delinquency_flag": "N",
                        "total_facilities": "2",
                    }
                ],
            ),
        ],
        "applications": [
            (
                "loan_apps.json",
                [
                    {
                        "app_id": "APP-5501-01",
                        "cust_id": "CUST_5501",
                        "product": "PERSONAL_LOAN",
                        "requested_aed": "250000",
                        "tenor_months": 48,
                        "employment": None,  # missing employment
                        "declared_income_aed": "18000",
                        "declared_income_usd": "4900",
                        "address_as_of": "2024-01-01",
                        "submitted_at": "2026-12-13T10:00:00Z",
                        "status": "PENDING",
                    },
                    {
                        "app_id": "APP-5501-01-DUP",
                        "cust_id": "CUST_5501",
                        "product": "PERSONAL_LOAN",
                        "requested_aed": "250000",
                        "tenor_months": 48,
                        "employment": "SALARIED",
                        "declared_income_aed": "18000",
                        "declared_income_usd": None,
                        "address_as_of": "2024-01-01",
                        "submitted_at": "2026-12-13T10:05:00Z",
                        "status": "PENDING",
                    },
                ],
            ),
        ],
    }


def list_fixture_files() -> list[str]:
    files: list[str] = []
    for system, items in _fixture_definitions().items():
        for name, _ in items:
            files.append(f"{system}/{name}")
    return files


def ensure_source_fixtures(*, force: bool = False, root: Path | None = None) -> Path:
    """Materialise fixtures under data/sources if absent (or force rewrite).

    Returns the sources root. Prefers existing WS-A files when present unless
    ``force=True``.
    """
    src_root = root or sources_root()
    src_root.mkdir(parents=True, exist_ok=True)
    marker = src_root / ".fixtures_seed"
    marker_payload = f"seed={DEMO_SEED}\nas_of={DEMO_AS_OF}\nowner=lakehouse-fixtures\n"

    for system, items in _fixture_definitions().items():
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
        marker.write_text(marker_payload, encoding="utf-8")
    return src_root
