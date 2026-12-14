"""Deterministic Mashreq BI fixtures aligned to WS-A hero_scenarios.json."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from data360.bi.ground_truth import fx_usd_aed, load_hero_scenarios, scenario
from data360.bi.models import (
    AlertItem,
    FilterOptions,
    FreshnessInfo,
    MetricDetail,
    ReportsCatalog,
    SavedReport,
    SeriesPoint,
    TodayDashboard,
    TrustBadge,
    UseCaseDashboard,
)
from data360.domain.bi import DashboardTile
from data360.domain.chat import MetricValue
from data360.domain.ids import DEMO_AS_OF, USE_CASE_CONTEXT, UseCaseId

AS_OF = DEMO_AS_OF
REFRESH = "2026-12-14T06:15:00Z"


def _freshness() -> FreshnessInfo:
    return FreshnessInfo(
        as_of=AS_OF,
        last_refresh=REFRESH,
        lag_minutes=12,
        source_label="Gold · certified data products",
        status="fresh",
    )


def _metric(
    mid: str,
    label: str,
    value: str,
    unit: str = "money",
    *,
    currency: str | None = None,
    dp_id: str | None = None,
    formula_id: str | None = None,
) -> MetricValue:
    return MetricValue(
        id=mid,
        label=label,
        value=value,
        unit=unit,
        currency=currency,
        as_of=AS_OF,
        dp_id=dp_id,
        formula_id=formula_id,
    )


def _dec(value: str | int | float | Decimal) -> Decimal:
    return Decimal(str(value))


def _lcr_headroom(lcr: str, buffer_target: str) -> str:
    return f"{(_dec(lcr) - _dec(buffer_target)):.4f}"


COMMON_FILTERS = FilterOptions(
    dates=["2026-12-14", "2026-12-13", "2026-12-07"],
    desks=["FX Spot", "FX Swaps", "Money Markets", "Credit", "ALM"],
    currencies=["AED", "USD", "EUR", "GBP", "SAR", "INR"],
    counterparties=[
        "Gulf Horizon Bank (Bank X)",
        "Emirates Pearl Bank (Bank Y)",
        "Acme Trading LLC",
        "Retail applicant CUST-RET-5501",
    ],
)


def today_dashboard() -> TodayDashboard:
    cpty = scenario(UseCaseId.CPTY_LIMIT.value)
    credit = scenario(UseCaseId.CREDIT_DECISION.value)
    funding = scenario(UseCaseId.FUNDING_LIQUIDITY.value)
    fx = scenario(UseCaseId.FX_DAILY_PNL.value)

    cpty_exp = cpty["expected"]
    cpty_in = cpty["inputs"]
    fund_in = funding["inputs"]
    fund_exp = funding["expected"]
    fx_exp = fx["expected"]
    fx_in = fx["inputs"]

    util = str(cpty_exp["limit_utilization"])
    headroom = str(cpty_exp["available_headroom_aed"])
    daily_pnl = str(fx_exp["daily_pnl_aed"])
    lcr = str(fund_exp["lcr_ratio"])
    nostro = str(fund_in["nostro_aed"])

    tiles = [
        DashboardTile(
            use_case_id=UseCaseId.CPTY_LIMIT.value,
            title="Counterparty limits",
            subtitle="Gulf Horizon Bank (Bank X)",
            primary_metric=_metric(
                "cpty_util",
                "Limit utilisation",
                util,
                "ratio",
                dp_id="DP-LIMIT-MASTER",
                formula_id="F-CPTY-UTIL",
            ),
            status="amber",
            href="/b/counterparty-limits",
            delta_label=f"Early-warning · {util} of AED {cpty_in['limit_aed']}",
            secondary_metrics=[
                _metric(
                    "cpty_headroom",
                    "Headroom",
                    headroom,
                    currency="AED",
                    dp_id="DP-TRADE-POSITIONS",
                ),
            ],
        ),
        DashboardTile(
            use_case_id=UseCaseId.CREDIT_DECISION.value,
            title="Credit decisions",
            subtitle="Personal loan pipeline",
            primary_metric=_metric(
                "credit_pipeline",
                "In review",
                "7",
                "count",
                dp_id="DP-APPLICATION",
            ),
            status="amber",
            href="/b/credit",
            delta_label=(
                f"{credit['application_id']} → {credit['expected']['decision']} "
                "(missing employment)"
            ),
            secondary_metrics=[
                _metric("credit_approve_rate", "Approve rate (7d)", "0.61", "ratio"),
            ],
        ),
        DashboardTile(
            use_case_id=UseCaseId.FUNDING_LIQUIDITY.value,
            title="Funding & liquidity",
            subtitle="AED book · overnight horizon",
            primary_metric=_metric(
                "funding_gap",
                "AED nostro cash",
                nostro,
                currency="AED",
                dp_id="DP-CASH-NOSTRO",
                formula_id="F-NET-CASH",
            ),
            status="ok",
            href="/b/funding",
            delta_label=f"LCR {lcr} · {fund_exp['action']}",
            secondary_metrics=[
                _metric(
                    "lcr_headroom",
                    "LCR vs buffer",
                    _lcr_headroom(lcr, str(fund_in["buffer_target"])),
                    "ratio",
                    dp_id="DP-SECURITIES-HQLA",
                ),
            ],
        ),
        DashboardTile(
            use_case_id=UseCaseId.FX_DAILY_PNL.value,
            title="FX daily PnL",
            subtitle="FX_DESK_DXB · USD/AED",
            primary_metric=_metric(
                "fx_pnl",
                "Daily PnL",
                daily_pnl,
                currency="AED",
                dp_id="DP-FX-DAILY-PNL",
                formula_id="F-DAILY-PNL",
            ),
            status="amber",
            href="/b/fx-pnl",
            delta_label="USD/AED desk drove the move · recon break suspected",
            secondary_metrics=[
                _metric(
                    "fx_realized",
                    "Realized",
                    str(fx_in["realized_pnl_aed"]),
                    currency="AED",
                ),
                _metric(
                    "fx_unrealized",
                    "Unrealized MTM",
                    str(fx_in["unrealized_mtm_change_aed"]),
                    currency="AED",
                ),
            ],
        ),
    ]

    return TodayDashboard(
        as_of=AS_OF,
        tiles=tiles,
        headline_metrics=[
            _metric(
                "treasury_aum_proxy",
                "Treasury book notional",
                "12.4",
                "string",
                currency="AED bn",
            ),
            _metric("open_breaches", "Open limit breaches", "0", "count"),
            _metric("amber_alerts", "Early warnings", "3", "count"),
            _metric("dq_score", "Avg gold quality", "0.94", "ratio"),
            _metric("contexts_live", "Live contexts", "4", "count"),
            _metric(
                "usd_aed",
                "USD/AED fix",
                fx_usd_aed(),
                "string",
                dp_id="DP-MARKET-DATA",
            ),
        ],
        trends=[
            SeriesPoint(t="2026-12-08", value="0.7400", series="Bank X utilisation"),
            SeriesPoint(t="2026-12-09", value="0.7500", series="Bank X utilisation"),
            SeriesPoint(t="2026-12-10", value="0.7600", series="Bank X utilisation"),
            SeriesPoint(t="2026-12-11", value="0.7700", series="Bank X utilisation"),
            SeriesPoint(t="2026-12-12", value="0.7800", series="Bank X utilisation"),
            SeriesPoint(
                t="2026-12-13",
                value=str(cpty_in["utilization_before"]),
                series="Bank X utilisation",
            ),
            SeriesPoint(t="2026-12-14", value=util, series="Bank X utilisation"),
            SeriesPoint(t="2026-12-08", value="310000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-09", value="-180000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-10", value="540000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-11", value="220000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-12", value="-450000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-13", value="190000.00", series="FX daily PnL"),
            SeriesPoint(t="2026-12-14", value=daily_pnl, series="FX daily PnL"),
            SeriesPoint(t="2026-12-08", value="118000000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-09", value="120500000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-10", value="122000000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-11", value="123800000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-12", value="124500000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-13", value="125400000.00", series="AED nostro"),
            SeriesPoint(t="2026-12-14", value=nostro, series="AED nostro"),
        ],
        alerts=[
            AlertItem(
                id="al-cpty-1",
                severity="amber",
                title="Bank X early-warning",
                detail=(
                    f"Utilisation {util} — refer before booking new USD 10M FX swap "
                    f"(headroom AED {headroom})."
                ),
                href="/b/counterparty-limits",
                use_case_id=UseCaseId.CPTY_LIMIT.value,
            ),
            AlertItem(
                id="al-fx-1",
                severity="amber",
                title="FX PnL move",
                detail=(
                    f"Daily PnL {daily_pnl} AED; {fx_exp['recon_status'].replace('_', ' ')}."
                ),
                href="/b/fx-pnl",
                use_case_id=UseCaseId.FX_DAILY_PNL.value,
            ),
            AlertItem(
                id="al-credit-1",
                severity="amber",
                title="Credit refer — missing employment",
                detail=(
                    f"{credit['application_id']} for {credit['customer_id']}: "
                    f"{credit['expected']['decision']}."
                ),
                href="/b/credit",
                use_case_id=UseCaseId.CREDIT_DECISION.value,
            ),
            AlertItem(
                id="al-fund-1",
                severity="info",
                title="AED surplus at maturity",
                detail=(
                    f"LCR {lcr} above buffer — {fund_exp['action']}. "
                    f"Nostro/GL break AED {fund_in['nostro_gl_break_aed']}."
                ),
                href="/b/funding",
                use_case_id=UseCaseId.FUNDING_LIQUIDITY.value,
            ),
        ],
        trust=[
            TrustBadge(
                dp_id="DP-LIMIT-MASTER",
                name="Limit master",
                certification="certified",
                quality_score="0.96",
                context_id="CTX-CPTY-LIMIT-001",
                context_name="Counterparty limit context",
                owner="Risk Data",
            ),
            TrustBadge(
                dp_id="DP-FX-DAILY-PNL",
                name="FX daily PnL",
                certification="certified",
                quality_score="0.93",
                context_id="CTX-FX-DAILY-PNL-001",
                context_name="FX daily PnL context",
                owner="Treasury Finance",
            ),
            TrustBadge(
                dp_id="DP-CASH-NOSTRO",
                name="Cash & nostro",
                certification="certified",
                quality_score="0.95",
                context_id="CTX-FUNDING-LIQUIDITY-001",
                context_name="Funding & liquidity context",
                owner="ALM",
            ),
            TrustBadge(
                dp_id="DP-APPLICATION",
                name="Credit applications",
                certification="provisional",
                quality_score="0.91",
                context_id="CTX-CREDIT-DECISION-001",
                context_name="Credit decision context",
                owner="Retail Credit",
            ),
        ],
        freshness=_freshness(),
        data_source="fixture",
        narrative=(
            "Treasury Today — four certified use-case views on gold data products, "
            "numbers locked to WS-A hero_scenarios ground truth."
        ),
    )


def counterparty_dashboard() -> UseCaseDashboard:
    uc = UseCaseId.CPTY_LIMIT
    sc = scenario(uc.value)
    inp = sc["inputs"]
    exp = sc["expected"]
    proposed = sc["proposed_trade"]
    util = str(exp["limit_utilization"])
    headroom = str(exp["available_headroom_aed"])
    exposure = str(exp["net_exposure_after_aed"])
    limit = str(inp["limit_aed"])
    collateral = str(inp["collateral_aed"])

    return UseCaseDashboard(
        use_case_id=uc.value,
        title="Counterparty exposure & limits",
        as_of=AS_OF,
        context_id=USE_CASE_CONTEXT[uc],
        status="amber",
        data_source="fixture",
        metrics=[
            _metric("cpty_util", "Bank X utilisation", util, "ratio", dp_id="DP-LIMIT-MASTER"),
            _metric("cpty_limit", "Limit", limit, currency="AED", dp_id="DP-LIMIT-MASTER"),
            _metric(
                "cpty_exposure",
                "Net exposure (after proposed)",
                exposure,
                currency="AED",
                dp_id="DP-TRADE-POSITIONS",
                formula_id="F-CPTY-EXPOSURE",
            ),
            _metric("cpty_headroom", "Available headroom", headroom, currency="AED"),
            _metric(
                "cpty_collateral",
                "Collateral",
                collateral,
                currency="AED",
                dp_id="DP-COLLATERAL-CSA",
            ),
            _metric(
                "cpty_util_before",
                "Utilisation before deal",
                str(inp["utilization_before"]),
                "ratio",
            ),
        ],
        series=[
            SeriesPoint(t="Gulf Horizon (Bank X)", value=exposure, series="exposure"),
            SeriesPoint(t="Emirates Pearl (Bank Y)", value="18500000.00", series="exposure"),
            SeriesPoint(t="Acme Trading LLC", value="7200000.00", series="exposure"),
            SeriesPoint(t="Gulf Horizon (Bank X)", value=limit, series="limit"),
            SeriesPoint(t="Emirates Pearl (Bank Y)", value="40000000.00", series="limit"),
            SeriesPoint(t="Acme Trading LLC", value="15000000.00", series="limit"),
            SeriesPoint(t="2026-12-08", value="0.7400", series="utilisation"),
            SeriesPoint(t="2026-12-09", value="0.7500", series="utilisation"),
            SeriesPoint(t="2026-12-10", value="0.7600", series="utilisation"),
            SeriesPoint(t="2026-12-11", value="0.7700", series="utilisation"),
            SeriesPoint(t="2026-12-12", value="0.7800", series="utilisation"),
            SeriesPoint(
                t="2026-12-13",
                value=str(inp["utilization_before"]),
                series="utilisation",
            ),
            SeriesPoint(t="2026-12-14", value=util, series="utilisation"),
        ],
        tables={
            "counterparties": [
                {
                    "cpty_id": sc["counterparty_golden_id"],
                    "name": "Gulf Horizon Bank (Bank X)",
                    "aliases": " · ".join(sc["aliases"]),
                    "limit_aed": limit,
                    "exposure_aed": exposure,
                    "utilisation": util,
                    "headroom_aed": headroom,
                    "status": "amber",
                    "csa": "Two-way CSA · TH 5M AED",
                },
                {
                    "cpty_id": "CPTY-BANKY-002",
                    "name": "Emirates Pearl Bank (Bank Y)",
                    "aliases": "CUST_9910 · BANK_Y",
                    "limit_aed": "40000000.00",
                    "exposure_aed": "18500000.00",
                    "utilisation": "0.4625",
                    "headroom_aed": "21500000.00",
                    "status": "ok",
                    "csa": "One-way CSA · TH 3M AED",
                },
                {
                    "cpty_id": "CPTY-CORP-ACME-010",
                    "name": "Acme Trading LLC",
                    "aliases": "CUST_4402 · ACME_LLC",
                    "limit_aed": "15000000.00",
                    "exposure_aed": "7200000.00",
                    "utilisation": "0.4800",
                    "headroom_aed": "7800000.00",
                    "status": "ok",
                    "csa": "Corporate ISDA · TH 1M AED",
                },
            ],
            "early_warnings": [
                {
                    "id": "ew-1",
                    "cpty": "Gulf Horizon Bank (Bank X)",
                    "rule": "R1 utilisation ≥ 80% (enterprise refer band)",
                    "kp_id": "KP-CPTY-LIMIT-HEADROOM",
                    "action": "Refer to credit officer",
                },
                {
                    "id": "ew-2",
                    "cpty": "Gulf Horizon Bank (Bank X)",
                    "rule": "Desk note 85% must not override enterprise 80%",
                    "kp_id": "KP-CPTY-LIMIT-HEADROOM",
                    "action": "Conflict CONF-LIMIT-THRESHOLD",
                },
            ],
            "collateral": [
                {
                    "cpty": "Gulf Horizon Bank (Bank X)",
                    "csa_type": "Two-way",
                    "threshold_aed": "5000000.00",
                    "mta_aed": "500000.00",
                    "posted_aed": collateral,
                    "received_aed": "0.00",
                    "status": "Within CSA",
                },
                {
                    "cpty": "Emirates Pearl Bank (Bank Y)",
                    "csa_type": "One-way (we post)",
                    "threshold_aed": "3000000.00",
                    "mta_aed": "250000.00",
                    "posted_aed": "0.00",
                    "received_aed": "0.00",
                    "status": "Within threshold",
                },
            ],
        },
        cards={
            "precheck": {
                "title": "New-deal pre-check",
                "proposed": (
                    f"{proposed['product']} {proposed['pair']} "
                    f"USD {proposed['notional_usd']} "
                    f"(AED {proposed['notional_aed']}) with Bank X"
                ),
                "question": sc["question"],
                "projected_util": util,
                "exposure_after_aed": exposure,
                "headroom_aed": headroom,
                "decision": exp["decision"],
                "summary": exp["decision_rationale"],
                "kp_ids": exp["kp_ids"],
                "dp_ids": exp["dp_ids"],
                "duplicate_raw_ids": proposed.get("duplicate_raw_ids", []),
                "usd_aed": fx_usd_aed(),
            }
        },
        alerts=[
            AlertItem(
                id="al-cpty-1",
                severity="amber",
                title="Early-warning on Bank X",
                detail=f"Utilisation {util} of AED {limit} limit → {exp['decision']}.",
                href="/b/counterparty-limits",
            )
        ],
        trust=[
            TrustBadge(
                dp_id="DP-LIMIT-MASTER",
                name="Limit master",
                certification="certified",
                quality_score="0.96",
                context_id="CTX-CPTY-LIMIT-001",
                context_name="Counterparty limit context",
            ),
            TrustBadge(
                dp_id="DP-TRADE-POSITIONS",
                name="Trade positions",
                certification="certified",
                quality_score="0.94",
                context_id="CTX-CPTY-LIMIT-001",
            ),
            TrustBadge(
                dp_id="DP-COLLATERAL-CSA",
                name="Collateral & CSA",
                certification="certified",
                quality_score="0.92",
                context_id="CTX-CPTY-LIMIT-001",
            ),
        ],
        freshness=_freshness(),
        filters=COMMON_FILTERS,
        ask_prompt=sc["question"],
    )


def credit_dashboard() -> UseCaseDashboard:
    uc = UseCaseId.CREDIT_DECISION
    sc = scenario(uc.value)
    inp = sc["inputs"]
    exp = sc["expected"]
    decision = str(exp["decision"])

    return UseCaseDashboard(
        use_case_id=uc.value,
        title="Credit decisions",
        as_of=AS_OF,
        context_id=USE_CASE_CONTEXT[uc],
        status="amber",
        data_source="fixture",
        metrics=[
            _metric("credit_pipeline", "In review", "7", "count", dp_id="DP-APPLICATION"),
            _metric("credit_approved_today", "Approved today", "4", "count"),
            _metric("credit_declined_today", "Declined today", "2", "count"),
            _metric("credit_referred", "Referred", "3", "count"),
            _metric("credit_exceptions", "Exceptions queue", "2", "count"),
            _metric(
                "credit_hero_dti",
                "Hero app DTI",
                str(inp["dti_internal"]),
                "ratio",
                formula_id="F-DTI",
            ),
        ],
        series=[
            SeriesPoint(t="Approved", value="12", series="7d outcomes"),
            SeriesPoint(t="Declined", value="5", series="7d outcomes"),
            SeriesPoint(t="Referred", value="8", series="7d outcomes"),
            SeriesPoint(t="Mon", value="3", series="decisions"),
            SeriesPoint(t="Tue", value="4", series="decisions"),
            SeriesPoint(t="Wed", value="5", series="decisions"),
            SeriesPoint(t="Thu", value="2", series="decisions"),
            SeriesPoint(t="Fri", value="6", series="decisions"),
            SeriesPoint(t="Sat", value="1", series="decisions"),
            SeriesPoint(t="Sun", value="2", series="decisions"),
        ],
        tables={
            "pipeline": [
                {
                    "app_id": sc["application_id"],
                    "customer": sc["customer_id"],
                    "product": "Personal loan",
                    "amount_aed": str(inp["amount_aed"]),
                    "bureau_score": str(inp["bureau_score"]),
                    "internal_score": str(inp["internal_score"]),
                    "dti": str(inp["dti_internal"]),
                    "employment_status": inp["employment_status"],
                    "decision": decision,
                    "policy_hits": "Employment missing → manual review",
                },
                {
                    "app_id": "APP-8812",
                    "customer": "CUST-RET-8812",
                    "product": "Personal loan",
                    "amount_aed": "250000.00",
                    "bureau_score": "640",
                    "internal_score": "655",
                    "dti": "0.52",
                    "employment_status": "employed",
                    "decision": "decline",
                    "policy_hits": "DTI>0.45; Score<680",
                },
                {
                    "app_id": "APP-9020",
                    "customer": "CUST-RET-9020",
                    "product": "Personal loan",
                    "amount_aed": "120000.00",
                    "bureau_score": "735",
                    "internal_score": "740",
                    "dti": "0.29",
                    "employment_status": "employed",
                    "decision": "approve",
                    "policy_hits": "All clear",
                },
                {
                    "app_id": "APP-7744",
                    "customer": "CUST-RET-7744",
                    "product": "Personal loan",
                    "amount_aed": "95000.00",
                    "bureau_score": "701",
                    "internal_score": "708",
                    "dti": "0.36",
                    "employment_status": "employed",
                    "decision": "refer",
                    "policy_hits": "Document mismatch",
                },
            ],
            "policy_hits": [
                {"rule": "R-SCORE-680", "kp_id": "KP-CREDIT-RISK-THRESHOLDS", "hits_7d": "9"},
                {"rule": "R-DTI-045", "kp_id": "KP-CREDIT-RISK-THRESHOLDS", "hits_7d": "5"},
                {
                    "rule": "R-EMPLOYMENT-REQUIRED",
                    "kp_id": "KP-CREDIT-DECISION",
                    "hits_7d": "1",
                },
                {
                    "rule": "R-MANUAL-REVIEW",
                    "kp_id": "KP-CREDIT-EXCEPTION-MANUAL-REVIEW",
                    "hits_7d": "3",
                },
            ],
            "exceptions": [
                {
                    "app_id": sc["application_id"],
                    "reason": "employment_status missing",
                    "owner": "Credit Ops",
                    "age_hours": "4",
                    "status": "awaiting supervisor",
                },
                {
                    "app_id": "APP-7744",
                    "reason": "KYC document mismatch",
                    "owner": "Credit Ops",
                    "age_hours": "18",
                    "status": "awaiting documents",
                },
            ],
        },
        cards={
            "explain_decision": {
                "app_id": sc["application_id"],
                "customer_id": sc["customer_id"],
                "flexcube_id": sc["flexcube_id"],
                "decision": decision,
                "question": sc["question"],
                "summary": exp["decision_rationale"],
                "kp_ids": exp["kp_ids"],
                "metrics": [
                    {"label": "Amount", "value": f"{inp['amount_aed']} AED"},
                    {"label": "Bureau score", "value": str(inp["bureau_score"])},
                    {"label": "Internal score", "value": str(inp["internal_score"])},
                    {"label": "DTI", "value": str(inp["dti_internal"])},
                    {"label": "Employment", "value": "missing"},
                    {"label": "Income (monthly)", "value": f"{inp['income_monthly_aed']} AED"},
                ],
            }
        },
        alerts=[
            AlertItem(
                id="al-credit-1",
                severity="amber",
                title="Hero application referred",
                detail=f"{sc['application_id']}: {exp['decision_rationale']}",
            )
        ],
        trust=[
            TrustBadge(
                dp_id="DP-APPLICATION",
                name="Credit applications",
                certification="provisional",
                quality_score="0.91",
                context_id="CTX-CREDIT-DECISION-001",
            ),
            TrustBadge(
                dp_id="DP-CREDIT-BUREAU",
                name="Credit bureau",
                certification="certified",
                quality_score="0.97",
                context_id="CTX-CREDIT-DECISION-001",
            ),
            TrustBadge(
                dp_id="DP-CUSTOMER-PROFILE",
                name="Customer profile",
                certification="certified",
                quality_score="0.95",
                context_id="CTX-CREDIT-DECISION-001",
            ),
        ],
        freshness=_freshness(),
        filters=COMMON_FILTERS,
        ask_prompt=sc["question"],
    )


def funding_dashboard() -> UseCaseDashboard:
    uc = UseCaseId.FUNDING_LIQUIDITY
    sc = scenario(uc.value)
    inp = sc["inputs"]
    exp = sc["expected"]
    lcr = str(exp["lcr_ratio"])
    nostro = str(inp["nostro_aed"])
    hqla = str(inp["hqla_aed"])
    action = str(exp["action"])

    return UseCaseDashboard(
        use_case_id=uc.value,
        title="Funding & liquidity",
        as_of=AS_OF,
        context_id=USE_CASE_CONTEXT[uc],
        status="ok",
        data_source="fixture",
        metrics=[
            _metric(
                "funding_gap",
                "AED nostro cash",
                nostro,
                currency="AED",
                dp_id="DP-CASH-NOSTRO",
                formula_id="F-NET-CASH",
            ),
            _metric(
                "lcr",
                "LCR",
                lcr,
                "ratio",
                dp_id="DP-SECURITIES-HQLA",
                formula_id="F-LCR",
            ),
            _metric(
                "lcr_headroom",
                "LCR vs buffer",
                _lcr_headroom(lcr, str(inp["buffer_target"])),
                "ratio",
            ),
            _metric("nsfr", "NSFR", "1.12", "ratio"),
            _metric("hqla", "HQLA", hqla, currency="AED", dp_id="DP-SECURITIES-HQLA"),
            _metric(
                "nostro_gl_break",
                "Nostro/GL break",
                str(inp["nostro_gl_break_aed"]),
                currency="AED",
            ),
        ],
        series=[
            SeriesPoint(t="ON", value=nostro, series="AED ladder"),
            SeriesPoint(t="1W", value="92000000.00", series="AED ladder"),
            SeriesPoint(t="1M", value="41000000.00", series="AED ladder"),
            SeriesPoint(t="3M", value="-15000000.00", series="AED ladder"),
            SeriesPoint(t="6M", value="-28000000.00", series="AED ladder"),
            SeriesPoint(t="1Y", value="-55000000.00", series="AED ladder"),
            SeriesPoint(t="ON", value="-42000000.00", series="EUR ladder"),
            SeriesPoint(t="1W", value="-18000000.00", series="EUR ladder"),
            SeriesPoint(t="1M", value="5000000.00", series="EUR ladder"),
            SeriesPoint(t="3M", value="12000000.00", series="EUR ladder"),
        ],
        tables={
            "nostros": [
                {
                    "account": "NOSTRO-AED-CB",
                    "ccy": "AED",
                    "balance": nostro,
                    "gl_cash": str(inp["gl_cash_aed"]),
                    "break": str(inp["nostro_gl_break_aed"]),
                    "bank": "Central Bank UAE",
                    "as_of": AS_OF,
                },
                {
                    "account": "NOSTRO-USD-JPM",
                    "ccy": "USD",
                    "balance": "48000000.00",
                    "gl_cash": "48000000.00",
                    "break": "0.00",
                    "bank": "Correspondent USD",
                    "as_of": AS_OF,
                },
                {
                    "account": "NOSTRO-EUR-DB",
                    "ccy": "EUR",
                    "balance": "8500000.00",
                    "gl_cash": "8500000.00",
                    "break": "0.00",
                    "bank": "Correspondent EUR",
                    "as_of": AS_OF,
                },
                {
                    "account": "NOSTRO-SAR-SNB",
                    "ccy": "SAR",
                    "balance": "32000000.00",
                    "gl_cash": "32000000.00",
                    "break": "0.00",
                    "bank": "Correspondent SAR",
                    "as_of": AS_OF,
                },
            ],
            "gaps": [
                {
                    "tenor": "ON",
                    "ccy": "AED",
                    "gap": nostro,
                    "action": "Place overnight",
                },
                {
                    "tenor": "ON",
                    "ccy": "EUR",
                    "gap": "-42000000.00",
                    "action": "Borrow / FX swap",
                },
                {
                    "tenor": "30D",
                    "ccy": "AED",
                    "gap": str(inp["net_outflows_30d_aed"]),
                    "action": "Net outflow (LCR)",
                },
            ],
        },
        cards={
            "placement": {
                "title": "Placement recommendation",
                "question": sc["question"],
                "decision": action,
                "lcr_vs_buffer": exp["lcr_vs_buffer"],
                "summary": exp["decision_rationale"],
                "kp_ids": exp["kp_ids"],
                "dp_ids": [
                    "DP-CASH-NOSTRO",
                    "DP-TREASURY-DEAL-BOOK",
                    "DP-SECURITIES-HQLA",
                    "DP-MARKET-RATES",
                ],
                "suggested_deals": [
                    {
                        "type": "MM place",
                        "ccy": "AED",
                        "amount": "100000000.00",
                        "tenor": "ON",
                    },
                    {
                        "type": "Hold buffer",
                        "ccy": "AED",
                        "amount": "26250000.00",
                        "tenor": "ON",
                    },
                ],
            }
        },
        alerts=[
            AlertItem(
                id="al-fund-1",
                severity="info",
                title="AED surplus",
                detail=f"Nostro {nostro} AED · LCR {lcr} → {action}.",
            ),
            AlertItem(
                id="al-fund-2",
                severity="amber",
                title="Nostro/GL break",
                detail=(
                    f"AED {inp['nostro_gl_break_aed']} break flagged for ops "
                    "(does not alone block placement)."
                ),
            ),
        ],
        trust=[
            TrustBadge(
                dp_id="DP-CASH-NOSTRO",
                name="Cash & nostro",
                certification="certified",
                quality_score="0.95",
                context_id="CTX-FUNDING-LIQUIDITY-001",
            ),
            TrustBadge(
                dp_id="DP-SECURITIES-HQLA",
                name="Securities & HQLA",
                certification="certified",
                quality_score="0.94",
                context_id="CTX-FUNDING-LIQUIDITY-001",
            ),
            TrustBadge(
                dp_id="DP-TREASURY-DEAL-BOOK",
                name="Treasury deal book",
                certification="certified",
                quality_score="0.93",
                context_id="CTX-FUNDING-LIQUIDITY-001",
            ),
        ],
        freshness=_freshness(),
        filters=COMMON_FILTERS,
        ask_prompt=sc["question"],
    )


def fx_pnl_dashboard() -> UseCaseDashboard:
    uc = UseCaseId.FX_DAILY_PNL
    sc = scenario(uc.value)
    inp = sc["inputs"]
    exp = sc["expected"]
    attr = exp["attribution"]
    daily = str(exp["daily_pnl_aed"])
    realized = str(attr["realized"])
    unrealized = str(attr["unrealized_mtm_change"])
    carry = str(attr["carry"])
    other = str(attr["other"])

    return UseCaseDashboard(
        use_case_id=uc.value,
        title="FX swaps, trades & daily PnL",
        as_of=AS_OF,
        context_id=USE_CASE_CONTEXT[uc],
        status="amber",
        data_source="fixture",
        metrics=[
            _metric(
                "fx_pnl",
                "Daily PnL",
                daily,
                currency="AED",
                dp_id="DP-FX-DAILY-PNL",
                formula_id="F-DAILY-PNL",
            ),
            _metric("fx_realized", "Realized", realized, currency="AED"),
            _metric("fx_unrealized", "Unrealized MTM", unrealized, currency="AED"),
            _metric("fx_carry", "Carry", carry, currency="AED"),
            _metric(
                "fx_trades",
                "Trades today",
                "48",
                "count",
                dp_id="DP-FX-TRADE-REPOSITORY",
            ),
            _metric(
                "fx_recon",
                "Recon status",
                exp["recon_status"],
                "string",
                dp_id="DP-GL-RECON-BRIDGE",
            ),
        ],
        series=[
            SeriesPoint(t="Start", value="0", series="waterfall", label="Open"),
            SeriesPoint(t="Realized", value=realized, series="waterfall", label="Realized"),
            SeriesPoint(t="MTM", value=unrealized, series="waterfall", label="Unrealized"),
            SeriesPoint(t="Carry", value=carry, series="waterfall", label="Carry"),
            SeriesPoint(t="Other", value=other, series="waterfall", label="Other"),
            SeriesPoint(t="End", value=daily, series="waterfall", label="Close"),
            SeriesPoint(t="FX Spot", value="-780000.00", series="by_desk"),
            SeriesPoint(t="FX Swaps", value="-490000.00", series="by_desk"),
            SeriesPoint(t="MM", value="70000.00", series="by_desk"),
            SeriesPoint(t="USD/AED", value=daily, series="by_pair"),
            SeriesPoint(t="EUR/AED", value="-80000.00", series="by_pair"),
            SeriesPoint(t="GBP/AED", value="45000.00", series="by_pair"),
            SeriesPoint(t="SAR/AED", value="20000.00", series="by_pair"),
            SeriesPoint(t="INR/AED", value="15000.00", series="by_pair"),
            SeriesPoint(t="Spot", value=unrealized, series="risk_factor"),
            SeriesPoint(t="Realized trading", value=realized, series="risk_factor"),
            SeriesPoint(t="Carry", value=carry, series="risk_factor"),
            SeriesPoint(t="Residual", value=other, series="risk_factor"),
            SeriesPoint(t="USD", value="62000000.00", series="ccy_exposure"),
            SeriesPoint(t="EUR", value="-18000000.00", series="ccy_exposure"),
            SeriesPoint(t="GBP", value="4500000.00", series="ccy_exposure"),
            SeriesPoint(t="SAR", value="12000000.00", series="ccy_exposure"),
            SeriesPoint(t="INR", value="8000000.00", series="ccy_exposure"),
            SeriesPoint(t="AED", value="-68500000.00", series="ccy_exposure"),
        ],
        tables={
            "blotter": [
                {
                    "trade_id": "FMC-FXS-PNL-DUP",
                    "system": "FinMechanics FMC",
                    "pair": "USD/AED",
                    "side": "Sell USD",
                    "notional": "25000000.00",
                    "rate": fx_usd_aed(),
                    "desk": inp["desk"],
                    "cpty": "Gulf Horizon Bank (Bank X)",
                    "pnl_aed": "-280000.00",
                    "note": "Double-count suspect",
                },
                {
                    "trade_id": "TN-FXS-PNL-DUP",
                    "system": "TradeNet",
                    "pair": "USD/AED",
                    "side": "Sell USD",
                    "notional": "25000000.00",
                    "rate": fx_usd_aed(),
                    "desk": inp["desk"],
                    "cpty": "Gulf Horizon Bank (Bank X)",
                    "pnl_aed": "-280000.00",
                    "note": "Double-count of FMC-FXS-PNL-DUP",
                },
                {
                    "trade_id": "FX-20261214-014",
                    "system": "TradeNet",
                    "pair": "EUR/AED",
                    "side": "Buy EUR",
                    "notional": "8000000.00",
                    "rate": "3.98",
                    "desk": "FX Swaps",
                    "cpty": "Emirates Pearl Bank (Bank Y)",
                    "pnl_aed": "-95000.00",
                    "note": "",
                },
                {
                    "trade_id": "FX-20261214-022",
                    "system": "MetaTrader5",
                    "pair": "GBP/AED",
                    "side": "Sell GBP",
                    "notional": "2000000.00",
                    "rate": "4.65",
                    "desk": "FX Spot",
                    "cpty": "Acme Trading LLC",
                    "pnl_aed": "28000.00",
                    "note": "",
                },
            ],
            "attribution": [
                {"bucket": "Realized", "pnl_aed": realized},
                {"bucket": "Unrealized MTM change", "pnl_aed": unrealized},
                {"bucket": "Carry", "pnl_aed": carry},
                {"bucket": "Other / residual", "pnl_aed": other},
                {"bucket": "Desk · FX_DESK_DXB", "pnl_aed": daily},
                {"bucket": "Pair · USD/AED", "pnl_aed": daily},
            ],
            "recon": [
                {
                    "source": "FMC vs TradeNet",
                    "gl_account": "FX-PNL-4201",
                    "delta_aed": "280000.00",
                    "status": exp["recon_status"],
                    "trade_ids": ", ".join(exp["double_count_trade_ids"]),
                },
                {
                    "source": "MT5 retail",
                    "gl_account": "FX-PNL-4202",
                    "delta_aed": "0.00",
                    "status": "matched",
                    "trade_ids": "",
                },
            ],
        },
        cards={
            "explain_move": {
                "title": "Explain the move",
                "question": sc["question"],
                "summary": exp["decision_rationale"],
                "kp_ids": exp["kp_ids"],
                "valuation_run_id": "VAL-20261214-FX",
                "attribution": attr,
                "daily_pnl_aed": daily,
                "recon_status": exp["recon_status"],
                "double_count_trade_ids": exp["double_count_trade_ids"],
            }
        },
        alerts=[
            AlertItem(
                id="al-fx-1",
                severity="amber",
                title="PnL move",
                detail=f"{daily} AED — {exp['recon_status'].replace('_', ' ')}.",
            )
        ],
        trust=[
            TrustBadge(
                dp_id="DP-FX-DAILY-PNL",
                name="FX daily PnL",
                certification="certified",
                quality_score="0.93",
                context_id="CTX-FX-DAILY-PNL-001",
            ),
            TrustBadge(
                dp_id="DP-FX-PNL-ATTRIBUTION",
                name="PnL attribution",
                certification="certified",
                quality_score="0.92",
                context_id="CTX-FX-DAILY-PNL-001",
            ),
            TrustBadge(
                dp_id="DP-GL-RECON-BRIDGE",
                name="GL recon bridge",
                certification="provisional",
                quality_score="0.90",
                context_id="CTX-FX-DAILY-PNL-001",
            ),
        ],
        freshness=_freshness(),
        filters=COMMON_FILTERS,
        ask_prompt=sc["question"],
    )


def reports_catalog() -> ReportsCatalog:
    return ReportsCatalog(
        as_of=AS_OF,
        data_source="fixture",
        reports=[
            SavedReport(
                id="rpt-cpty-daily",
                title="Daily counterparty limit pack",
                description="Utilisation, headroom, CSA status and early-warnings.",
                use_case_id=UseCaseId.CPTY_LIMIT.value,
                context_id="CTX-CPTY-LIMIT-001",
                kind="hybrid",
                href="/b/counterparty-limits",
                updated_at=REFRESH,
            ),
            SavedReport(
                id="rpt-credit-pipeline",
                title="Credit pipeline & exceptions",
                description="Decision outcomes with policy rule hits and exception queue.",
                use_case_id=UseCaseId.CREDIT_DECISION.value,
                context_id="CTX-CREDIT-DECISION-001",
                kind="hybrid",
                href="/b/credit",
                updated_at=REFRESH,
            ),
            SavedReport(
                id="rpt-funding-ladder",
                title="Funding maturity ladder",
                description="Nostro balances, LCR/NSFR and placement recommendation.",
                use_case_id=UseCaseId.FUNDING_LIQUIDITY.value,
                context_id="CTX-FUNDING-LIQUIDITY-001",
                kind="bi",
                href="/b/funding",
                updated_at=REFRESH,
            ),
            SavedReport(
                id="rpt-fx-pnl",
                title="FX daily PnL & attribution",
                description="Realized/unrealized, desk/pair waterfall and recon status.",
                use_case_id=UseCaseId.FX_DAILY_PNL.value,
                context_id="CTX-FX-DAILY-PNL-001",
                kind="hybrid",
                href="/b/fx-pnl",
                updated_at=REFRESH,
            ),
            SavedReport(
                id="rpt-context-brief",
                title="Context intelligence brief",
                description="Ask-driven brief combining BI metrics with KP evidence.",
                use_case_id=None,
                context_id=None,
                kind="context",
                href="/b/ask",
                updated_at=REFRESH,
            ),
        ],
        builder_hints=[
            "Combine a use-case BI view with its live context for a hybrid pack.",
            "Numbers are locked to data/ground_truth/hero_scenarios.json (WS-A).",
            "Deep-link Ask with a prefilled hero question from each use-case page.",
        ],
    )


_USE_CASE_BUILDERS = {
    UseCaseId.CPTY_LIMIT.value: counterparty_dashboard,
    UseCaseId.CREDIT_DECISION.value: credit_dashboard,
    UseCaseId.FUNDING_LIQUIDITY.value: funding_dashboard,
    UseCaseId.FX_DAILY_PNL.value: fx_pnl_dashboard,
    "counterparty-limit": counterparty_dashboard,
    "credit-decision": credit_dashboard,
    "funding-liquidity": funding_dashboard,
    "fx-daily-pnl": fx_pnl_dashboard,
}


def use_case_dashboard(uc_id: str) -> UseCaseDashboard | None:
    builder = _USE_CASE_BUILDERS.get(uc_id)
    if builder is None:
        return None
    return builder()


def metric_index() -> dict[str, MetricDetail]:
    """Flatten metrics from today + use cases for /metrics/{id}."""
    index: dict[str, MetricDetail] = {}
    today = today_dashboard()
    for tile in today.tiles:
        m = tile.primary_metric
        index[m.id] = MetricDetail(
            metric=m,
            lineage_pointer=f"lineage://gold/{m.dp_id or 'unknown'}",
            dp_id=m.dp_id,
            formula_id=m.formula_id,
            related_use_case=tile.use_case_id,
            data_source="fixture",
            explanation=tile.delta_label or tile.subtitle or "",
        )
        for sm in tile.secondary_metrics:
            index[sm.id] = MetricDetail(
                metric=sm,
                lineage_pointer=f"lineage://gold/{sm.dp_id or 'unknown'}",
                dp_id=sm.dp_id,
                formula_id=sm.formula_id,
                related_use_case=tile.use_case_id,
                data_source="fixture",
            )
    for mid in (
        UseCaseId.CPTY_LIMIT.value,
        UseCaseId.CREDIT_DECISION.value,
        UseCaseId.FUNDING_LIQUIDITY.value,
        UseCaseId.FX_DAILY_PNL.value,
    ):
        dash = use_case_dashboard(mid)
        if not dash:
            continue
        for m in dash.metrics:
            index[m.id] = MetricDetail(
                metric=m,
                lineage_pointer=f"lineage://gold/{m.dp_id or 'unknown'}",
                dp_id=m.dp_id,
                formula_id=m.formula_id,
                series=[p for p in dash.series if p.series][:14],
                related_use_case=dash.use_case_id,
                data_source="fixture",
                explanation=dash.ask_prompt,
            )
    return index


def hero_alignment_snapshot() -> dict[str, Any]:
    """Compact dict used by unit tests to assert WS-A alignment."""
    cpty = scenario(UseCaseId.CPTY_LIMIT.value)["expected"]
    credit = scenario(UseCaseId.CREDIT_DECISION.value)["expected"]
    funding = scenario(UseCaseId.FUNDING_LIQUIDITY.value)["expected"]
    fx = scenario(UseCaseId.FX_DAILY_PNL.value)["expected"]
    return {
        "as_of": load_hero_scenarios().get("as_of"),
        "cpty_util": cpty["limit_utilization"],
        "cpty_headroom": cpty["available_headroom_aed"],
        "cpty_decision": cpty["decision"],
        "credit_decision": credit["decision"],
        "funding_lcr": funding["lcr_ratio"],
        "funding_action": funding["action"],
        "fx_pnl": fx["daily_pnl_aed"],
    }
