"""Deterministic Data360 metadata used for connector sync transforms."""

from __future__ import annotations

from data360.domain.ids import DEMO_AS_OF, UseCaseId

# Minimal DP / KP inventory so connectors can sync even before WS-A/B/C land.
DATA360_DATA_PRODUCTS: list[dict] = [
    {
        "id": "DP-LIMIT-MASTER",
        "name": "Limit master",
        "domain": "treasury",
        "layer": "gold",
        "attributes": [
            "counterparty_id", "limit_ccy", "limit_amount", "tenor_bucket", "utilization"
        ],
        "use_cases": [UseCaseId.CPTY_LIMIT.value],
        "certification": "certified",
    },
    {
        "id": "DP-TRADE-POSITIONS",
        "name": "Trade positions",
        "domain": "treasury",
        "layer": "gold",
        "attributes": ["trade_id", "counterparty_id", "instrument", "notional", "mtm_aed"],
        "use_cases": [UseCaseId.CPTY_LIMIT.value, UseCaseId.FX_DAILY_PNL.value],
        "certification": "certified",
    },
    {
        "id": "DP-FX-DAILY-PNL",
        "name": "FX daily PnL",
        "domain": "treasury",
        "layer": "gold",
        "attributes": ["desk", "realized_aed", "unrealized_aed", "as_of"],
        "use_cases": [UseCaseId.FX_DAILY_PNL.value],
        "certification": "draft",
    },
    {
        "id": "DP-CASH-NOSTRO",
        "name": "Cash and nostro balances",
        "domain": "treasury",
        "layer": "gold",
        "attributes": ["account_id", "ccy", "balance", "value_date"],
        "use_cases": [UseCaseId.FUNDING_LIQUIDITY.value],
        "certification": "certified",
    },
    {
        "id": "DP-CUSTOMER-PROFILE",
        "name": "Customer profile",
        "domain": "credit",
        "layer": "gold",
        "attributes": ["customer_id", "segment", "risk_rating", "kyc_status"],
        "use_cases": [UseCaseId.CREDIT_DECISION.value],
        "certification": "certified",
    },
]

DATA360_KNOWLEDGE_PRODUCTS: list[dict] = [
    {
        "id": "KP-CPTY-LIMIT-HEADROOM",
        "name": "Counterparty limit headroom",
        "domain": "treasury",
        "status": "published",
        "terms": ["Available Headroom", "Limit Utilization", "Net Exposure"],
    },
    {
        "id": "KP-FX-DAILY-PNL-CONTROLS",
        "name": "FX daily PnL controls",
        "domain": "treasury",
        "status": "approved",
        "terms": ["Realized PnL", "Unrealized MTM", "Attribution Residual"],
    },
    {
        "id": "KP-LIQUIDITY-RISK-POLICY",
        "name": "Liquidity risk policy",
        "domain": "treasury",
        "status": "published",
        "terms": ["LCR Headroom", "Funding Gap", "HQLA Buffer"],
    },
    {
        "id": "KP-CREDIT-DECISION",
        "name": "Credit decision policy",
        "domain": "credit",
        "status": "published",
        "terms": ["DTI", "PD Band", "Manual Review"],
    },
]

DATA360_LINEAGE_EDGES: list[dict] = [
    {
        "from_id": "bronze.flexcube_limits",
        "to_id": "DP-LIMIT-MASTER",
        "job": "silver.build_limits",
    },
    {
        "from_id": "bronze.fmc_trades",
        "to_id": "DP-TRADE-POSITIONS",
        "job": "silver.build_positions",
    },
    {
        "from_id": "DP-TRADE-POSITIONS",
        "to_id": "DP-FX-DAILY-PNL",
        "job": "gold.fx_daily_pnl",
    },
    {
        "from_id": "DP-LIMIT-MASTER",
        "to_id": "CTX-CPTY-LIMIT-001",
        "job": "context.bind",
    },
]

BANK_EXISTING_INVENTORY: dict[str, list[dict]] = {
    "axon": [
        {"type": "glossary_term", "id": "AXON-TERM-LIMIT", "name": "Credit Limit"},
        {"type": "glossary_term", "id": "AXON-TERM-EXPOSURE", "name": "Exposure"},
        {"type": "system", "id": "AXON-SYS-FLEXCUBE", "name": "Flexcube ELCM"},
    ],
    "informatica-idq": [
        {"type": "rule", "id": "IDQ-R-DUP-TRADE", "name": "Duplicate trade booking"},
        {"type": "scorecard", "id": "IDQ-SC-TREASURY", "name": "Treasury DQ Scorecard"},
    ],
    "atlan": [
        {"type": "table", "id": "atlan://hive/treasury/raw_trades", "name": "raw_trades"},
        {"type": "glossary", "id": "atlan://glossary/treasury", "name": "Treasury glossary"},
    ],
    "collibra": [
        {"type": "Asset", "id": "COL-AST-LIMIT", "assetType": "Business Term", "name": "Limit"},
        {"type": "Asset", "id": "COL-AST-DP", "assetType": "Data Product", "name": "Limit Master"},
    ],
    "alation": [
        {"type": "article", "id": "ALA-ART-CSA", "name": "CSA collateral schedule"},
        {"type": "table", "id": "ALA-TBL-NOSTRO", "name": "nostro_balances"},
    ],
    "cloudera": [
        {"type": "hive_db", "id": "cdp.treasury_raw", "name": "treasury_raw"},
        {"type": "nifi_flow", "id": "nifi.fx_ingest", "name": "FX ingest"},
        {"type": "ranger_policy", "id": "ranger.treasury_ro", "name": "treasury_ro"},
    ],
    "unity-catalog": [
        {"type": "catalog", "id": "main", "name": "main"},
        {"type": "schema", "id": "main.treasury", "name": "treasury"},
        {"type": "table", "id": "main.treasury.gold_positions", "name": "gold_positions"},
    ],
    "sqoop": [
        {"type": "job", "id": "sqoop.flexcube_limits", "name": "Import Flexcube limits"},
        {"type": "job", "id": "sqoop.gl_entries", "name": "Import GL entries"},
    ],
    "oracle-26ai": [
        {"type": "schema", "id": "ORCL.RESTRICTED_TREASURY", "name": "RESTRICTED_TREASURY"},
        {"type": "vector_index", "id": "ORCL.AI_VEC_POLICY", "name": "policy_vectors"},
    ],
    "confluent-kafka": [
        {"type": "topic", "id": "cdc.flexcube.limits", "name": "cdc.flexcube.limits"},
        {"type": "topic", "id": "cdc.fmc.trades", "name": "cdc.fmc.trades"},
        {"type": "connector", "id": "debezium.flexcube", "name": "Debezium Flexcube"},
    ],
}

AS_OF = DEMO_AS_OF
