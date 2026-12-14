"""Publish-time validation for contexts (FR-CTX-15). Blocking errors prevent publish."""

from __future__ import annotations

from data360.contexts.fixtures import get_dp, get_kp
from data360.contexts.formulas import validate_expression
from data360.domain.contexts import Context, ValidationResult


def validate_context(ctx: Context) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if not ctx.name.strip():
        errors.append("Context name is required")
    if not ctx.owner.strip():
        errors.append("Owner is required")
    if not ctx.steward.strip():
        warnings.append("Steward/approver is empty")
    if not ctx.authorized_groups:
        errors.append("At least one authorized user group is required")
    if not ctx.intents:
        errors.append("At least one intent is required")
    if not ctx.kp_refs:
        errors.append("At least one Knowledge Product reference is required")

    for ref in ctx.kp_refs:
        kp = get_kp(ref.id)
        if kp is None:
            errors.append(f"Referenced KP not found: {ref.id}")
        elif kp.status not in {"approved", "published"}:
            errors.append(f"KP {ref.id} is not approved/published (status={kp.status})")

    attr_types: dict[str, str] = {}
    for ref in ctx.dp_refs:
        dp = get_dp(ref.id)
        if dp is None:
            errors.append(f"Referenced DP not found: {ref.id}")
            continue
        for attr in dp.attributes:
            attr_types[attr.name] = attr.data_type

    required_terms: set[str] = set()
    for ref in ctx.kp_refs:
        kp = get_kp(ref.id)
        if not kp:
            continue
        for rule in kp.rules:
            # Support both Pydantic KnowledgeRule and legacy dict fixtures.
            uses = rule.uses if hasattr(rule, "uses") else (rule.get("uses") or [])
            for term in uses or []:
                required_terms.add(term)

    bound_terms = {b.term for b in ctx.bindings}
    for term in required_terms:
        if term not in bound_terms:
            errors.append(f"Required KP term has no binding: {term}")

    formula_ids = {f.id for f in ctx.formulas}
    intent_ids = {i.id for i in ctx.intents}

    for binding in ctx.bindings:
        if binding.intent_id not in intent_ids:
            errors.append(f"Binding {binding.id} references unknown intent {binding.intent_id}")
        if binding.binding_type == "knowledge_only":
            continue
        if binding.binding_type in {"direct", "multi"} and not binding.attributes:
            errors.append(f"Binding {binding.id} ({binding.binding_type}) needs attributes")
        if binding.binding_type == "derived" and not binding.formula_id:
            errors.append(f"Derived binding {binding.id} needs formula_id")
        if binding.formula_id and binding.formula_id not in formula_ids:
            errors.append(f"Binding {binding.id} references missing formula {binding.formula_id}")
        if binding.dp_id:
            dp = get_dp(binding.dp_id)
            if dp is None:
                errors.append(f"Binding {binding.id} references unknown DP {binding.dp_id}")
            else:
                names = {a.name for a in dp.attributes}
                for attr in binding.attributes:
                    if attr not in names:
                        errors.append(
                            f"Binding {binding.id}: attribute {attr} not on DP {binding.dp_id}"
                        )

    for formula in ctx.formulas:
        # Allow formula inputs that are either DP attributes or declared input_attributes.
        known = dict(attr_types)
        for name in formula.input_attributes:
            known.setdefault(name, "decimal")
        ferrs, fwarns = validate_expression(
            formula.expression,
            known_attributes=known if known else None,
            result_type=formula.result_type,
        )
        for e in ferrs:
            errors.append(f"Formula {formula.id}: {e}")
        warnings.extend(f"Formula {formula.id}: {w}" for w in fwarns)

    if ctx.status == "review_required":
        warnings.append("Context is flagged REVIEW REQUIRED due to upstream KP/DP change")

    return ValidationResult(ok=not errors, errors=errors, warnings=warnings)
