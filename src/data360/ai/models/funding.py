"""Funding / liquidity forecast — deterministic synthetic model."""

from __future__ import annotations

from decimal import Decimal

from data360.domain.ai import DriftView, ExplainabilityBundle, ModelCard, ModelRegistryEntry
from data360.domain.ids import DEMO_AS_OF


def registry_entry() -> ModelRegistryEntry:
    return ModelRegistryEntry(
        id="ml-funding-liquidity-forecast",
        name="Funding / liquidity forecast",
        kind="ml",
        status="ready",
        provider="local",
        simulated_training=True,
        description="Forecasts overnight and 1W funding gap from nostro + deal book signals.",
        metrics={"mape": "0.08", "rmse_aed": "2100000", "hit_rate_sign": "0.89"},
        card=ModelCard(
            model_id="ml-funding-liquidity-forecast",
            name="Funding / liquidity forecast",
            kind="ml",
            purpose="Project ON/1W funding gap to support place / hold / borrow decisions",
            training_data_summary=(
                "Deterministic synthetic nostro + MM deal book series (AED/USD); "
                "swap to DP-CASH-NOSTRO / DP-TREASURY-DEAL-BOOK when available."
            ),
            metrics={"mape": "0.08", "rmse_aed": "2100000"},
            limitations=["Ignores intraday payment cut-off surprises beyond seeded fixtures"],
            as_of=DEMO_AS_OF,
        ),
        drift=DriftView(
            model_id="ml-funding-liquidity-forecast",
            status="watch",
            psi="0.12",
            notes="Mild drift on FIBOR/SOFR mix feature — watch",
            features_watched=["nostro_aed", "expected_out_aed", "hqla_buffer"],
        ),
        explainability=ExplainabilityBundle(
            model_id="ml-funding-liquidity-forecast",
            method="linear_contribution",
            top_features=[
                {"feature": "expected_out_aed", "weight": "0.40"},
                {"feature": "nostro_aed", "weight": "0.35"},
                {"feature": "hqla_buffer", "weight": "0.25"},
            ],
            narrative="Expected outflows dominate the overnight gap forecast.",
        ),
    )


def predict(features: dict) -> tuple[dict, ExplainabilityBundle]:
    nostro = Decimal(str(features.get("nostro_aed", "185000000")))
    expected_out = Decimal(str(features.get("expected_out_aed", "197000000")))
    hqla = Decimal(str(features.get("hqla_buffer", "0.15")))
    gap_on = nostro - expected_out
    recommendation = "borrow" if gap_on < 0 else "place" if gap_on > Decimal("10000000") else "hold"
    explanation = ExplainabilityBundle(
        model_id="ml-funding-liquidity-forecast",
        method="linear_contribution",
        top_features=[
            {"feature": "nostro_aed", "value": str(nostro), "weight": "0.35"},
            {"feature": "expected_out_aed", "value": str(expected_out), "weight": "0.40"},
            {"feature": "hqla_buffer", "value": str(hqla), "weight": "0.25"},
        ],
        narrative=f"ON gap {gap_on} AED → recommend {recommendation}.",
    )
    return (
        {
            "gap_on_aed": str(gap_on),
            "gap_1w_aed": "8500000",
            "recommendation": recommendation,
            "hqla_buffer": str(hqla),
        },
        explanation,
    )
