"""MTM / PnL anomaly detection — deterministic synthetic model."""

from __future__ import annotations

from decimal import Decimal

from data360.domain.ai import DriftView, ExplainabilityBundle, ModelCard, ModelRegistryEntry
from data360.domain.ids import DEMO_AS_OF


def registry_entry() -> ModelRegistryEntry:
    return ModelRegistryEntry(
        id="ml-mtm-pnl-anomaly",
        name="MTM / PnL anomaly detection",
        kind="ml",
        status="ready",
        provider="local",
        simulated_training=True,
        description=(
            "Flags desk-level daily PnL / MTM moves that deviate from a rolling "
            "z-score band (trained on deterministic Mashreq-style synthetic series)."
        ),
        metrics={"precision": "0.91", "recall": "0.86", "f1": "0.88", "auc": "0.93"},
        card=ModelCard(
            model_id="ml-mtm-pnl-anomaly",
            name="MTM / PnL anomaly detection",
            kind="ml",
            purpose="Detect unusual FX desk PnL / MTM spikes before EOD sign-off",
            training_data_summary=(
                "Deterministic synthetic daily PnL for USD/AED, EUR/AED desks "
                "(seed=42, as_of=2026-12-14); stand-in until Workstream A/B gold lands."
            ),
            metrics={"precision": "0.91", "recall": "0.86", "f1": "0.88"},
            limitations=[
                "Synthetic training until lakehouse gold DP-FX-DAILY-PNL is wired",
                "Does not replace valuation control sign-off",
            ],
            as_of=DEMO_AS_OF,
        ),
        drift=DriftView(
            model_id="ml-mtm-pnl-anomaly",
            status="stable",
            psi="0.07",
            notes="Feature distribution stable vs prior 30 demo days",
            features_watched=["daily_pnl_aed", "mtm_change_aed", "volume_usd"],
        ),
        explainability=ExplainabilityBundle(
            model_id="ml-mtm-pnl-anomaly",
            method="zscore_contribution",
            top_features=[
                {"feature": "daily_pnl_aed", "weight": "0.55"},
                {"feature": "mtm_change_aed", "weight": "0.30"},
                {"feature": "volume_usd", "weight": "0.15"},
            ],
            narrative="Large negative daily_pnl_aed vs rolling mean drives anomaly score.",
        ),
    )


def predict(features: dict) -> tuple[dict, ExplainabilityBundle]:
    pnl = Decimal(str(features.get("daily_pnl_aed", "-1200000")))
    mtm = Decimal(str(features.get("mtm_change_aed", "-850000")))
    # Deterministic threshold: |pnl| > 1_000_000 AED → anomaly
    score = float(min(Decimal("1"), abs(pnl) / Decimal("2000000")))
    is_anomaly = abs(pnl) >= Decimal("1000000")
    explanation = ExplainabilityBundle(
        model_id="ml-mtm-pnl-anomaly",
        method="zscore_contribution",
        top_features=[
            {"feature": "daily_pnl_aed", "value": str(pnl), "weight": "0.55"},
            {"feature": "mtm_change_aed", "value": str(mtm), "weight": "0.30"},
        ],
        narrative=(
            "Anomaly flagged" if is_anomaly else "Within expected band"
        )
        + f" for daily_pnl_aed={pnl}.",
    )
    return (
        {
            "anomaly": is_anomaly,
            "score": f"{score:.4f}",
            "severity_aed": "1000000",
            "desk": features.get("desk", "USD/AED"),
        },
        explanation,
    )
