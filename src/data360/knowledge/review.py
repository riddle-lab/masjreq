"""Business review, approval workflow, and lifecycle transitions (KP-07/KP-10)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from data360.domain.knowledge import AuditEvent, KnowledgeProduct, KpStatus
from data360.knowledge import store

ReviewAction = Literal["approve", "reject", "return", "edit", "submit", "retire", "publish"]


class ReviewRequest(BaseModel):
    action: ReviewAction
    actor: str = "governance_lead"
    comment: str = ""
    change_reason: str = ""
    edits: dict[str, Any] = Field(default_factory=dict)


class ReviewResult(BaseModel):
    kp: KnowledgeProduct
    routed_to_supervisor: bool = False
    message: str = ""


_TRANSITIONS: dict[str, set[KpStatus]] = {
    "submit": {"in_review"},
    "approve": {"approved", "published"},
    "reject": {"draft"},
    "return": {"ready_for_review"},
    "edit": {"in_review", "ready_for_review"},
    "retire": {"retired"},
    "publish": {"published"},
}


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _bump_version(version: str) -> str:
    parts = version.split(".")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return f"{version}.1"
    while len(nums) < 3:
        nums.append(0)
    nums[1] += 1
    nums[2] = 0
    return ".".join(str(n) for n in nums)


def apply_edits(kp: KnowledgeProduct, edits: dict[str, Any]) -> KnowledgeProduct:
    """Apply plain-English inline edits to editable sections."""
    data = kp.model_dump(mode="json")
    editable = {
        "name",
        "business_summary",
        "description",
        "domain",
        "sub_domain",
        "category",
        "keywords",
        "synonyms",
        "decisions_supported",
        "rules",
        "thresholds_and_limits",
        "exceptions",
        "derived_terms",
        "decision_flow",
        "owner",
        "business_unit",
    }
    for key, value in edits.items():
        if key in editable:
            data[key] = value
        elif key == "governance" and isinstance(value, dict):
            data["governance"] = {**data.get("governance", {}), **value}
    # Keep status/version fields in sync with governance when present
    if "owner" in edits:
        data["governance"]["owner"] = edits["owner"]
    updated = KnowledgeProduct.model_validate(data)
    # Rebuild decision flow step labels if steps list changed
    if "decision_flow" in edits or "rules" in edits:
        steps = updated.decision_flow.steps
        if steps and not updated.decision_flow.nodes:
            from data360.domain.knowledge import DecisionFlowStep

            nodes = []
            for i, step in enumerate(steps):
                nodes.append(
                    DecisionFlowStep(
                        id=f"S{i + 1}",
                        label=str(step).replace("_", " ").title(),
                        description=str(step),
                        next_steps=[f"S{i + 2}"] if i + 1 < len(steps) else [],
                    )
                )
            updated.decision_flow.nodes = nodes
    return updated


def _should_route_supervisor(kp: KnowledgeProduct, action: ReviewAction, before: KnowledgeProduct) -> bool:
    if kp.governance.requires_supervisor:
        return True
    if kp.confidence.level == "low" or kp.confidence_overall == "low":
        return True
    if any(r.confidence.level == "low" for r in kp.rules):
        return True
    if action == "edit":
        # Material rule/threshold change
        before_rules = [r.model_dump() for r in before.rules]
        after_rules = [r.model_dump() for r in kp.rules]
        if before_rules != after_rules:
            return True
        if before.thresholds_and_limits != kp.thresholds_and_limits:
            return True
        if before.exceptions != kp.exceptions:
            return True
    return False


def review_kp(kp_id: str, request: ReviewRequest) -> ReviewResult:
    kp = store.get_kp(kp_id)
    if kp is None:
        raise KeyError(f"Unknown KP: {kp_id}")

    before = kp.model_copy(deep=True)
    now = _utc_now()
    actor = request.actor
    routed = False
    message = ""

    if request.action == "edit":
        kp = apply_edits(kp, request.edits)
        kp.status = "in_review"
        kp.governance.status = "in_review"
        kp.version = _bump_version(kp.version)
        kp.governance.version = kp.version
        routed = _should_route_supervisor(kp, "edit", before)
        if routed:
            kp.governance.requires_supervisor = True
            message = "Material change routed to supervisor/policy owner."
        else:
            message = "Edits applied; decision flow refreshed."
    elif request.action == "submit":
        kp.status = "in_review"
        kp.governance.status = "in_review"
        message = "Submitted for business review."
    elif request.action == "approve":
        routed = _should_route_supervisor(kp, "approve", before) and actor != "governance_lead"
        if routed and kp.governance.requires_supervisor:
            kp.status = "in_review"
            kp.governance.status = "in_review"
            message = "Low-confidence or conflicting rules require supervisor approval."
        else:
            content_changed = before.rules != kp.rules or before.business_summary != kp.business_summary
            if content_changed and request.action == "approve":
                pass  # version already bumped on edit
            kp.status = "approved"
            kp.governance.status = "approved"
            kp.governance.approved_at = now
            kp.governance.approved_by = actor
            kp.governance.last_reviewed_at = now
            kp.governance.last_reviewed_by = actor
            kp.governance.authoritative = True
            kp.governance.requires_supervisor = False
            # Reset review window
            kp.governance.expiry_date = "2027-12-14"
            message = "Approved — authoritative for catalog and runtime consumption."
    elif request.action == "publish":
        if kp.status not in {"approved", "published"}:
            raise ValueError("Only approved KPs can be published.")
        kp.status = "published"
        kp.governance.status = "published"
        kp.governance.authoritative = True
        message = "Published to the enterprise catalog."
    elif request.action == "reject":
        kp.status = "draft"
        kp.governance.status = "draft"
        kp.governance.authoritative = False
        message = "Rejected — returned to draft."
    elif request.action == "return":
        kp.status = "ready_for_review"
        kp.governance.status = "ready_for_review"
        message = "Returned for correction."
    elif request.action == "retire":
        kp.status = "retired"
        kp.governance.status = "retired"
        kp.governance.authoritative = False
        message = "Retired."
    else:
        raise ValueError(f"Unsupported action: {request.action}")

    kp.governance.last_changed_at = now
    kp.governance.last_changed_by = actor
    kp.owner = kp.governance.owner or kp.owner
    kp.status = kp.governance.status

    before_snap = {
        "status": before.status,
        "version": before.version,
        "business_summary": before.business_summary,
        "rules": [r.business_rule for r in before.rules],
    }
    after_snap = {
        "status": kp.status,
        "version": kp.version,
        "business_summary": kp.business_summary,
        "rules": [r.business_rule for r in kp.rules],
    }
    kp.audit_trail.append(
        AuditEvent(
            ts=now,
            actor=actor,
            action=request.action,
            detail=message,
            before=before_snap,
            after=after_snap,
            change_reason=request.change_reason,
            comment=request.comment,
        )
    )
    # Cap audit trail for demo packaging (full trail is in events; YAML stays readable)
    if len(kp.audit_trail) > 40:
        kp.audit_trail = kp.audit_trail[-40:]

    store.save_kp(kp)
    return ReviewResult(kp=kp, routed_to_supervisor=routed, message=message)


def pending_reviews(*, supervisor_only: bool = False) -> list[KnowledgeProduct]:
    pending: list[KnowledgeProduct] = []
    for kp in store.list_kps():
        if kp.status in {"ready_for_review", "in_review", "extracted"}:
            if supervisor_only and not kp.governance.requires_supervisor:
                continue
            pending.append(kp)
    return pending
