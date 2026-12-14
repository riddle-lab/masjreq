"""Context isolation and membership-versus-authorization checks (FR-CTX-12..14).

Membership on a context does NOT grant authorization. Persona must also be in
an authorized group (or AUTH_ENFORCE=false for local demo).
"""

from __future__ import annotations

from data360.domain.contexts import Context
from data360.identity.personas import DEMO_PERSONAS, get_persona

# Demo group membership by persona
PERSONA_GROUPS: dict[str, list[str]] = {
    "treasury_manager": ["treasury", "business", "context_consumers"],
    "risk_manager": ["risk", "business", "context_consumers", "treasury"],
    "data_engineer": ["engineering", "platform"],
    "governance_lead": ["governance", "engineering", "context_editors"],
}


def groups_for_persona(persona_id: str | None) -> list[str]:
    if not persona_id:
        return ["anonymous"]
    return list(PERSONA_GROUPS.get(persona_id, ["anonymous"]))


def is_member(ctx: Context, persona_id: str | None) -> bool:
    if not persona_id:
        return False
    if persona_id in ctx.members:
        return True
    # Steward / owner count as members for demo UX
    persona = get_persona(persona_id)
    return bool(persona and persona.display_name in {ctx.owner, ctx.steward})


def is_authorized(
    ctx: Context,
    persona_id: str | None,
    *,
    enforce: bool = False,
    action: str = "consume",
) -> tuple[bool, str]:
    """Return (allowed, reason). Membership alone is never sufficient when enforce=True."""
    if not enforce:
        return True, "auth_enforce=false (demo)"

    groups = set(groups_for_persona(persona_id))
    authorized = set(ctx.authorized_groups)
    member = is_member(ctx, persona_id)

    editors = {"context_editors", "governance"}
    if action in {"edit", "publish"} and not (groups & editors) and not (groups & authorized):
        return False, "Persona lacks edit/publish authorization for this context"

    if not (groups & authorized):
        reason = "Persona groups do not intersect context authorized_groups"
        if member:
            reason += " (membership is not authorization)"
        return False, reason

    return True, "authorized"


def filter_visible_contexts(
    contexts: list[Context],
    persona_id: str | None,
    *,
    enforce: bool = False,
) -> list[Context]:
    visible: list[Context] = []
    for ctx in contexts:
        ok, _ = is_authorized(ctx, persona_id, enforce=enforce, action="consume")
        if ok:
            visible.append(ctx)
    return visible


def known_persona_ids() -> set[str]:
    return {p.id for p in DEMO_PERSONAS}
