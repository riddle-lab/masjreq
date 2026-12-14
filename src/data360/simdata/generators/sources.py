"""Orchestrate raw source extracts per system with injected defects."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from data360.simdata.constants import (
    CURRENCIES,
    HERO_NOTIONAL_USD,
    PRODUCTS_FMC,
    SEED,
    TENOR_BUCKETS_DESK,
    TENOR_BUCKETS_ELCM,
    USD_AED,
)
from data360.simdata.counterparties import Counterparty, build_counterparties, by_golden
from data360.simdata.rng import (
    as_of_date,
    day_datetime,
    drift_currency,
    drift_date_str,
    history_dates,
    make_rng,
    maybe_null,
    money,
    pick,
)
from data360.simdata.writers import (
    write_csv,
    write_fixed_width,
    write_json,
    write_text,
    write_xml,
)


def generate_sources(root: Path, *, profile: str, sizes: dict[str, int]) -> dict[str, list[str]]:
    """Write messy extracts under data/sources/. Returns relative paths by system."""
    sources = root / "sources"
    counterparties = build_counterparties(sizes["counterparties"])
    days = history_dates(sizes["history_days"])
    written: dict[str, list[str]] = {}

    written["finmechanics_fmc"] = _gen_fmc(sources, counterparties, days, sizes)
    written["metatrader5"] = _gen_mt5(sources, counterparties, days, sizes)
    written["tradenet"] = _gen_tradenet(sources, counterparties, days, sizes)
    written["finiq"] = _gen_finiq(sources, counterparties, days, sizes)
    written["flexcube"] = _gen_flexcube(sources, counterparties, days, sizes)
    written["bloomberg_ice"] = _gen_market(sources, days, sizes)
    written["external_signals"] = _gen_external(sources, counterparties)
    written["collateral_csa"] = _gen_csa(sources, counterparties)
    written["credit_bureau"] = _gen_credit(sources, sizes)
    written["alm"] = _gen_alm(sources, days, sizes)
    return written


def _rel(path: Path, root: Path) -> str:
    return str(path.relative_to(root)).replace("\\", "/")


# --- FinMechanics FMC -------------------------------------------------------


def _gen_fmc(
    sources: Path,
    counterparties: list[Counterparty],
    days: list[date],
    sizes: dict[str, int],
) -> list[str]:
    rng = make_rng(SEED, "fmc")
    bank_x = by_golden(counterparties, "CPTY-BANKX-001")
    out_dir = sources / "finmechanics_fmc"
    trades: list[dict[str, Any]] = []
    eod: list[dict[str, Any]] = []
    trade_id = 88000

    # Hero duplicate economic FX swap (also appears in MT5)
    hero_trade_id = "FMC-FXS-88021"
    trades.append(
        {
            "trade_id": hero_trade_id,
            "product": "FX_SWAP",
            "cpty_code": bank_x.fmc_id,  # BNKX
            "pair": "USD/AED",
            "notional": str(HERO_NOTIONAL_USD),
            "ccy": drift_currency(rng, "USD"),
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
    )

    # Double-count PnL spot (also in TradeNet)
    trades.append(
        {
            "trade_id": "FMC-FXS-PNL-DUP",
            "product": "FX_SPOT",
            "cpty_code": by_golden(counterparties, "CPTY-BANKY-002").fmc_id,
            "pair": "USD/AED",
            "notional": "2500000",
            "ccy": "USD",
            "near_date": "2026-12-14",
            "far_date": "",
            "near_rate": "3.6730",
            "far_rate": "",
            "book": "FX_DESK_DXB",
            "trade_ts": "2026-12-13T11:02:00Z",
            "status": "LIVE",
            "mtm_aed": "12500.00",
            "pfe_factor": "0.02",
        }
    )

    banks = [c for c in counterparties if c.role == "bank"]
    for d in days:
        for _ in range(sizes["trades_per_day"] // 3 + 1):
            trade_id += 1
            cpty = pick(rng, banks)
            product = pick(rng, PRODUCTS_FMC)
            pair = pick(rng, ("USD/AED", "EUR/AED", "GBP/USD", "USD/SAR", "USD/INR"))
            base = pair.split("/")[0]
            notional = money(rng, 500_000, 25_000_000)
            ts = day_datetime(d, rng)
            mtm = maybe_null(rng, money(rng, -2_000_000, 2_500_000), rate=0.03)
            trades.append(
                {
                    "trade_id": f"FMC-{product[:3]}-{trade_id}",
                    "product": product,
                    "cpty_code": cpty.fmc_id,
                    "pair": pair if product.startswith("FX") else "",
                    "notional": str(notional),
                    "ccy": drift_currency(
                        rng,
                        base if product.startswith("FX") else pick(rng, CURRENCIES),
                    ),
                    "near_date": d.isoformat(),
                    "far_date": maybe_null(
                        rng,
                        (d + timedelta(days=rng.randint(7, 365))).isoformat(),
                        0.05,
                    )
                    or "",
                    "near_rate": str(money(rng, 0.2, 4.0, 6)),
                    "far_rate": str(money(rng, 0.2, 4.0, 6)) if product == "FX_SWAP" else "",
                    "book": pick(rng, ("FX_DESK_DXB", "RATES_DXB", "FI_DESK", "MM_DESK")),
                    "trade_ts": drift_date_str(rng, ts),
                    "status": pick(rng, ("LIVE", "LIVE", "LIVE", "AMENDED", "MATURED")),
                    "mtm_aed": "" if mtm is None else str(mtm),
                    "pfe_factor": str(money(rng, 0.02, 0.15, 4)),
                }
            )

    # Late-arriving EOD MTM (as-of previous day)
    late_day = as_of_date() - timedelta(days=1)
    for tr in trades[: min(40, len(trades))]:
        eod.append(
            {
                "valuation_id": f"EOD-{tr['trade_id']}-{late_day.isoformat()}",
                "trade_id": tr["trade_id"],
                "as_of": late_day.isoformat(),
                "mtm_aed": tr["mtm_aed"] or str(money(rng, -1_000_000, 1_000_000)),
                "curve": pick(rng, ("AED_FIBOR", "USD_SOFR", "EIBOR")),
                "valuation_status": "FINAL",
                "received_ts": f"{late_day.isoformat()}T18:05:00Z",
            }
        )
    eod.append(
        {
            "valuation_id": "FMC-EOD-LATE",
            "trade_id": hero_trade_id,
            "as_of": late_day.isoformat(),
            "mtm_aed": "1842500.00",
            "curve": "USD_SOFR",
            "valuation_status": "LATE",
            "received_ts": f"{as_of_date().isoformat()}T02:41:00Z",
        }
    )

    # Bonds / sukuk holdings extract (XML)
    holdings = []
    for i in range(max(8, sizes["counterparties"] // 10)):
        holdings.append(
            {
                "isin": f"AE{1000000000 + i}",
                "instrument_type": pick(rng, ("BOND", "SUKUK")),
                "issuer": pick(rng, banks).legal_name,
                "ccy": drift_currency(rng, pick(rng, ("AED", "USD"))),
                "notional": str(money(rng, 1_000_000, 50_000_000)),
                "coupon": str(money(rng, 2.0, 6.5, 3)),
                "maturity": (as_of_date() + timedelta(days=rng.randint(90, 3600))).isoformat(),
                "hqla_eligible": pick(rng, ("Y", "Y", "N")),
                "encumbered": maybe_null(rng, pick(rng, ("Y", "N")), 0.08) or "",
            }
        )

    p1 = write_csv(out_dir / "deals.csv", trades)
    p2 = write_json(out_dir / "eod_mtm.json", {"as_of": str(as_of_date()), "valuations": eod})
    p3 = write_xml(out_dir / "fi_holdings.xml", "Holdings", holdings, "Instrument")
    # IRS curve fixings stub
    p4 = write_csv(
        out_dir / "irs_fixings.csv",
        [
            {
                "index": idx,
                "tenor": ten,
                "rate": str(money(rng, 1.5, 5.5, 4)),
                "as_of": as_of_date().isoformat(),
            }
            for idx in ("SOFR", "EIBOR", "FIBOR")
            for ten in ("ON", "1M", "3M", "6M", "1Y")
        ],
    )
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2, p3, p4)]


# --- MetaTrader5 ------------------------------------------------------------


def _gen_mt5(
    sources: Path,
    counterparties: list[Counterparty],
    days: list[date],
    sizes: dict[str, int],
) -> list[str]:
    rng = make_rng(SEED, "mt5")
    bank_x = by_golden(counterparties, "CPTY-BANKX-001")
    out_dir = sources / "metatrader5"
    rows: list[dict[str, Any]] = []

    # Duplicate of FMC hero FX swap under different ticket
    rows.append(
        {
            "ticket": "MT5-991002",
            "symbol": "USD AED",
            "type": "swap",
            "volume": "10.00",  # lots; messy vs notional
            "notional_usd": str(HERO_NOTIONAL_USD),
            "price_open": "3.6725",
            "price_close": "",
            "counterparty": bank_x.mt5_id,  # BX_DXB
            "open_time": "10/12/2026 13:15",  # Dubai local style DD/MM
            "magic": "88021",
            "comment": "far_leg=14/03/2027",
            "pnl_unrealized": "503250.00",
            "account": "DXB-FX-01",
        }
    )

    for d in days:
        for _ in range(max(2, sizes["trades_per_day"] // 4)):
            cpty = pick(rng, [c for c in counterparties if c.role == "bank"])
            sym = pick(rng, ("USD AED", "EUR USD", "GBP USD", "USD SAR", "USD INR"))
            ticket = 1_000_000 + rng.randint(1, 9_000_000)
            rows.append(
                {
                    "ticket": f"MT5-{ticket}",
                    "symbol": sym,
                    "type": pick(rng, ("buy", "sell", "swap", "futures")),
                    "volume": str(money(rng, 0.1, 50.0, 2)),
                    "notional_usd": str(money(rng, 100_000, 8_000_000)),
                    "price_open": str(money(rng, 0.2, 4.0, 5)),
                    "price_close": maybe_null(rng, str(money(rng, 0.2, 4.0, 5)), 0.6) or "",
                    "counterparty": cpty.mt5_id,
                    "open_time": drift_date_str(rng, day_datetime(d, rng)),
                    "magic": str(rng.randint(1000, 9999)),
                    "comment": pick(rng, ("", "roll", "hedge", "client")),
                    "pnl_unrealized": maybe_null(
                        rng, str(money(rng, -500_000, 500_000)), 0.05
                    )
                    or "",
                    "account": pick(rng, ("DXB-FX-01", "DXB-FX-02", "AUH-FX-01")),
                }
            )

    # Futures strip
    futures = [
        {
            "ticket": f"MT5-FUT-{i}",
            "symbol": pick(rng, ("USDAED_F", "EURUSD_F")),
            "expiry": (as_of_date() + timedelta(days=30 * i)).isoformat(),
            "lots": str(money(rng, 1, 100, 0)),
            "mark": str(money(rng, 3.6, 3.8, 5)),
            "account": "DXB-FX-01",
        }
        for i in range(1, 9)
    ]
    p1 = write_csv(out_dir / "fx_trades.csv", rows)
    p2 = write_json(out_dir / "futures_positions.json", futures)
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2)]


# --- TradeNet ---------------------------------------------------------------


def _gen_tradenet(
    sources: Path,
    counterparties: list[Counterparty],
    days: list[date],
    sizes: dict[str, int],
) -> list[str]:
    rng = make_rng(SEED, "tradenet")
    out_dir = sources / "tradenet"
    rows: list[dict[str, Any]] = []

    rows.append(
        {
            "tn_trade_id": "TN-FXS-PNL-DUP",
            "product": "FX_SPOT",
            "cpty": by_golden(counterparties, "CPTY-BANKY-002").tradenet_id,
            "ccy_pair": "USD AED",
            "amount": "2500000",
            "ccy": "US$",
            "rate": "3.6730",
            "value_date": "14-12-2026",
            "booked_at": "2026-12-13T15:02:00+04:00",
            "trader": "ahmed.k",
            "status": "CONFIRMED",
        }
    )
    # Orphan trade
    rows.append(
        {
            "tn_trade_id": "TN-ORPHAN-77",
            "product": "FX_FWD",
            "cpty": "CUST_MISSING_00",
            "ccy_pair": "EUR USD",
            "amount": "750000",
            "ccy": "EUR",
            "rate": "1.0821",
            "value_date": "20-12-2026",
            "booked_at": "13/12/2026 09:44",
            "trader": "sara.m",
            "status": "CONFIRMED",
        }
    )

    for d in days:
        for _ in range(max(2, sizes["trades_per_day"] // 5)):
            cpty = pick(rng, counterparties)
            rows.append(
                {
                    "tn_trade_id": f"TN-{rng.randint(100000, 999999)}",
                    "product": pick(rng, ("FX_SPOT", "FX_FWD", "FX_SWAP", "MM")),
                    "cpty": cpty.tradenet_id,
                    "ccy_pair": pick(rng, ("USD AED", "EUR AED", "GBP USD", "USD SAR")),
                    "amount": str(money(rng, 200_000, 12_000_000)),
                    "ccy": drift_currency(rng, pick(rng, ("USD", "AED", "EUR"))),
                    "rate": str(money(rng, 0.5, 4.0, 5)),
                    "value_date": d.strftime("%d-%m-%Y"),
                    "booked_at": drift_date_str(rng, day_datetime(d, rng)),
                    "trader": pick(rng, ("ahmed.k", "sara.m", "li.w", "omar.r")),
                    "status": pick(rng, ("CONFIRMED", "CONFIRMED", "PENDING", "AMENDED")),
                }
            )

    p1 = write_csv(out_dir / "trades.csv", rows)
    p2 = write_text(
        out_dir / "settlement_calendar.txt",
        "\n".join(
            [
                "CURRENCY|CUTOFF_UTC|NEXT_GOOD_BUSINESS_DAY",
                f"AED|10:00|{as_of_date().isoformat()}",
                f"USD|15:00|{(as_of_date() + timedelta(days=1)).isoformat()}",
                f"EUR|14:00|{(as_of_date() + timedelta(days=1)).isoformat()}",
                "INR|11:30|NOTE: weekend rules differ",
            ]
        ),
    )
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2)]


# --- FinIQ wealth FI --------------------------------------------------------


def _gen_finiq(
    sources: Path,
    counterparties: list[Counterparty],
    days: list[date],
    sizes: dict[str, int],
) -> list[str]:
    rng = make_rng(SEED, "finiq")
    out_dir = sources / "finiq"
    acme = by_golden(counterparties, "CPTY-CORP-ACME-010")
    rows: list[dict[str, Any]] = [
        {
            "portfolio_id": "FI-WEALTH-ACME",
            "client_code": acme.finiq_id,  # ACME_LLC
            "isin": "XS1987654321",
            "instrument": "ACME 5.1% 2029",
            "qty": "10000000",
            "ccy": "USD",
            "dirty_price": "101.25",
            "as_of": as_of_date().isoformat(),
            "asset_class": "CORP_BOND",
        }
    ]
    corps = [c for c in counterparties if c.role == "corp"] or counterparties
    for i in range(max(10, sizes["counterparties"] // 8)):
        cpty = pick(rng, corps)
        rows.append(
            {
                "portfolio_id": f"FI-WEALTH-{i:03d}",
                "client_code": cpty.finiq_id,
                "isin": f"XS{2000000000 + i}",
                "instrument": f"{cpty.legal_name[:20]} note",
                "qty": str(money(rng, 500_000, 20_000_000, 0)),
                "ccy": drift_currency(rng, pick(rng, ("USD", "AED", "EUR"))),
                "dirty_price": str(money(rng, 85.0, 110.0, 4)),
                "as_of": pick(rng, days).isoformat(),
                "asset_class": pick(rng, ("CORP_BOND", "SUKUK", "GOVT_BOND", "CD")),
            }
        )
    p1 = write_json(out_dir / "fixed_income_positions.json", {"positions": rows})
    root = sources.parent
    return [_rel(p1, root)]


# --- Flexcube ---------------------------------------------------------------


def _gen_flexcube(
    sources: Path,
    counterparties: list[Counterparty],
    days: list[date],
    sizes: dict[str, int],
) -> list[str]:
    rng = make_rng(SEED, "flexcube")
    out_dir = sources / "flexcube"
    bank_x = by_golden(counterparties, "CPTY-BANKX-001")
    bank_y = by_golden(counterparties, "CPTY-BANKY-002")
    acme = by_golden(counterparties, "CPTY-CORP-ACME-010")
    retail = by_golden(counterparties, "CUST-RET-5501")

    customers = []
    for cpty in counterparties:
        customers.append(
            {
                "cust_id": cpty.flexcube_id,
                "legal_name": cpty.legal_name,
                "cust_type": (
                    "FI" if cpty.role == "bank" else ("CORP" if cpty.role == "corp" else "RET")
                ),
                "country": cpty.country,
                "rating": cpty.rating_internal,
                "cif_status": "ACTIVE",
                "address": maybe_null(rng, f"PO Box {rng.randint(100, 9999)} Dubai", 0.04) or "",
            }
        )

    # ELCM limits — Bank X sized for ~82% utilization after hero trade (see ground_truth)
    limits = [
        {
            "limit_id": "ELCM-BNKX-FX",
            "cust_id": bank_x.flexcube_id,
            "product": "FX_DERIV",
            "tenor_bucket": "0-1Y",
            "limit_aed": "50000000.00",
            "utilized_aed": "37500000.00",
            "currency": "AED",
            "effective_from": "2026-01-01",
            "review_date": "2027-01-01",
        },
        {
            "limit_id": "ELCM-BNKX-MM",
            "cust_id": bank_x.flexcube_id,
            "product": "MM",
            "tenor_bucket": "0-1Y",
            "limit_aed": "20000000.00",
            "utilized_aed": "4500000.00",
            "currency": "AED",
            "effective_from": "2026-01-01",
            "review_date": "2027-01-01",
        },
        {
            "limit_id": "ELCM-BNKY-FX",
            "cust_id": bank_y.flexcube_id,
            "product": "FX_DERIV",
            "tenor_bucket": "0-1Y",
            "limit_aed": "30000000.00",
            "utilized_aed": "28500000.00",
            "currency": "AED",
            "effective_from": "2026-01-01",
            "review_date": "2026-06-01",
        },
        # ACME deliberately missing FX_SWAP / FX_DERIV limit (gap defect)
        {
            "limit_id": "ELCM-ACME-LOAN",
            "cust_id": acme.flexcube_id,
            "product": "CORP_LOAN",
            "tenor_bucket": "1-5Y",
            "limit_aed": "15000000.00",
            "utilized_aed": "9000000.00",
            "currency": "AED",
            "effective_from": "2025-06-01",
            "review_date": "2026-06-01",
        },
        {
            "limit_id": "ELCM-RET-PL",
            "cust_id": retail.flexcube_id,
            "product": "PERSONAL_LOAN",
            "tenor_bucket": "1-5Y",
            "limit_aed": "300000.00",
            "utilized_aed": "0.00",
            "currency": "AED",
            "effective_from": "2026-01-01",
            "review_date": "2027-01-01",
        },
    ]
    for cpty in counterparties:
        if cpty.golden_id.startswith("CPTY-SYN-") and cpty.role == "bank":
            limits.append(
                {
                    "limit_id": f"ELCM-{cpty.fmc_id}-FX",
                    "cust_id": cpty.flexcube_id,
                    "product": "FX_DERIV",
                    "tenor_bucket": pick(rng, TENOR_BUCKETS_ELCM),
                    "limit_aed": str(money(rng, 5_000_000, 80_000_000)),
                    "utilized_aed": str(money(rng, 0, 40_000_000)),
                    "currency": "AED",
                    "effective_from": "2026-01-01",
                    "review_date": "2027-01-01",
                }
            )

    # Desk tenor map (mismatch with ELCM buckets)
    tenor_map = [
        {
            "desk_tenor": t,
            "elcm_bucket": "0-1Y" if t in ("ON", "1W", "1M", "3M", "6M", "1Y") else "1-5Y",
        }
        for t in TENOR_BUCKETS_DESK
    ]

    gl_rows = []
    for i in range(sizes["gl_accounts"]):
        gl_rows.append(
            {
                "gl_account": f"{100000 + i}",
                "gl_name": pick(
                    rng,
                    (
                        "Cash AED Nostro",
                        "Cash USD Nostro",
                        "FX PnL Unrealized",
                        "FX PnL Realized",
                        "Interest Income",
                        "HQLA Securities",
                        "Customer Loans",
                        "Suspense Mapping Gap",
                    ),
                ),
                "ccy": drift_currency(rng, pick(rng, CURRENCIES)),
                "balance": str(money(rng, -50_000_000, 80_000_000)),
                "as_of": as_of_date().isoformat(),
            }
        )
    # Forced nostro vs GL break
    gl_rows.append(
        {
            "gl_account": "100100",
            "gl_name": "Cash AED Nostro",
            "ccy": "AED",
            "balance": "125000000.00",  # ALM nostro will be 126250000
            "as_of": as_of_date().isoformat(),
        }
    )

    # Retail applicant stub for credit UC
    applications = []
    for i in range(sizes["applications"]):
        applications.append(
            {
                "app_id": f"APP-{5500 + i}",
                "cust_id": retail.flexcube_id if i == 0 else f"CUST_{5600 + i}",
                "product": "PERSONAL_LOAN",
                "amount_requested": "250000" if i == 0 else str(money(rng, 50_000, 500_000, 0)),
                "ccy": "AED" if i % 5 else "USD",  # currency mix defect
                "income_monthly": "18000" if i == 0 else str(money(rng, 5_000, 40_000, 0)),
                "employment_status": "" if i == 0 else pick(rng, ("EMPLOYED", "SELF", "EMPLOYED")),
                "dti_internal": "0.38" if i == 0 else str(money(rng, 0.1, 0.7, 2)),
                "submitted_at": (as_of_date() - timedelta(days=rng.randint(0, 20))).isoformat(),
                "duplicate_of": "APP-5500" if i == 1 else "",
            }
        )

    p1 = write_csv(out_dir / "customer_master.csv", customers)
    p2 = write_csv(out_dir / "elcm_limits.csv", limits)
    p3 = write_json(out_dir / "desk_tenor_map.json", tenor_map)
    p4 = write_fixed_width(
        out_dir / "gl_balances.fw",
        gl_rows,
        widths={
            "gl_account": 10,
            "gl_name": 28,
            "ccy": 6,
            "balance": 18,
            "as_of": 12,
        },
    )
    p5 = write_json(out_dir / "credit_applications.json", {"applications": applications})
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2, p3, p4, p5)]


# --- Bloomberg / ICE market data --------------------------------------------


def _gen_market(sources: Path, days: list[date], sizes: dict[str, int]) -> list[str]:
    rng = make_rng(SEED, "bbg")
    out_dir = sources / "bloomberg_ice"
    fx_rows = []
    for d in days[-sizes["market_days"] :]:
        for pair, mid in (
            ("USD/AED", Decimal("3.6725")),
            ("EUR/AED", Decimal("3.9800")),
            ("GBP/USD", Decimal("1.2700")),
            ("USD/SAR", Decimal("3.7500")),
            ("USD/INR", Decimal("83.5000")),
        ):
            noise = money(rng, -0.01, 0.01, 5)
            fx_rows.append(
                {
                    "pair": pair,
                    "mid": str((mid + noise).quantize(Decimal("0.00001"))),
                    "bid": str((mid + noise - Decimal("0.0002")).quantize(Decimal("0.00001"))),
                    "ask": str((mid + noise + Decimal("0.0002")).quantize(Decimal("0.00001"))),
                    "as_of": d.isoformat(),
                    "source": pick(rng, ("BBG", "ICE", "BBG")),
                    "snapshot_ts": drift_date_str(
                        rng, day_datetime(d, rng).replace(hour=16, minute=0)
                    ),
                }
            )
    # Spot as-of locked for hero
    fx_rows.append(
        {
            "pair": "USD/AED",
            "mid": str(USD_AED),
            "bid": "3.67230",
            "ask": "3.67270",
            "as_of": as_of_date().isoformat(),
            "source": "BBG",
            "snapshot_ts": f"{as_of_date().isoformat()}T16:00:00Z",
        }
    )

    curves = []
    for idx in ("FIBOR", "SOFR", "EIBOR"):
        tenors = (("ON", 4.1), ("1W", 4.15), ("1M", 4.25), ("3M", 4.40), ("6M", 4.55), ("1Y", 4.70))
        for ten, base in tenors:
            curves.append(
                {
                    "index": idx,
                    "tenor": ten,
                    "rate": str(Decimal(str(round(base + rng.uniform(-0.05, 0.05), 4)))),
                    "as_of": as_of_date().isoformat(),
                    "source": "ICE" if idx != "FIBOR" else "BBG",
                }
            )

    cds = []
    for ticker, spread in (("BANKX", 55), ("BANKY", 95), ("ACME", 140)):
        cds.append(
            {
                "ticker": ticker,
                "tenor": "5Y",
                "cds_spread_bps": str(spread),
                "as_of": as_of_date().isoformat(),
            }
        )

    ratings = [
        {
            "entity": "CUST_8821",
            "agency": "INTERNAL",
            "rating": "A",
            "as_of": as_of_date().isoformat(),
        },
        {
            "entity": "CUST_9910",
            "agency": "INTERNAL",
            "rating": "A-",
            "as_of": as_of_date().isoformat(),
        },
        {
            "entity": "CUST_9910",
            "agency": "EXT_WATCH",
            "rating": "BBB+",
            "as_of": (as_of_date() - timedelta(days=2)).isoformat(),
        },
    ]

    p1 = write_csv(out_dir / "fx_mids.csv", fx_rows)
    p2 = write_csv(out_dir / "curves_fibor_sofr_eibor.csv", curves)
    p3 = write_json(out_dir / "cds_credit_spreads.json", {"quotes": cds})
    p4 = write_csv(out_dir / "ratings_feed.csv", ratings)
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2, p3, p4)]


# --- External signals / CSA / credit / ALM ----------------------------------


def _gen_external(sources: Path, counterparties: list[Counterparty]) -> list[str]:
    out_dir = sources / "external_signals"
    bank_y = by_golden(counterparties, "CPTY-BANKY-002")
    rows = [
        {
            "signal_id": "SIG-RATING-BNKY",
            "entity_ref": bank_y.flexcube_id,
            "signal_type": "RATING_DOWNGRADE",
            "old_value": "A-",
            "new_value": "BBB+",
            "source": "EXT_WATCHLIST",
            "observed_at": "2026-12-12T08:00:00Z",
            "ingested_to_flexcube": "N",
        },
        {
            "signal_id": "SIG-NEWS-BNKX",
            "entity_ref": "BNKX",
            "signal_type": "NEWS_WATCH",
            "old_value": "",
            "new_value": "Elevated funding costs noted in regional press",
            "source": "NEWS_WIRE",
            "observed_at": "2026-12-13T16:20:00Z",
            "ingested_to_flexcube": "N",
        },
    ]
    p1 = write_csv(out_dir / "rating_watchlist.csv", rows)
    root = sources.parent
    return [_rel(p1, root)]


def _gen_csa(sources: Path, counterparties: list[Counterparty]) -> list[str]:
    rng = make_rng(SEED, "csa")
    out_dir = sources / "collateral_csa"
    bank_x = by_golden(counterparties, "CPTY-BANKX-001")
    bank_y = by_golden(counterparties, "CPTY-BANKY-002")
    rows = [
        {
            "csa_id": "CSA-BNKX-001",
            "cpty_ref": bank_x.fmc_id,
            "threshold_aed": "",  # DEFECT: missing threshold
            "independent_amount_aed": "",
            "mta_aed": "500000.00",
            "eligible_collateral": "CASH_AED|CASH_USD|UAE_GOVT",
            "margin_held_aed": "5000000.00",
            "valuation_agent": "PARTY_A",
            "as_of": as_of_date().isoformat(),
        },
        {
            "csa_id": "CSA-BNKY-001",
            "cpty_ref": bank_y.fmc_id,
            "threshold_aed": "1000000.00",
            "independent_amount_aed": "0.00",
            "mta_aed": "250000.00",
            "eligible_collateral": "CASH_AED|CASH_USD",
            "margin_held_aed": "1500000.00",
            "valuation_agent": "PARTY_B",
            "as_of": as_of_date().isoformat(),
        },
    ]
    for cpty in counterparties:
        if cpty.role == "bank" and cpty.golden_id.startswith("CPTY-SYN-"):
            rows.append(
                {
                    "csa_id": f"CSA-{cpty.fmc_id}",
                    "cpty_ref": cpty.fmc_id,
                    "threshold_aed": str(money(rng, 250_000, 2_000_000)),
                    "independent_amount_aed": str(money(rng, 0, 500_000)),
                    "mta_aed": str(money(rng, 50_000, 500_000)),
                    "eligible_collateral": "CASH_AED|CASH_USD",
                    "margin_held_aed": str(money(rng, 0, 3_000_000)),
                    "valuation_agent": pick(rng, ("PARTY_A", "PARTY_B")),
                    "as_of": as_of_date().isoformat(),
                }
            )
    p1 = write_csv(out_dir / "csa_schedule.csv", rows)
    root = sources.parent
    return [_rel(p1, root)]


def _gen_credit(sources: Path, sizes: dict[str, int]) -> list[str]:
    rng = make_rng(SEED, "bureau")
    out_dir = sources / "credit_bureau"
    rows = [
        {
            "bureau_ref": "AE-BUREAU-5501",
            "cust_id": "CUST_5501",
            "score": "710",
            "score_as_of": "2026-12-01",  # delayed vs internal
            "delinquency_24m": "0",
            "inquiries_90d": "1",
            "total_debt_aed": "85000.00",
        }
    ]
    for i in range(1, max(5, sizes["applications"] // 2)):
        rows.append(
            {
                "bureau_ref": f"AE-BUREAU-{5600 + i}",
                "cust_id": f"CUST_{5600 + i}",
                "score": str(rng.randint(520, 820)),
                "score_as_of": (as_of_date() - timedelta(days=rng.randint(1, 45))).isoformat(),
                "delinquency_24m": str(rng.randint(0, 3)),
                "inquiries_90d": str(rng.randint(0, 5)),
                "total_debt_aed": str(money(rng, 0, 400_000)),
            }
        )
    # Internal score file with fresher date for hero retail
    internal = [
        {
            "cust_id": "CUST_5501",
            "internal_score": "735",
            "score_as_of": as_of_date().isoformat(),
            "model": "RETAIL_PD_V3",
        }
    ]
    p1 = write_csv(out_dir / "bureau_extract.csv", rows)
    p2 = write_json(out_dir / "internal_scores.json", internal)
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2)]


def _gen_alm(sources: Path, days: list[date], sizes: dict[str, int]) -> list[str]:
    rng = make_rng(SEED, "alm")
    out_dir = sources / "alm"
    nostros = [
        {
            "account": "NOSTRO-AED-001",
            "ccy": "AED",
            "balance": "126250000.00",  # vs GL 125000000 → 1.25M break
            "bank": "Correspondent Gulf",
            "as_of": as_of_date().isoformat(),
        },
        {
            "account": "NOSTRO-USD-001",
            "ccy": "USD",
            "balance": "42000000.00",
            "bank": "Correspondent NY",
            "as_of": as_of_date().isoformat(),
        },
    ]
    ladder = []
    for bucket in ("ON", "1W", "1M", "3M", "6M", "1Y"):
        ladder.append(
            {
                "bucket": bucket,
                "inflow_aed": str(money(rng, 5_000_000, 80_000_000)),
                "outflow_aed": str(money(rng, 5_000_000, 90_000_000)),
                "as_of": as_of_date().isoformat(),
            }
        )
    # Incomplete maturity bucket defect — missing 2Y
    hqla = [
        {
            "asset_id": "HQLA-UAE-001",
            "description": "UAE T-Bill",
            "level": "L1",
            "market_value_aed": "85000000.00",
            "encumbered": "",  # null encumbrance flag
            "as_of": as_of_date().isoformat(),
        },
        {
            "asset_id": "HQLA-USD-001",
            "description": "US Treasury",
            "level": "L1",
            "market_value_aed": str(Decimal("25000000") * USD_AED),
            "encumbered": "N",
            "as_of": as_of_date().isoformat(),
        },
    ]
    payments = []
    for d in days[-min(10, len(days)) :]:
        payments.append(
            {
                "payment_id": f"PAY-{d.strftime('%Y%m%d')}-{rng.randint(100, 999)}",
                "value_date": d.isoformat()
                if rng.random() > 0.1
                else (d + timedelta(days=1)).isoformat(),  # off-by-one
                "direction": pick(rng, ("IN", "OUT")),
                "amount_aed": str(money(rng, 100_000, 15_000_000)),
                "ccy": drift_currency(rng, pick(rng, ("AED", "USD"))),
                "cpty": pick(rng, ("BNKX", "BNKY", "ACME", "INTERNAL")),
            }
        )

    # LCR inputs for ground truth consistency
    lcr = {
        "as_of": as_of_date().isoformat(),
        "hqla_aed": "176825000.00",
        "net_outflows_30d_aed": "145000000.00",
        "lcr_ratio": str((Decimal("176825000") / Decimal("145000000")).quantize(Decimal("0.0001"))),
        "policy_minimum": "1.00",
        "buffer_target": "1.10",
    }

    p1 = write_csv(out_dir / "nostro_balances.csv", nostros)
    p2 = write_csv(out_dir / "maturity_ladder.csv", ladder)
    p3 = write_json(out_dir / "hqla_holdings.json", {"holdings": hqla, "lcr": lcr})
    p4 = write_csv(out_dir / "payment_flows.csv", payments)
    root = sources.parent
    return [_rel(p, root) for p in (p1, p2, p3, p4)]
