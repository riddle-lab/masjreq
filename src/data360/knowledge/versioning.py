"""KP versioning, v1/v2 delta, fingerprint change monitoring, selective regen."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from data360.domain.knowledge import KnowledgeProduct
from data360.knowledge import store
from data360.knowledge.documents import StoredDocument, fingerprint_bytes, get_document
from data360.knowledge.extractor.heuristic import HeuristicExtractor


class SectionDelta(BaseModel):
    section: str
    change_type: str  # added | removed | changed | unchanged
    before: Any = None
    after: Any = None


class KpDelta(BaseModel):
    kp_id: str
    from_version: str
    to_version: str
    sections: list[SectionDelta] = Field(default_factory=list)
    reapproval_required: bool = True
    summary: str = ""


class FingerprintChange(BaseModel):
    document_id: str
    document_name: str
    previous_fingerprint: str
    current_fingerprint: str
    affected_kp_ids: list[str] = Field(default_factory=list)
    material: bool = True


def compare_kps(before: KnowledgeProduct, after: KnowledgeProduct) -> KpDelta:
    sections: list[SectionDelta] = []

    def track(section: str, b: Any, a: Any) -> None:
        if b == a:
            sections.append(SectionDelta(section=section, change_type="unchanged", before=b, after=a))
        elif b in (None, "", [], {}) and a not in (None, "", [], {}):
            sections.append(SectionDelta(section=section, change_type="added", before=b, after=a))
        elif a in (None, "", [], {}) and b not in (None, "", [], {}):
            sections.append(SectionDelta(section=section, change_type="removed", before=b, after=a))
        else:
            sections.append(SectionDelta(section=section, change_type="changed", before=b, after=a))

    track("business_summary", before.business_summary, after.business_summary)
    track("decisions_supported", before.decisions_supported, after.decisions_supported)
    track(
        "rules",
        [{"id": r.id, "rule": r.business_rule} for r in before.rules],
        [{"id": r.id, "rule": r.business_rule} for r in after.rules],
    )
    track(
        "thresholds_and_limits",
        [{"name": t.name, "value": t.value, "unit": t.unit} for t in before.thresholds_and_limits],
        [{"name": t.name, "value": t.value, "unit": t.unit} for t in after.thresholds_and_limits],
    )
    track(
        "exceptions",
        [{"name": e.name, "applies": e.if_exception_applies} for e in before.exceptions],
        [{"name": e.name, "applies": e.if_exception_applies} for e in after.exceptions],
    )
    track("decision_flow", before.decision_flow.steps, after.decision_flow.steps)
    track("keywords", before.keywords, after.keywords)
    track("owner", before.owner, after.owner)

    changed = [s for s in sections if s.change_type != "unchanged"]
    reapproval = any(
        s.section in {"rules", "thresholds_and_limits", "exceptions", "decisions_supported"}
        and s.change_type != "unchanged"
        for s in sections
    )
    summary = (
        f"{len(changed)} section(s) changed between v{before.version} and v{after.version}."
        if changed
        else "No material differences."
    )
    return KpDelta(
        kp_id=after.id,
        from_version=before.version,
        to_version=after.version,
        sections=sections,
        reapproval_required=reapproval,
        summary=summary,
    )


def delta_by_ids(kp_id: str, from_version: str, to_version: str | None = None) -> KpDelta:
    before = store.load_version(kp_id, from_version)
    if before is None:
        raise KeyError(f"Version not found: {kp_id}@{from_version}")
    if to_version:
        after = store.load_version(kp_id, to_version)
        if after is None:
            raise KeyError(f"Version not found: {kp_id}@{to_version}")
    else:
        after = store.get_kp(kp_id)
        if after is None:
            raise KeyError(f"Unknown KP: {kp_id}")
    return compare_kps(before, after)


def scan_document_fingerprint_changes() -> list[FingerprintChange]:
    """KP-11: identify KPs whose source document fingerprint drifted."""
    changes: list[FingerprintChange] = []
    by_doc: dict[str, list[KnowledgeProduct]] = {}
    for kp in store.list_kps():
        doc_id = kp.source.document_id or ""
        if not doc_id:
            continue
        by_doc.setdefault(doc_id, []).append(kp)

    for doc_id, kps in by_doc.items():
        doc = get_document(doc_id)
        if doc is None:
            continue
        # Compare stored doc fingerprint to bytes on disk if present
        from pathlib import Path

        storage = Path(doc.storage_path) if doc.storage_path else None
        if storage and storage.exists():
            current_fp = fingerprint_bytes(storage.read_bytes())
        else:
            current_fp = doc.fingerprint

        drifted = [kp for kp in kps if kp.source_fingerprint and kp.source_fingerprint != current_fp]
        if not drifted and all(kp.source_fingerprint == current_fp for kp in kps):
            continue
        if drifted or any(kp.source_fingerprint != doc.fingerprint for kp in kps):
            prev = next((kp.source_fingerprint for kp in kps if kp.source_fingerprint), doc.fingerprint)
            if prev == current_fp:
                continue
            changes.append(
                FingerprintChange(
                    document_id=doc_id,
                    document_name=doc.name,
                    previous_fingerprint=prev,
                    current_fingerprint=current_fp,
                    affected_kp_ids=[kp.id for kp in kps],
                    material=True,
                )
            )
    return changes


def selective_regenerate(
    document: StoredDocument,
    *,
    kp_ids: list[str] | None = None,
    config_version: str = "1.0.0",
) -> dict[str, Any]:
    """KP-12: regenerate only affected KPs; keep effective version until replacement approved."""
    extractor = HeuristicExtractor()
    result = extractor.extract(document, config_version=config_version)
    wanted = set(kp_ids) if kp_ids else {kp.id for kp in result.knowledge_products}

    regenerated: list[str] = []
    deltas: list[KpDelta] = []
    for proposed in result.knowledge_products:
        if proposed.id not in wanted:
            continue
        existing = store.get_kp(proposed.id)
        if existing is None:
            proposed.status = "ready_for_review"
            proposed.governance.status = "ready_for_review"
            store.save_kp(proposed)
            regenerated.append(proposed.id)
            continue

        # Archive current effective version; write draft revision with bumped minor
        from data360.knowledge.review import _bump_version

        draft = proposed.model_copy(deep=True)
        draft.version = _bump_version(existing.version)
        draft.governance.version = draft.version
        draft.status = "ready_for_review"
        draft.governance.status = "ready_for_review"
        draft.governance.authoritative = False
        draft.source_fingerprint = document.fingerprint
        # Existing effective stays until replacement approved — keep on disk via archive
        store.save_kp(existing, archive_version=True)
        # Save draft as current working copy (demo: replaces file but archives prior)
        # Re-save existing archive already done; now write draft
        delta = compare_kps(existing, draft)
        store.save_kp(draft, archive_version=False)
        regenerated.append(draft.id)
        deltas.append(delta)

    return {
        "document_id": document.id,
        "regenerated": regenerated,
        "deltas": [d.model_dump(mode="json") for d in deltas],
        "note": (
            "Selective regeneration complete. Prior effective versions archived; "
            "replacement drafts require SME review/approval before becoming authoritative."
        ),
    }
