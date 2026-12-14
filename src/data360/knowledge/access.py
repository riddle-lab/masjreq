"""Business-unit scoped access and explicit sharing consent."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from data360.domain.knowledge import KnowledgeProduct
from data360.knowledge import store

# Demo persona → home business unit
PERSONA_BU: dict[str, str] = {
    "treasury_manager": "Treasury",
    "risk_manager": "Risk",
    "data_engineer": "Data",
    "governance_lead": "Governance",
}

# Governance / Data can see across BUs for demo control-plane views
CROSS_BU_PERSONAS = {"governance_lead", "data_engineer"}


class SharingConsent(BaseModel):
    kp_id: str
    from_bu: str
    to_bu: str
    granted_by: str
    purpose: str = ""
    active: bool = True


class AccessDecision(BaseModel):
    allowed: bool
    reason: str
    role: str = "view"


def persona_business_unit(persona: str | None) -> str | None:
    if not persona:
        return None
    return PERSONA_BU.get(persona)


def can_view(kp: KnowledgeProduct, *, persona: str | None = None, persona_bu: str | None = None) -> AccessDecision:
    if persona in CROSS_BU_PERSONAS:
        return AccessDecision(allowed=True, reason="control_plane_persona", role="approve")
    bu = persona_bu or persona_business_unit(persona)
    if not bu:
        # Demo default: allow read of approved/published when unauthenticated
        if kp.status in {"approved", "published"}:
            return AccessDecision(allowed=True, reason="public_approved_default", role="view")
        return AccessDecision(allowed=False, reason="authentication_required")
    if kp.business_unit.lower() == bu.lower():
        return AccessDecision(allowed=True, reason="owning_bu", role="edit")
    if bu in kp.governance.shared_with_bus or bu.lower() in {
        s.lower() for s in kp.governance.shared_with_bus
    }:
        return AccessDecision(allowed=True, reason="sharing_consent", role="view")
    if kp.status in {"approved", "published"} and bu == "Governance":
        return AccessDecision(allowed=True, reason="governance_oversight", role="approve")
    return AccessDecision(
        allowed=False,
        reason="cross_bu_blocked_without_consent",
    )


def filter_visible(
    kps: list[KnowledgeProduct],
    *,
    persona: str | None = None,
    persona_bu: str | None = None,
    include_shared: bool = True,
) -> list[KnowledgeProduct]:
    visible: list[KnowledgeProduct] = []
    for kp in kps:
        decision = can_view(kp, persona=persona, persona_bu=persona_bu)
        if not decision.allowed:
            continue
        if (
            not include_shared
            and persona_bu
            and kp.business_unit.lower() != persona_bu.lower()
            and decision.reason == "sharing_consent"
        ):
            continue
        visible.append(kp)
    return visible


def grant_sharing(
    kp_id: str,
    *,
    to_bu: str,
    granted_by: str,
    purpose: str = "",
) -> KnowledgeProduct:
    kp = store.get_kp(kp_id)
    if kp is None:
        raise KeyError(f"Unknown KP: {kp_id}")
    shared = list(kp.governance.shared_with_bus)
    if to_bu not in shared:
        shared.append(to_bu)
    kp.governance.shared_with_bus = shared
    from data360.domain.knowledge import AuditEvent
    from data360.knowledge.review import _utc_now

    kp.audit_trail.append(
        AuditEvent(
            ts=_utc_now(),
            actor=granted_by,
            action="share_consent",
            detail=f"Shared with {to_bu}: {purpose}".strip(),
            comment=purpose,
        )
    )
    store.save_kp(kp)
    return kp


def revoke_sharing(kp_id: str, *, to_bu: str, actor: str) -> KnowledgeProduct:
    kp = store.get_kp(kp_id)
    if kp is None:
        raise KeyError(f"Unknown KP: {kp_id}")
    kp.governance.shared_with_bus = [
        b for b in kp.governance.shared_with_bus if b.lower() != to_bu.lower()
    ]
    from data360.domain.knowledge import AuditEvent
    from data360.knowledge.review import _utc_now

    kp.audit_trail.append(
        AuditEvent(
            ts=_utc_now(),
            actor=actor,
            action="share_revoke",
            detail=f"Revoked sharing with {to_bu}",
        )
    )
    store.save_kp(kp)
    return kp


def access_audit_snapshot() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for kp in store.list_kps():
        rows.append(
            {
                "kp_id": kp.id,
                "business_unit": kp.business_unit,
                "shared_with_bus": kp.governance.shared_with_bus,
                "owner": kp.owner,
                "status": kp.status,
            }
        )
    return rows
