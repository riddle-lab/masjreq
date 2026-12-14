"""Counterparty rating-drift early warning — deterministic synthetic model."""

from __future__ import annotations

from data360.domain.ai import DriftView, ExplainabilityBundle, ModelCard, ModelRegistryEntry
from data360.domain.ids import DEMO_AS_OF


def registry_entry() -> ModelRegistryEntry:
    return ModelRegistryEntry(
        id="ml-cpty-rating-drift",
        name="Counterparty rating-drift early warning",
        kind="ml",
        status="ready",
        provider="local",
        simulated_training=True,
        description=(
            "Early warning when external watchlist / CDS-proxy signals diverge from "
            "Flexcube internal rating for a counterparty."
        ),
        metrics={"precision_at_5": "0.80", "lead_time_days_avg": "6.5"},
        card=ModelCard(
            model_id="ml-cpty-rating-drift",
            name="Counterparty rating-drift early warning",
            kind="ml",
            purpose="Alert treasury risk when external rating drift precedes Flexcube update",
            training_data_summary=(
                "Deterministic synthetic external watchlist vs internal ratings for "
                "CPTY-BANKX-001 / CPTY-BANKY-002; replace with WS-A feeds when ready."
            ),
            metrics={"precision_at_5": "0.80", "lead_time_days_avg": "6.5"},
            limitations=["Not a substitute for credit committee rating actions"],
            as_of=DEMO_AS_OF,
        ),
        drift=DriftView(
            model_id="ml-cpty-rating-drift",
            status="stable",
            psi="0.05",
            notes="Stable on demo watchlist features",
            features_watched=["external_notch_delta", "cds_proxy", "news_sentiment"],
        ),
        explainability=ExplainabilityBundle(
            model_id="ml-cpty-rating-drift",
            method="rule_weights",
            top_features=[
                {"feature": "external_notch_delta", "weight": "0.60"},
                {"feature": "cds_proxy", "weight": "0.25"},
                {"feature": "news_sentiment", "weight": "0.15"},
            ],
            narrative="External notch downgrade vs internal rating drives early warning.",
        ),
    )


def predict(features: dict) -> tuple[dict, ExplainabilityBundle]:
    cpty = str(features.get("counterparty_id", "CPTY-BANKX-001"))
    external_delta = int(features.get("external_notch_delta", -1))
    cds = float(features.get("cds_proxy", 85))
    warning = external_delta <= -1 or cds >= 80
    severity = "high" if external_delta <= -2 or cds >= 100 else "medium" if warning else "low"
    explanation = ExplainabilityBundle(
        model_id="ml-cpty-rating-drift",
        method="rule_weights",
        top_features=[
            {"feature": "external_notch_delta", "value": str(external_delta), "weight": "0.60"},
            {"feature": "cds_proxy", "value": str(cds), "weight": "0.25"},
        ],
        narrative=(
            f"{cpty}: external notch delta {external_delta}, CDS proxy {cds} → "
            f"{'early warning' if warning else 'no warning'}."
        ),
    )
    return (
        {
            "counterparty_id": cpty,
            "warning": warning,
            "severity": severity,
            "recommended_action": "review_limit" if warning else "monitor",
        },
        explanation,
    )
