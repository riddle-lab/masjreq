"""Catalog search and filtered retrieval (KP-08 / KP-09)."""

from __future__ import annotations

from typing import Any

from data360.domain.knowledge import KnowledgeProduct, KnowledgeProductSummary
from data360.knowledge import store
from data360.knowledge.access import filter_visible


def _matches(kp: KnowledgeProduct, q: str) -> bool:
    needle = q.strip().lower()
    if not needle:
        return True
    haystacks = [
        kp.id,
        kp.name,
        kp.business_summary,
        kp.description,
        kp.domain,
        kp.sub_domain,
        kp.owner,
        " ".join(kp.keywords),
        " ".join(kp.synonyms),
        " ".join(kp.decisions_supported),
        " ".join(e.entity for e in kp.entities),
        " ".join(a for e in kp.entities for a in e.attributes),
        " ".join(r.business_rule for r in kp.rules),
        kp.source.document_name,
        kp.source.document_id,
    ]
    blob = " ".join(haystacks).lower()
    return all(tok in blob for tok in needle.split())


def search_catalog(
    *,
    q: str = "",
    domain: str | None = None,
    status: str | None = None,
    business_unit: str | None = None,
    document_id: str | None = None,
    entity: str | None = None,
    keyword: str | None = None,
    kp_id: str | None = None,
    approved_effective_only: bool = True,
    persona_bu: str | None = None,
    include_shared: bool = True,
) -> list[KnowledgeProduct]:
    results: list[KnowledgeProduct] = []
    for kp in store.list_kps():
        if kp_id and kp.id != kp_id:
            continue
        if domain and kp.domain.lower() != domain.lower():
            continue
        if status and kp.status != status:
            continue
        if business_unit and kp.business_unit.lower() != business_unit.lower():
            continue
        if document_id and kp.source.document_id != document_id:
            continue
        if entity:
            ents = {e.entity.lower() for e in kp.entities} | {
                a.lower() for e in kp.entities for a in e.attributes
            }
            if entity.lower() not in ents:
                continue
        if keyword:
            keys = {k.lower() for k in kp.keywords + kp.synonyms}
            if keyword.lower() not in keys and keyword.lower() not in kp.business_summary.lower():
                continue
        if approved_effective_only and status is None:
            if kp.status not in {"approved", "published"}:
                continue
            if kp.status in {"expired", "retired", "superseded"}:
                continue
            # Expiring soon still effective
        if q and not _matches(kp, q):
            continue
        results.append(kp)

    visible = filter_visible(results, persona_bu=persona_bu, include_shared=include_shared)
    visible.sort(key=lambda k: (k.domain, k.name))
    return visible


def to_summaries(kps: list[KnowledgeProduct]) -> list[KnowledgeProductSummary]:
    return [
        KnowledgeProductSummary(
            id=kp.id,
            name=kp.name,
            domain=kp.domain,
            status=kp.status,
            version=kp.version,
            owner=kp.owner,
            business_summary=kp.business_summary,
            business_unit=kp.business_unit,
            confidence_overall=kp.confidence_overall,
        )
        for kp in kps
    ]


def rag_payload(kp: KnowledgeProduct) -> dict[str, Any]:
    """Compact RAG/AI-ready representation (framework-independent)."""
    return {
        "id": kp.id,
        "name": kp.name,
        "domain": kp.domain,
        "version": kp.version,
        "status": kp.status,
        "business_summary": kp.business_summary,
        "decisions_supported": kp.decisions_supported,
        "keywords": kp.keywords,
        "synonyms": kp.synonyms,
        "rules": [
            {
                "id": r.id,
                "name": r.name,
                "business_rule": r.business_rule,
                "if_rule_fails": r.if_rule_fails.model_dump() if r.if_rule_fails else None,
                "source": r.source.model_dump() if r.source else None,
                "confidence": r.confidence.level,
            }
            for r in kp.rules
        ],
        "thresholds_and_limits": [
            {"name": t.name, "value": t.value, "unit": t.unit} for t in kp.thresholds_and_limits
        ],
        "exceptions": [
            {
                "name": e.name,
                "if_exception_applies": e.if_exception_applies,
                "decision": e.decision,
            }
            for e in kp.exceptions
        ],
        "derived_terms": [t.model_dump() for t in kp.derived_terms],
        "owner": kp.owner,
        "use_cases": kp.use_cases,
    }
