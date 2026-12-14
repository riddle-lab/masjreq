"""Simdata constants aligned with shared contracts."""

from decimal import Decimal
from pathlib import Path

from data360.domain.ids import DEMO_AS_OF, DEMO_SEED, GOLDEN_COUNTERPARTIES

# Re-export for generators
AS_OF = DEMO_AS_OF
SEED = DEMO_SEED
GOLDEN = GOLDEN_COUNTERPARTIES

# Hero FX swap for UC-1 (Bank X)
HERO_NOTIONAL_USD = Decimal("10000000")
USD_AED = Decimal("3.6725")
HERO_NOTIONAL_AED = (HERO_NOTIONAL_USD * USD_AED).quantize(Decimal("0.01"))

# Profile sizes: smoke is small+committed for other workstreams; full is demo-scale.
PROFILES: dict[str, dict[str, int]] = {
    "smoke": {
        "history_days": 7,
        "counterparties": 24,
        "trades_per_day": 8,
        "market_days": 7,
        "gl_accounts": 40,
        "applications": 12,
    },
    "full": {
        "history_days": 75,
        "counterparties": 280,
        "trades_per_day": 45,
        "market_days": 75,
        "gl_accounts": 120,
        "applications": 180,
    },
}

SYSTEMS = (
    "finmechanics_fmc",
    "tradenet",
    "metatrader5",
    "finiq",
    "flexcube",
    "bloomberg_ice",
    "external_signals",
    "collateral_csa",
    "credit_bureau",
    "alm",
)

CURRENCIES = ("AED", "USD", "EUR", "GBP", "SAR", "INR")
# Intentional currency-code drift variants injected into raw files
CURRENCY_DRIFT = {"USD": ("USD", "US$", "usd"), "AED": ("AED", "DH", "aed")}

PRODUCTS_FMC = (
    "FX_SWAP",
    "FX_SPOT",
    "IRS",
    "BOND",
    "SUKUK",
    "REPO",
    "MM_DEPOSIT",
    "MM_LOAN",
)

TENOR_BUCKETS_ELCM = ("0-1Y", "1-5Y", "5Y+")
TENOR_BUCKETS_DESK = ("ON", "1W", "1M", "3M", "6M", "1Y", "2Y", "5Y")


def default_data_root() -> Path:
    return Path("data")
