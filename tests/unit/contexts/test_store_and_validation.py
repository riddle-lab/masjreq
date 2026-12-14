"""Context store, graph isolation, validation and publish gates."""

from __future__ import annotations

from pathlib import Path

import pytest

from data360.contexts.formulas import evaluate, validate_expression
from data360.contexts.recommendations import recommend_kps
from data360.contexts.store import ContextStore
from data360.contexts.validation import validate_context
from data360.domain.contexts import Formula, Intent


@pytest.fixture()
def store(tmp_path: Path) -> ContextStore:
    s = ContextStore(tmp_path / "contexts")
    return s


@pytest.mark.unit
def test_seed_four_published_contexts(store: ContextStore) -> None:
    ids = {c.id for c in store.list_contexts()}
    assert ids >= {
        "CTX-CPTY-LIMIT-001",
        "CTX-CREDIT-DECISION-001",
        "CTX-FUNDING-LIQUIDITY-001",
        "CTX-FX-DAILY-PNL-001",
    }
    for ctx in store.list_contexts():
        assert ctx.status == "published"
        assert ctx.intents
        assert ctx.kp_refs
        assert ctx.bindings


@pytest.mark.unit
def test_seeded_contexts_validate_clean(store: ContextStore) -> None:
    for ctx in store.list_contexts():
        result = validate_context(ctx)
        assert result.ok, f"{ctx.id}: {result.errors}"


@pytest.mark.unit
def test_graph_isolation_no_cross_context(store: ContextStore) -> None:
    view = store.graph_view("CTX-CPTY-LIMIT-001")
    node_ids = {n["id"] for n in view["nodes"]}
    assert "CTX-CPTY-LIMIT-001" in node_ids
    assert "CTX-CREDIT-DECISION-001" not in node_ids
    assert "CTX-FX-DAILY-PNL-001" not in node_ids


@pytest.mark.unit
def test_publish_blocked_without_intent(store: ContextStore) -> None:
    draft = store.create(
        {
            "id": "CTX-TEST-EMPTY",
            "name": "Empty",
            "owner": "Treasury Risk",
            "authorized_groups": ["treasury"],
        }
    )
    result = store.validate(draft.id)
    assert not result.ok
    assert any("intent" in e.lower() for e in result.errors)


@pytest.mark.unit
def test_formula_headroom_eval() -> None:
    expr = "limit_aed - (mtm_aed + pfe_aed - collateral_aed)"
    errors, _ = validate_expression(
        expr,
        known_attributes={
            "limit_aed": "decimal",
            "mtm_aed": "decimal",
            "pfe_aed": "decimal",
            "collateral_aed": "decimal",
        },
    )
    assert errors == []
    value = evaluate(
        expr,
        {
            "limit_aed": "50000000",
            "mtm_aed": "32500000",
            "pfe_aed": "13672500",  # current + incremental
            "collateral_aed": "5000000",
        },
    )
    assert str(value) == "8827500.00" or float(value) == 8827500.0


@pytest.mark.unit
def test_recommendations_for_limit_intent() -> None:
    recs = recommend_kps(intent_text="limit headroom bank x fx swap", domain="treasury")
    assert any(r.id == "KP-CPTY-LIMIT-HEADROOM" for r in recs)


@pytest.mark.unit
def test_impact_flags_review_required(store: ContextStore) -> None:
    impacted = store.flag_impact_from_asset("KP-CPTY-LIMIT-HEADROOM", "2.0.0")
    assert "CTX-CPTY-LIMIT-001" in impacted
    ctx = store.get("CTX-CPTY-LIMIT-001")
    assert ctx is not None
    assert ctx.status == "review_required"
    assert ctx.impact_flag and "REVIEW REQUIRED" in ctx.impact_flag


@pytest.mark.unit
def test_add_intent_to_draft(store: ContextStore) -> None:
    draft = store.create(
        {
            "id": "CTX-TEST-DRAFT",
            "name": "Draft",
            "owner": "Treasury Risk",
            "steward": "Omar",
            "authorized_groups": ["treasury", "business"],
        }
    )
    store.add_intent(
        draft.id,
        Intent(id="INT-X", name="X", keywords=["x"]),
    )
    store.add_formula(
        draft.id,
        Formula(
            id="F-X",
            name="X",
            expression="a + b",
            input_attributes=["a", "b"],
        ),
    )
    updated = store.get(draft.id)
    assert updated is not None
    assert len(updated.intents) == 1
    assert updated.formulas[0].preview
