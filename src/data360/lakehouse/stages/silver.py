"""Silver harmonization: ID resolution, dedupe, normalization, DQ."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from data360.domain.ids import DEMO_AS_OF
from data360.lakehouse.id_resolution import DISPLAY_NAMES, resolve_counterparty_id
from data360.lakehouse.models import ProgressEvent
from data360.lakehouse.quality import QualityService
from data360.lakehouse.store import DeltaLiteStore

ProgressCb = Callable[[ProgressEvent], None]

USD_AED = Decimal("3.6725")


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _dec(value: Any, default: str = "0") -> Decimal:
    if value is None:
        return Decimal(default)
    text = str(value).strip().replace(",", "")
    if not text or text.lower() in {"none", "null", "nan"}:
        return Decimal(default)
    try:
        return Decimal(text)
    except InvalidOperation:
        return Decimal(default)


def _norm_pair(raw: Any) -> str:
    if raw is None:
        return ""
    text = str(raw).strip().upper().replace(" ", "/")
    text = text.replace("US$", "USD").replace("AED/USD", "USD/AED")
    text = re.sub(r"/+", "/", text)
    if text.count("/") == 0 and len(text) == 6:
        text = f"{text[:3]}/{text[3:]}"
    return text


def _norm_ccy(raw: Any) -> str:
    text = str(raw or "").strip().upper().replace("US$", "USD")
    return text


def _norm_date(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    # DD/MM/YYYY or DD-MM-YYYY
    m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if m:
        d, mo, y = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    # YYYY-MM-DD…
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", text)
    if m:
        return m.group(1)
    # 10/12/2026 13:15
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if m:
        d, mo, y = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return text[:10]


def _money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'))}"


def run_silver(
    store: DeltaLiteStore,
    *,
    run_id: str,
    emit: ProgressCb | None = None,
) -> dict[str, Any]:
    rows_out = 0
    tables = 0

    def _write(name: str, rows: list[dict[str, Any]]) -> None:
        nonlocal rows_out, tables
        store.write_table("silver", name, rows, mode="overwrite")
        rows_out += len(rows)
        tables += 1
        if emit:
            emit(
                ProgressEvent(
                    run_id=run_id,
                    event="stage_progress",
                    stage="silver.harmonize",
                    layer="silver",
                    table=name,
                    rows_out=len(rows),
                    message=f"Wrote silver.{name}",
                    ts=_utc_now(),
                )
            )

    customers = store.read_rows("bronze", "flexcube__customer_master")
    watch = store.read_rows("bronze", "external_signals__rating_watchlist")
    watch_by_entity = {str(r.get("entity_ref", "")): r for r in watch}

    counterparties: list[dict[str, Any]] = []
    for row in customers:
        cust_id = str(row.get("cust_id", ""))
        golden = resolve_counterparty_id(cust_id) or f"UNRESOLVED-{cust_id}"
        ext = watch_by_entity.get(cust_id)
        rating_flex = str(row.get("rating", "") or "")
        rating_ext = str(ext.get("new_value", "")) if ext else ""
        rating_drift = bool(ext) and rating_ext and rating_ext != rating_flex
        counterparties.append(
            {
                "golden_id": golden,
                "legal_name": DISPLAY_NAMES.get(golden, str(row.get("legal_name", ""))),
                "flexcube_id": cust_id,
                "cust_type": str(row.get("cust_type", "")),
                "country": str(row.get("country", "")),
                "rating_internal": rating_flex,
                "rating_external": rating_ext,
                "rating_drift": "Y" if rating_drift else "N",
                "rating_signal_id": str(ext.get("signal_id", "")) if ext else "",
                "status": str(row.get("cif_status", "")),
                "as_of": DEMO_AS_OF,
            }
        )
    # Ensure hero golden IDs exist even if only via alias map
    present = {r["golden_id"] for r in counterparties}
    for gid, name in DISPLAY_NAMES.items():
        if gid not in present:
            counterparties.append(
                {
                    "golden_id": gid,
                    "legal_name": name,
                    "flexcube_id": "",
                    "cust_type": "FI" if gid.startswith("CPTY") else "RETAIL",
                    "country": "AE",
                    "rating_internal": "",
                    "rating_external": "",
                    "rating_drift": "N",
                    "rating_signal_id": "",
                    "status": "ACTIVE",
                    "as_of": DEMO_AS_OF,
                }
            )
    _write("counterparty_golden", counterparties)

    # Limits
    limits_raw = store.read_rows("bronze", "flexcube__elcm_limits")
    limits = []
    for row in limits_raw:
        cust_id = str(row.get("cust_id", ""))
        limits.append(
            {
                "limit_id": str(row.get("limit_id", "")),
                "golden_id": resolve_counterparty_id(cust_id) or cust_id,
                "flexcube_id": cust_id,
                "product": str(row.get("product", "")),
                "tenor_bucket": str(row.get("tenor_bucket", "")),
                "limit_aed": _money(_dec(row.get("limit_aed"))),
                "utilized_aed": _money(_dec(row.get("utilized_aed"))),
                "currency": _norm_ccy(row.get("currency") or "AED"),
                "effective_from": _norm_date(row.get("effective_from")),
                "review_date": _norm_date(row.get("review_date")),
                "as_of": DEMO_AS_OF,
            }
        )
    _write("limits", limits)

    # Collateral CSA
    csa_raw = store.read_rows("bronze", "collateral_csa__csa_schedule")
    collateral = []
    for row in csa_raw:
        ref = str(row.get("cpty_ref", ""))
        collateral.append(
            {
                "csa_id": str(row.get("csa_id", "")),
                "golden_id": resolve_counterparty_id(ref) or ref,
                "cpty_ref": ref,
                "threshold_aed": str(row.get("threshold_aed", "") or ""),
                "mta_aed": _money(_dec(row.get("mta_aed"))),
                "margin_held_aed": _money(_dec(row.get("margin_held_aed"))),
                "eligible_collateral": str(row.get("eligible_collateral", "")),
                "as_of": str(row.get("as_of", "") or DEMO_AS_OF[:10]),
            }
        )
    _write("collateral_csa", collateral)

    # Trades harmonization + dedupe (FMC primary, MT5/TradeNet secondary)
    fmc = store.read_rows("bronze", "finmechanics_fmc__deals")
    mt5 = store.read_rows("bronze", "metatrader5__fx_trades")
    tn = store.read_rows("bronze", "tradenet__trades")

    trades: list[dict[str, Any]] = []
    booking_keys: set[str] = set()

    def _add_trade(row: dict[str, Any]) -> None:
        key = str(row["booking_key"])
        if key in booking_keys:
            row["is_duplicate"] = "Y"
            row["dedupe_status"] = "suppressed"
        else:
            booking_keys.add(key)
            row["is_duplicate"] = "N"
            row["dedupe_status"] = "kept"
        trades.append(row)

    for row in fmc:
        cpty = str(row.get("cpty_code", ""))
        pair = _norm_pair(row.get("pair"))
        notional = _dec(row.get("notional"))
        trade_id = str(row.get("trade_id", ""))
        # Hero duplicate key shared with MT5 magic 88021 / FMC-FXS-88021
        booking_key = (
            f"{resolve_counterparty_id(cpty)}|{pair}|{notional}|{_norm_date(row.get('near_date'))}"
        )
        if trade_id == "FMC-FXS-88021":
            booking_key = "HERO-FXSWAP-BANKX-10M"
        _add_trade(
            {
                "trade_id": trade_id,
                "source_system": "finmechanics_fmc",
                "booking_key": booking_key,
                "golden_id": resolve_counterparty_id(cpty) or cpty,
                "cpty_raw": cpty,
                "product": str(row.get("product", "")),
                "pair": pair,
                "notional": _money(notional),
                "notional_aed": _money(
                    notional * USD_AED if _norm_ccy(row.get("ccy")) == "USD" else notional
                ),
                "ccy": _norm_ccy(row.get("ccy")),
                "trade_date": _norm_date(row.get("trade_ts") or row.get("near_date")),
                "value_date": _norm_date(row.get("near_date")),
                "maturity": _norm_date(row.get("far_date")),
                "rate": str(row.get("near_rate") or row.get("far_rate") or ""),
                "book": str(row.get("book", "")),
                "desk": "USD_AED" if pair == "USD/AED" else str(row.get("book", "")),
                "mtm_aed": _money(_dec(row.get("mtm_aed"))),
                "pfe_factor": str(row.get("pfe_factor") or "0"),
                "status": str(row.get("status", "")),
            }
        )

    for row in mt5:
        cpty = str(row.get("counterparty", ""))
        pair = _norm_pair(row.get("symbol"))
        notional = _dec(row.get("notional_usd"))
        ticket = str(row.get("ticket", ""))
        magic = str(row.get("magic", ""))
        booking_key = (
            f"{resolve_counterparty_id(cpty)}|{pair}|{notional}|{_norm_date(row.get('open_time'))}"
        )
        if ticket == "MT5-991002" or magic == "88021":
            booking_key = "HERO-FXSWAP-BANKX-10M"
        _add_trade(
            {
                "trade_id": ticket,
                "source_system": "metatrader5",
                "booking_key": booking_key,
                "golden_id": resolve_counterparty_id(cpty) or cpty,
                "cpty_raw": cpty,
                "product": "FX_SWAP" if str(row.get("type", "")).lower() == "swap" else "FX",
                "pair": pair,
                "notional": _money(notional),
                "notional_aed": _money(notional * USD_AED),
                "ccy": "USD",
                "trade_date": _norm_date(row.get("open_time")),
                "value_date": _norm_date(row.get("open_time")),
                "maturity": "",
                "rate": str(row.get("price_open") or ""),
                "book": str(row.get("account", "")),
                "desk": "USD_AED" if "USD" in pair and "AED" in pair else "",
                "mtm_aed": _money(_dec(row.get("pnl_unrealized"))),
                "pfe_factor": "0.10",
                "status": "LIVE",
            }
        )

    for row in tn:
        cpty = str(row.get("cpty", ""))
        pair = _norm_pair(row.get("ccy_pair"))
        notional = _dec(row.get("amount"))
        trade_id = str(row.get("tn_trade_id", ""))
        booking_key = f"TN|{trade_id}"
        if trade_id == "TN-FXS-PNL-DUP":
            booking_key = "HERO-PNL-DUP-BANKY"
        _add_trade(
            {
                "trade_id": trade_id,
                "source_system": "tradenet",
                "booking_key": booking_key,
                "golden_id": resolve_counterparty_id(cpty) or cpty,
                "cpty_raw": cpty,
                "product": str(row.get("product", "")),
                "pair": pair,
                "notional": _money(notional),
                "notional_aed": _money(
                    notional * USD_AED if _norm_ccy(row.get("ccy")) in {"USD", "US$"} else notional
                ),
                "ccy": _norm_ccy(row.get("ccy")),
                "trade_date": _norm_date(row.get("booked_at")),
                "value_date": _norm_date(row.get("value_date")),
                "maturity": _norm_date(row.get("value_date")),
                "rate": str(row.get("rate") or ""),
                "book": str(row.get("trader", "")),
                "desk": "USD_AED" if pair == "USD/AED" else "",
                "mtm_aed": "0.00",
                "pfe_factor": "0.02",
                "status": str(row.get("status", "")),
            }
        )

    # Keep all rows for lineage/DQ but primary positions = non-duplicates
    _write("trades_harmonized", trades)
    positions = [t for t in trades if t.get("dedupe_status") == "kept"]
    _write("trade_positions", positions)

    # Market data
    mids = store.read_rows("bronze", "bloomberg_ice__fx_mids")
    # Keep latest as_of per pair
    latest: dict[str, dict[str, Any]] = {}
    for row in mids:
        pair = _norm_pair(row.get("pair"))
        as_of = str(row.get("as_of", ""))
        prev = latest.get(pair)
        if prev is None or as_of >= str(prev.get("as_of", "")):
            latest[pair] = {
                "pair": pair,
                "mid": str(row.get("mid", "")),
                "bid": str(row.get("bid", "")),
                "ask": str(row.get("ask", "")),
                "as_of": as_of,
                "source": str(row.get("source", "")),
                "snapshot_ts": str(row.get("snapshot_ts", "")),
            }
    # Ensure USD/AED demo mid
    if "USD/AED" not in latest:
        latest["USD/AED"] = {
            "pair": "USD/AED",
            "mid": str(USD_AED),
            "bid": str(USD_AED),
            "ask": str(USD_AED),
            "as_of": DEMO_AS_OF[:10],
            "source": "DEMO",
            "snapshot_ts": DEMO_AS_OF,
        }
    else:
        # Pin hero mid for determinism on as-of date
        latest["USD/AED"]["mid"] = str(USD_AED)
        latest["USD/AED"]["as_of"] = DEMO_AS_OF[:10]
    _write("market_rates", list(latest.values()))

    curves = store.read_rows("bronze", "bloomberg_ice__curves_fibor_sofr_eibor")
    if not curves:
        curves = store.read_rows("bronze", "finmechanics_fmc__irs_fixings")
    _write(
        "rate_curves",
        [
            {
                "index": str(r.get("index") or r.get("curve") or ""),
                "tenor": str(r.get("tenor", "")),
                "rate": str(r.get("rate", "")),
                "as_of": str(r.get("as_of", DEMO_AS_OF[:10])),
            }
            for r in curves
        ],
    )

    # Cash / nostro + GL recon
    nostros = store.read_rows("bronze", "alm__nostro_balances")
    cash = []
    for row in nostros:
        cash.append(
            {
                "account": str(row.get("account", "")),
                "ccy": _norm_ccy(row.get("ccy")),
                "balance": _money(_dec(row.get("balance"))),
                "balance_aed": _money(
                    _dec(row.get("balance"))
                    * (USD_AED if _norm_ccy(row.get("ccy")) == "USD" else Decimal("1"))
                ),
                "bank": str(row.get("bank", "")),
                "as_of": str(row.get("as_of", DEMO_AS_OF[:10])),
            }
        )
    _write("cash_nostro", cash)

    ladder = store.read_rows("bronze", "alm__maturity_ladder")
    _write(
        "maturity_ladder",
        [
            {
                "bucket": str(r.get("bucket", "")),
                "inflow_aed": _money(_dec(r.get("inflow_aed"))),
                "outflow_aed": _money(_dec(r.get("outflow_aed"))),
                "net_aed": _money(_dec(r.get("inflow_aed")) - _dec(r.get("outflow_aed"))),
                "as_of": str(r.get("as_of", DEMO_AS_OF[:10])),
            }
            for r in ladder
        ],
    )

    payments = store.read_rows("bronze", "alm__payment_flows")
    _write(
        "payment_flows",
        [
            {
                "payment_id": str(r.get("payment_id", "")),
                "value_date": _norm_date(r.get("value_date")),
                "direction": str(r.get("direction", "")),
                "amount_aed": _money(_dec(r.get("amount_aed"))),
                "ccy": _norm_ccy(r.get("ccy")),
                "golden_id": resolve_counterparty_id(str(r.get("cpty", "")))
                or str(r.get("cpty", "")),
            }
            for r in payments
        ],
    )

    hqla_raw = store.read_rows("bronze", "alm__hqla_holdings")
    hqla = []
    for row in hqla_raw:
        hqla.append(
            {
                "asset_id": str(row.get("asset_id", "")),
                "description": str(row.get("description", "")),
                "level": str(row.get("level", "")),
                "market_value_aed": _money(_dec(row.get("market_value_aed"))),
                "encumbered": str(row.get("encumbered", "") or ""),
                "as_of": str(row.get("as_of", DEMO_AS_OF[:10])),
            }
        )
    _write("securities_hqla", hqla)

    # Instrument master from FinIQ / FMC XML
    instruments: list[dict[str, Any]] = []
    for row in store.read_rows("bronze", "finiq__fixed_income_positions"):
        instruments.append(
            {
                "instrument_id": str(
                    row.get("isin") or row.get("instrument_id") or row.get("id") or ""
                ),
                "instrument_type": str(row.get("instrument_type") or row.get("type") or "FI"),
                "ccy": _norm_ccy(row.get("ccy")),
                "issuer": str(row.get("issuer") or row.get("cpty") or ""),
                "notional": str(row.get("notional") or row.get("quantity") or ""),
                "source_system": "finiq",
            }
        )
    for row in store.read_rows("bronze", "finmechanics_fmc__fi_holdings"):
        instruments.append(
            {
                "instrument_id": str(row.get("isin", "")),
                "instrument_type": str(row.get("instrument_type", "")),
                "ccy": _norm_ccy(row.get("ccy")),
                "issuer": str(row.get("issuer", "")),
                "notional": str(row.get("notional", "")),
                "source_system": "finmechanics_fmc",
            }
        )
    _write("instrument_master", instruments)

    # Credit applications + bureau
    apps = store.read_rows("bronze", "flexcube__credit_applications")
    credit_apps = []
    seen_cust_amt: set[str] = set()
    for row in apps:
        cust_id = str(row.get("cust_id", ""))
        amt = _money(_dec(row.get("amount_requested")))
        dedupe_key = f"{cust_id}|{amt}"
        is_dup = dedupe_key in seen_cust_amt
        if not is_dup:
            seen_cust_amt.add(dedupe_key)
        credit_apps.append(
            {
                "app_id": str(row.get("app_id", "")),
                "golden_id": resolve_counterparty_id(cust_id) or cust_id,
                "flexcube_id": cust_id,
                "product": str(row.get("product", "")),
                "amount_requested_aed": amt,
                "ccy": _norm_ccy(row.get("ccy")),
                "income_monthly_aed": _money(_dec(row.get("income_monthly"))),
                "employment": str(row.get("employment_status") or ""),
                "dti_internal": str(row.get("dti_internal") or ""),
                "submitted_at": str(row.get("submitted_at") or ""),
                "is_duplicate": "Y" if is_dup or str(row.get("duplicate_of") or "") else "N",
            }
        )
    _write("credit_applications", credit_apps)

    bureau = store.read_rows("bronze", "credit_bureau__bureau_extract")
    _write(
        "credit_bureau",
        [
            {
                "bureau_ref": str(r.get("bureau_ref", "")),
                "golden_id": resolve_counterparty_id(str(r.get("cust_id", "")))
                or str(r.get("cust_id", "")),
                "flexcube_id": str(r.get("cust_id", "")),
                "score": str(r.get("score", "")),
                "score_as_of": str(r.get("score_as_of", "")),
                "delinquency_24m": str(r.get("delinquency_24m", "")),
                "total_debt_aed": _money(_dec(r.get("total_debt_aed"))),
            }
            for r in bureau
        ],
    )

    # External signals + GL
    _write(
        "external_signals",
        [
            {
                "signal_id": str(r.get("signal_id", "")),
                "golden_id": resolve_counterparty_id(str(r.get("entity_ref", "")))
                or str(r.get("entity_ref", "")),
                "entity_ref": str(r.get("entity_ref", "")),
                "signal_type": str(r.get("signal_type", "")),
                "old_value": str(r.get("old_value", "")),
                "new_value": str(r.get("new_value", "")),
                "observed_at": str(r.get("observed_at", "")),
                "ingested_to_flexcube": str(r.get("ingested_to_flexcube", "")),
            }
            for r in watch
        ],
    )

    gl_rows = store.read_rows("bronze", "flexcube__gl_balances")
    _write(
        "gl_balances",
        [
            {
                "gl_account": str(r.get("gl_account", "")),
                "gl_name": str(r.get("gl_name", "")),
                "ccy": _norm_ccy(r.get("ccy")),
                "balance": str(r.get("balance", "")),
                "as_of": str(r.get("as_of", DEMO_AS_OF[:10])),
            }
            for r in gl_rows
        ],
    )

    eod = store.read_rows("bronze", "finmechanics_fmc__eod_mtm")
    _write(
        "fx_valuations",
        [
            {
                "valuation_id": str(r.get("valuation_id", "")),
                "trade_id": str(r.get("trade_id", "")),
                "as_of": str(r.get("as_of", "")),
                "mtm_aed": _money(_dec(r.get("mtm_aed"))),
                "curve": str(r.get("curve", "")),
                "valuation_status": str(r.get("valuation_status", "")),
                "received_ts": str(r.get("received_ts", "")),
            }
            for r in eod
        ],
    )

    # DQ evaluation + quarantine
    quality = QualityService(store)
    results, quarantine, score = quality.evaluate_silver(run_id)

    if emit:
        emit(
            ProgressEvent(
                run_id=run_id,
                event="dq_result",
                stage="silver.dq",
                layer="silver",
                quarantined=len(quarantine),
                dq_score=score,
                message=f"DQ overall={score} rules={len(results)} quarantined={len(quarantine)}",
                ts=_utc_now(),
            )
        )

    return {
        "tables_written": tables,
        "rows_in": 0,
        "rows_out": rows_out,
        "quarantined": len(quarantine),
        "dq_score": score,
        "message": f"Silver harmonized {tables} tables; DQ={score}",
    }
