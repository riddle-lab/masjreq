"""Data Product registry (DP-IDs, versions, certification, SLAs)."""

from __future__ import annotations

from data360.domain.data_products import Attribute, DataProduct
from data360.domain.ids import UseCaseId

_ATTR = Attribute


def _attrs(*pairs: tuple[str, str, str]) -> list[Attribute]:
    return [
        Attribute(name=n, business_term=b, data_type=t, nullable=False, description=b)
        for n, b, t in pairs
    ]


def catalog() -> list[DataProduct]:
    """Canonical DP registry for the Mashreq demo."""
    uc1 = [UseCaseId.CPTY_LIMIT.value]
    uc2 = [UseCaseId.CREDIT_DECISION.value]
    uc3 = [UseCaseId.FUNDING_LIQUIDITY.value]
    uc4 = [UseCaseId.FX_DAILY_PNL.value]
    all_uc = [
        UseCaseId.CPTY_LIMIT.value,
        UseCaseId.CREDIT_DECISION.value,
        UseCaseId.FUNDING_LIQUIDITY.value,
        UseCaseId.FX_DAILY_PNL.value,
    ]

    products: list[DataProduct] = [
        DataProduct(
            id="DP-CPTY-PROFILE",
            name="Counterparty profile",
            domain="treasury",
            description="Golden counterparty + rating + hierarchy",
            owner="Treasury Data Office",
            certification="certified",
            version="1.0.0",
            use_cases=uc1,
            attributes=_attrs(
                ("golden_id", "Golden counterparty ID", "string"),
                ("legal_name", "Legal name", "string"),
                ("rating_internal", "Internal rating", "string"),
                ("rating_external", "External rating signal", "string"),
                ("rating_drift", "Internal vs external drift flag", "string"),
            ),
        ),
        DataProduct(
            id="DP-LIMIT-MASTER",
            name="Limit master",
            domain="treasury",
            description="Limits by product/tenor/group",
            owner="Credit Risk",
            certification="certified",
            version="1.0.0",
            use_cases=uc1,
            attributes=_attrs(
                ("limit_id", "Limit identifier", "string"),
                ("golden_id", "Golden counterparty ID", "string"),
                ("limit_aed", "Limit amount AED", "decimal"),
                ("utilized_aed", "Utilized amount AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-TRADE-POSITIONS",
            name="Trade positions",
            domain="treasury",
            description="Harmonized FX/MM/deriv/repo positions",
            owner="Markets Ops",
            certification="certified",
            version="1.0.0",
            use_cases=uc1 + uc4,
            attributes=_attrs(
                ("trade_id", "Trade identifier", "string"),
                ("mtm_aed", "Mark-to-market AED", "decimal"),
                ("pfe_aed", "Potential future exposure AED", "decimal"),
                ("pfe_factor", "PFE Factor", "decimal"),
                ("notional_aed", "Notional AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-CPTY-EXPOSURE",
            name="Counterparty exposure & utilisation",
            domain="treasury",
            description="MTM + PFE-lite + collateral netting with utilisation",
            owner="Treasury Risk",
            certification="certified",
            version="1.0.0",
            use_cases=uc1,
            attributes=_attrs(
                ("golden_id", "Golden counterparty ID", "string"),
                ("net_exposure_aed", "Net exposure AED", "decimal"),
                ("utilization", "Limit utilisation ratio", "decimal"),
                ("available_headroom_aed", "Available headroom AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-MARKET-DATA",
            name="Market data",
            domain="markets",
            description="Rates/prices for MTM",
            owner="Market Risk",
            certification="certified",
            version="1.0.0",
            use_cases=uc1 + uc3 + uc4,
            attributes=_attrs(("pair", "Currency pair", "string"), ("mid", "Mid rate", "decimal")),
        ),
        DataProduct(
            id="DP-COLLATERAL-CSA",
            name="Collateral CSA",
            domain="treasury",
            description="Margin held, thresholds, eligible collateral",
            owner="Collateral Ops",
            certification="certified",
            version="1.0.0",
            use_cases=uc1,
            attributes=_attrs(
                ("csa_id", "CSA identifier", "string"),
                ("margin_held_aed", "Margin held AED", "decimal"),
                ("threshold_aed", "Threshold AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-SETTLEMENT-FLOWS",
            name="Settlement flows",
            domain="treasury",
            description="Upcoming payments",
            owner="Settlements",
            certification="draft",
            version="0.9.0",
            use_cases=uc1 + uc3,
            attributes=_attrs(
                ("payment_id", "Payment ID", "string"),
                ("amount_aed", "Amount AED", "decimal"),
                ("value_date", "Value date", "date"),
            ),
        ),
        DataProduct(
            id="DP-EXTERNAL-SIGNALS",
            name="External signals",
            domain="risk",
            description="Rating/news flags",
            owner="Credit Risk",
            certification="certified",
            version="1.0.0",
            use_cases=uc1,
            attributes=_attrs(
                ("signal_id", "Signal ID", "string"),
                ("signal_type", "Signal type", "string"),
                ("new_value", "New value", "string"),
            ),
        ),
        DataProduct(
            id="DP-CUSTOMER-PROFILE",
            name="Customer profile",
            domain="credit",
            description="Credit customer 360 profile",
            owner="Retail Credit",
            certification="certified",
            version="1.0.0",
            use_cases=uc2,
            attributes=_attrs(
                ("golden_id", "Customer golden ID", "string"), ("legal_name", "Name", "string")
            ),
        ),
        DataProduct(
            id="DP-CREDIT-BUREAU",
            name="Credit bureau",
            domain="credit",
            description="Bureau scores and debt",
            owner="Retail Credit",
            certification="certified",
            version="1.0.0",
            use_cases=uc2,
            attributes=_attrs(
                ("score", "Bureau score", "integer"),
                ("total_debt_aed", "Total debt AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-ACCOUNT-TXN-HISTORY",
            name="Account transaction history",
            domain="credit",
            description="Behavioural account aggregates",
            owner="Retail Credit",
            certification="draft",
            version="0.9.0",
            use_cases=uc2,
            attributes=_attrs(
                ("txn_count_90d", "Txn count 90d", "integer"),
                ("avg_balance_aed", "Avg balance", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-EXPOSURE-LIMITS",
            name="Exposure limits (credit)",
            domain="credit",
            description="Product exposure limits for applicants",
            owner="Retail Credit",
            certification="draft",
            version="0.9.0",
            use_cases=uc2,
            attributes=_attrs(
                ("limit_aed", "Limit AED", "decimal"), ("product", "Product", "string")
            ),
        ),
        DataProduct(
            id="DP-APPLICATION",
            name="Loan applications",
            domain="credit",
            description="Credit applications (deduped)",
            owner="Retail Credit",
            certification="certified",
            version="1.0.0",
            use_cases=uc2,
            attributes=_attrs(
                ("app_id", "Application ID", "string"),
                ("employment", "Employment status", "string"),
                ("dti_internal", "Internal DTI", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-BEHAVIORAL-SIGNALS",
            name="Behavioral signals",
            domain="credit",
            description="Behavioural risk signals",
            owner="Retail Credit",
            certification="draft",
            version="0.9.0",
            use_cases=uc2,
            attributes=_attrs(
                ("signal", "Signal name", "string"), ("score", "Signal score", "decimal")
            ),
        ),
        DataProduct(
            id="DP-DOC-EVIDENCE-INDEX",
            name="Document evidence index",
            domain="credit",
            description="Indexed document evidence (simulated)",
            owner="Retail Credit",
            certification="draft",
            version="0.9.0",
            use_cases=uc2,
            attributes=_attrs(
                ("doc_id", "Document ID", "string"), ("doc_type", "Document type", "string")
            ),
        ),
        DataProduct(
            id="DP-CASH-NOSTRO",
            name="Cash & nostro",
            domain="liquidity",
            description="Nostro balances",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("account", "Nostro account", "string"), ("balance_aed", "Balance AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-TREASURY-DEAL-BOOK",
            name="Treasury deal book",
            domain="liquidity",
            description="MM/repo deal book",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("trade_id", "Deal ID", "string"), ("notional_aed", "Notional AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-PAYMENT-FLOWS",
            name="Payment flows",
            domain="liquidity",
            description="Expected payment flows",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("payment_id", "Payment ID", "string"), ("amount_aed", "Amount AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-MARKET-RATES",
            name="Market rates (funding)",
            domain="liquidity",
            description="FIBOR/SOFR/FX mids for funding",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("pair_or_index", "Pair or index", "string"), ("mid", "Mid", "decimal")
            ),
        ),
        DataProduct(
            id="DP-SECURITIES-HQLA",
            name="HQLA securities",
            domain="liquidity",
            description="HQLA buffer holdings",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("asset_id", "Asset ID", "string"),
                ("market_value_aed", "Market value AED", "decimal"),
                ("level", "HQLA level", "string"),
            ),
        ),
        DataProduct(
            id="DP-CPTY-LINES",
            name="Counterparty lines",
            domain="liquidity",
            description="Placement lines by counterparty",
            owner="Treasury ALM",
            certification="draft",
            version="0.9.0",
            use_cases=uc3,
            attributes=_attrs(
                ("golden_id", "Counterparty", "string"), ("limit_aed", "Line AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-BS-CASHFLOWS",
            name="Balance-sheet cashflows",
            domain="liquidity",
            description="Maturity ladder cashflows",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("bucket", "Tenor bucket", "string"), ("net_aed", "Net AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-LIQUIDITY-METRICS",
            name="Liquidity metrics",
            domain="liquidity",
            description="LCR/NSFR-style metrics and HQLA buffer",
            owner="Treasury ALM",
            certification="certified",
            version="1.0.0",
            use_cases=uc3,
            attributes=_attrs(
                ("value", "LCR ratio", "decimal"), ("hqla_aed", "HQLA AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-FX-TRADE-REPOSITORY",
            name="FX trade repository",
            domain="markets",
            description="Harmonized FX trades",
            owner="FX Desk",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(("trade_id", "Trade ID", "string"), ("pair", "Pair", "string")),
        ),
        DataProduct(
            id="DP-FX-POSITIONS",
            name="FX positions",
            domain="markets",
            description="FX positions by desk/book",
            owner="FX Desk",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(("desk", "Desk", "string"), ("mtm_aed", "MTM AED", "decimal")),
        ),
        DataProduct(
            id="DP-FX-VALUATION",
            name="FX valuation",
            domain="markets",
            description="EOD valuation runs",
            owner="Market Risk",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(
                ("valuation_id", "Valuation ID", "string"), ("mtm_aed", "MTM AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-FX-DAILY-PNL",
            name="FX daily PnL",
            domain="markets",
            description="Daily realized/unrealized PnL",
            owner="FX Desk",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(
                ("daily_pnl_aed", "Daily PnL AED", "decimal"),
                ("realized_aed", "Realized AED", "decimal"),
                ("unrealized_aed", "Unrealized AED", "decimal"),
            ),
        ),
        DataProduct(
            id="DP-FX-PNL-ATTRIBUTION",
            name="FX PnL attribution",
            domain="markets",
            description="Attribution by desk/book/pair/risk factor",
            owner="FX Desk",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(
                ("desk", "Desk", "string"),
                ("pnl_aed", "PnL AED", "decimal"),
                ("explain", "Explain the move", "string"),
            ),
        ),
        DataProduct(
            id="DP-GL-RECON-BRIDGE",
            name="GL reconciliation bridge",
            domain="markets",
            description="Reconciliation between FMC/MT5/GL",
            owner="Finance",
            certification="certified",
            version="1.0.0",
            use_cases=uc4,
            attributes=_attrs(
                ("source", "Source system", "string"), ("pnl_aed", "PnL AED", "decimal")
            ),
        ),
        DataProduct(
            id="DP-TREASURY-360",
            name="Treasury 360",
            domain="treasury",
            description="Cross-use-case treasury rollup",
            owner="Treasury Data Office",
            certification="certified",
            version="1.0.0",
            use_cases=all_uc,
            attributes=_attrs(
                ("bankx_utilization", "Bank X utilisation", "decimal"),
                ("lcr_ratio", "LCR ratio", "decimal"),
                ("daily_fx_pnl_aed", "Daily FX PnL AED", "decimal"),
            ),
        ),
    ]

    # Attach SLA / freshness / quality score as extra metadata via description footnote —
    # domain model doesn't have those fields; expose via API enrichment.
    return products


DP_TABLE_MAP: dict[str, str] = {
    "DP-CPTY-PROFILE": "dp_cpty_profile",
    "DP-LIMIT-MASTER": "dp_limit_master",
    "DP-TRADE-POSITIONS": "dp_trade_positions",
    "DP-CPTY-EXPOSURE": "dp_cpty_exposure",
    "DP-MARKET-DATA": "dp_market_data",
    "DP-COLLATERAL-CSA": "dp_collateral_csa",
    "DP-SETTLEMENT-FLOWS": "dp_settlement_flows",
    "DP-EXTERNAL-SIGNALS": "dp_external_signals",
    "DP-CUSTOMER-PROFILE": "dp_customer_profile",
    "DP-CREDIT-BUREAU": "dp_credit_bureau",
    "DP-ACCOUNT-TXN-HISTORY": "dp_account_txn_history",
    "DP-EXPOSURE-LIMITS": "dp_exposure_limits",
    "DP-APPLICATION": "dp_application",
    "DP-BEHAVIORAL-SIGNALS": "dp_behavioral_signals",
    "DP-DOC-EVIDENCE-INDEX": "dp_doc_evidence_index",
    "DP-CASH-NOSTRO": "dp_cash_nostro",
    "DP-TREASURY-DEAL-BOOK": "dp_treasury_deal_book",
    "DP-PAYMENT-FLOWS": "dp_payment_flows",
    "DP-MARKET-RATES": "dp_market_rates",
    "DP-SECURITIES-HQLA": "dp_securities_hqla",
    "DP-CPTY-LINES": "dp_cpty_lines",
    "DP-BS-CASHFLOWS": "dp_bs_cashflows",
    "DP-LIQUIDITY-METRICS": "dp_liquidity_metrics",
    "DP-FX-TRADE-REPOSITORY": "dp_fx_trade_repository",
    "DP-FX-POSITIONS": "dp_fx_positions",
    "DP-FX-VALUATION": "dp_fx_valuation",
    "DP-FX-DAILY-PNL": "dp_fx_daily_pnl",
    "DP-FX-PNL-ATTRIBUTION": "dp_fx_pnl_attribution",
    "DP-GL-RECON-BRIDGE": "dp_gl_recon_bridge",
    "DP-TREASURY-360": "dp_treasury_360",
}


def get_product(dp_id: str) -> DataProduct | None:
    for p in catalog():
        if p.id == dp_id:
            return p
    return None


def enrich_product(product: DataProduct, *, freshness: str, quality_score: float) -> dict:
    data = product.model_dump()
    data["sla"] = {"freshness": "T+0 EOD", "availability": "99.5% demo"}
    data["freshness"] = freshness
    data["quality_score"] = quality_score
    data["table"] = DP_TABLE_MAP.get(product.id)
    return data
