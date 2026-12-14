"""Overlap and conflict detection with side-by-side comparison (no auto-merge)."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from data360.domain.knowledge import KnowledgeProduct, ThresholdLimit
from data360.knowledge import store

ConflictKind = Literal[
    "threshold_mismatch",
    "overlapping_rules",
    "contradicting_exception",
    "ownership_conflict",
    "enterprise_vs_domain",
    "old_vs_new",
    "topical_overlap",
]


class ConflictSide(BaseModel):
    kp_id: str
    name: str
    owner: str
    status: str
    version: str
    domain: str
    highlight: str = ""
    threshold: ThresholdLimit | None = None
    rule_ids: list[str] = Field(default_factory=list)


class ConflictFinding(BaseModel):
    id: str
    kind: ConflictKind
    severity: Literal["high", "medium", "low"] = "medium"
    title: str
    summary: str
    overlap_score: float = 0.0
    left: ConflictSide
    right: ConflictSide
    owner_decision_options: list[str] = Field(
        default_factory=lambda: [
            "keep_one_authoritative",
            "mark_separate_use_cases",
            "retire_one",
            "supersede",
            "escalate_central_governance",
        ]
    )
    suggested_authoritative: str | None = None
    auto_merged: bool = False  # always False — never auto-merge


class OwnerConflictDecision(BaseModel):
    conflict_id: str
    decision: str
    authoritative_kp_id: str | None = None
    comment: str = ""
    actor: str = "governance_lead"


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _kp_topic_tokens(kp: KnowledgeProduct) -> set[str]:
    parts = [
        kp.name,
        kp.business_summary,
        " ".join(kp.keywords),
        " ".join(kp.synonyms),
        " ".join(kp.decisions_supported),
        " ".join(r.business_rule for r in kp.rules),
        " ".join(t.name for t in kp.thresholds_and_limits),
    ]
    return _tokenize(" ".join(parts))


def _threshold_map(kp: KnowledgeProduct) -> dict[str, ThresholdLimit]:
    return {t.name.lower(): t for t in kp.thresholds_and_limits}


def detect_conflicts(kps: list[KnowledgeProduct] | None = None) -> list[ConflictFinding]:
    products = kps if kps is not None else store.list_kps()
    findings: list[ConflictFinding] = []
    n = len(products)
    for i in range(n):
        for j in range(i + 1, n):
            left, right = products[i], products[j]
            findings.extend(_compare_pair(left, right))
    # Stable order: high severity first
    severity_rank = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (severity_rank.get(f.severity, 9), -f.overlap_score, f.id))
    return findings


def _compare_pair(left: KnowledgeProduct, right: KnowledgeProduct) -> list[ConflictFinding]:
    out: list[ConflictFinding] = []
    overlap = _jaccard(_kp_topic_tokens(left), _kp_topic_tokens(right))
    pair_id = f"CF-{left.id}__{right.id}"

    # Threshold mismatches on same-ish names or utilization/dti/lcr family
    l_th = _threshold_map(left)
    r_th = _threshold_map(right)
    families = {
        "utilization": ("utilization", "util", "refer"),
        "dti": ("dti", "debt"),
        "lcr": ("lcr",),
        "bureau": ("bureau", "score"),
    }
    for family, keys in families.items():
        l_hit = next((t for name, t in l_th.items() if any(k in name for k in keys)), None)
        r_hit = next((t for name, t in r_th.items() if any(k in name for k in keys)), None)
        if l_hit and r_hit and l_hit.value != r_hit.value:
            out.append(
                ConflictFinding(
                    id=f"{pair_id}-{family}",
                    kind="threshold_mismatch",
                    severity="high",
                    title=f"{family} threshold mismatch",
                    summary=(
                        f"{left.name} uses {l_hit.name}={l_hit.value} {l_hit.unit}; "
                        f"{right.name} uses {r_hit.name}={r_hit.value} {r_hit.unit}. "
                        "Owner must decide — never auto-merged."
                    ),
                    overlap_score=max(overlap, 0.35),
                    left=ConflictSide(
                        kp_id=left.id,
                        name=left.name,
                        owner=left.owner,
                        status=left.status,
                        version=left.version,
                        domain=left.domain,
                        highlight=f"{l_hit.name} = {l_hit.value}",
                        threshold=l_hit,
                    ),
                    right=ConflictSide(
                        kp_id=right.id,
                        name=right.name,
                        owner=right.owner,
                        status=right.status,
                        version=right.version,
                        domain=right.domain,
                        highlight=f"{r_hit.name} = {r_hit.value}",
                        threshold=r_hit,
                    ),
                    suggested_authoritative=_prefer_authoritative(left, right),
                )
            )

    # Ownership conflict
    if (
        overlap >= 0.25
        and left.owner
        and right.owner
        and left.owner != right.owner
        and (left.domain == right.domain or overlap >= 0.35)
    ):
        out.append(
            ConflictFinding(
                id=f"{pair_id}-owner",
                kind="ownership_conflict",
                severity="medium",
                title="Two owners for overlapping policy area",
                summary=(
                    f"{left.owner} owns {left.id}; {right.owner} owns {right.id} "
                    f"(topic overlap {overlap:.0%})."
                ),
                overlap_score=overlap,
                left=_side(left),
                right=_side(right),
                suggested_authoritative=_prefer_authoritative(left, right),
            )
        )

    # Enterprise vs desk / domain
    left_enterprise = "enterprise" in left.business_summary.lower() or left.status in {
        "approved",
        "published",
    }
    right_desk = any(
        x in (right.name + right.business_summary).lower()
        for x in ("desk", "guideline", "informal", "flyer", "outdated")
    )
    right_enterprise = "enterprise" in right.business_summary.lower() or right.status in {
        "approved",
        "published",
    }
    left_desk = any(
        x in (left.name + left.business_summary).lower()
        for x in ("desk", "guideline", "informal", "flyer", "outdated")
    )
    if overlap >= 0.2 and ((left_enterprise and right_desk) or (right_enterprise and left_desk)):
        out.append(
            ConflictFinding(
                id=f"{pair_id}-ent-domain",
                kind="enterprise_vs_domain",
                severity="high",
                title="Enterprise policy vs desk/domain guidance",
                summary=(
                    "Overlapping guidance between enterprise policy and local desk/marketing "
                    f"note (overlap {overlap:.0%}). Enterprise should prevail for pre-deal checks "
                    "unless owner explicitly decides otherwise."
                ),
                overlap_score=overlap,
                left=_side(left),
                right=_side(right),
                suggested_authoritative=_prefer_authoritative(left, right),
            )
        )

    # Old vs new (version / superseded wording)
    if overlap >= 0.3:
        left_old = "superseded" in left.business_summary.lower() or left.status == "superseded"
        right_old = "superseded" in right.business_summary.lower() or right.status == "superseded"
        if left_old ^ right_old:
            out.append(
                ConflictFinding(
                    id=f"{pair_id}-oldnew",
                    kind="old_vs_new",
                    severity="medium",
                    title="Old vs new guidance",
                    summary="Related KPs appear to represent superseded and current guidance.",
                    overlap_score=overlap,
                    left=_side(left),
                    right=_side(right),
                    suggested_authoritative=_prefer_authoritative(left, right),
                )
            )

    # Topical overlap flag even without threshold clash (20-30%+)
    if overlap >= 0.25 and not out:
        out.append(
            ConflictFinding(
                id=f"{pair_id}-overlap",
                kind="topical_overlap",
                severity="low",
                title="Topical overlap",
                summary=(
                    f"{left.name} and {right.name} share ~{overlap:.0%} topical tokens. "
                    "Review for potential conflict; no auto-merge."
                ),
                overlap_score=overlap,
                left=_side(left),
                right=_side(right),
            )
        )

    return out


def _side(kp: KnowledgeProduct) -> ConflictSide:
    return ConflictSide(
        kp_id=kp.id,
        name=kp.name,
        owner=kp.owner,
        status=kp.status,
        version=kp.version,
        domain=kp.domain,
        highlight=kp.business_summary[:160],
        rule_ids=[r.id for r in kp.rules],
    )


def _prefer_authoritative(left: KnowledgeProduct, right: KnowledgeProduct) -> str:
    rank = {
        "published": 5,
        "approved": 4,
        "in_review": 2,
        "ready_for_review": 1,
        "extracted": 1,
        "draft": 0,
        "superseded": -1,
        "retired": -2,
        "expired": -1,
    }
    left_score = rank.get(left.status, 0) + (2 if left.governance.authoritative else 0)
    right_score = rank.get(right.status, 0) + (2 if right.governance.authoritative else 0)
    # Prefer non-desk wording
    if "desk" in left.name.lower() or "flyer" in left.name.lower():
        left_score -= 2
    if "desk" in right.name.lower() or "flyer" in right.name.lower():
        right_score -= 2
    return left.id if left_score >= right_score else right.id


def apply_owner_decision(decision: OwnerConflictDecision) -> dict[str, Any]:
    """Record owner decision only — never auto-merge content."""
    findings = {f.id: f for f in detect_conflicts()}
    finding = findings.get(decision.conflict_id)
    if finding is None:
        raise KeyError(f"Unknown conflict: {decision.conflict_id}")

    touched: list[str] = []
    if decision.decision == "keep_one_authoritative" and decision.authoritative_kp_id:
        for kp_id in (finding.left.kp_id, finding.right.kp_id):
            kp = store.get_kp(kp_id)
            if kp is None:
                continue
            if kp_id == decision.authoritative_kp_id:
                kp.governance.authoritative = True
                if kp.status not in {"approved", "published"}:
                    kp.status = "approved"
                    kp.governance.status = "approved"
            else:
                kp.governance.authoritative = False
            from data360.domain.knowledge import AuditEvent
            from data360.knowledge.review import _utc_now

            kp.audit_trail.append(
                AuditEvent(
                    ts=_utc_now(),
                    actor=decision.actor,
                    action="conflict_decision",
                    detail=f"{decision.decision}: {decision.comment}".strip(),
                    change_reason=decision.conflict_id,
                    comment=decision.comment,
                )
            )
            store.save_kp(kp)
            touched.append(kp_id)
    elif decision.decision == "retire_one" and decision.authoritative_kp_id:
        for kp_id in (finding.left.kp_id, finding.right.kp_id):
            if kp_id == decision.authoritative_kp_id:
                continue
            kp = store.get_kp(kp_id)
            if kp is None:
                continue
            kp.status = "retired"
            kp.governance.status = "retired"
            kp.governance.authoritative = False
            store.save_kp(kp)
            touched.append(kp_id)
    elif decision.decision == "supersede" and decision.authoritative_kp_id:
        for kp_id in (finding.left.kp_id, finding.right.kp_id):
            if kp_id == decision.authoritative_kp_id:
                continue
            kp = store.get_kp(kp_id)
            if kp is None:
                continue
            kp.status = "superseded"
            kp.governance.status = "superseded"
            kp.governance.authoritative = False
            store.save_kp(kp)
            touched.append(kp_id)

    return {
        "conflict_id": decision.conflict_id,
        "decision": decision.decision,
        "auto_merged": False,
        "touched_kp_ids": touched,
        "message": "Owner decision recorded. Content was not auto-merged.",
    }
