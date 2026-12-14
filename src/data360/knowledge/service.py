"""Knowledge control-plane service — orchestration for WS-C APIs."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import structlog

from data360.config.settings import get_settings
from data360.domain.knowledge import KnowledgeProduct
from data360.knowledge import catalog, conflicts, store, versioning
from data360.knowledge.access import grant_sharing, persona_business_unit, revoke_sharing
from data360.knowledge.config import (
    active_config_version,
    config_public_payload,
    ensure_default_configs,
    update_config,
)
from data360.knowledge.documents import (
    StoredDocument,
    document_full_text,
    get_document,
    ingest_document,
    list_documents,
)
from data360.knowledge.extractor.base import ExtractionManifest, ProposedKpBoundary
from data360.knowledge.extractor.heuristic import HeuristicExtractor
from data360.knowledge.extractor.llm import LlmExtractor
from data360.knowledge.mcp import list_mcp_resources, mcp_tool_descriptor, read_mcp_resource
from data360.knowledge.review import ReviewRequest, pending_reviews, review_kp

log = structlog.get_logger(__name__)

POLICY_DOCS_ROOT = Path("data/docs")


class KnowledgeService:
    def __init__(self) -> None:
        self.heuristic = HeuristicExtractor()
        self.llm = LlmExtractor(provider=None, fallback_heuristic=True)
        self._ensure_ready()

    def _ensure_ready(self) -> None:
        ensure_default_configs()
        written = store.materialize_seed_kps()
        if written:
            log.info("seed_kps_materialized", count=len(written), ids=written)
        # Import WS-A policy docs into KP document index (idempotent by fingerprint)
        self.import_policy_docs()

    def status(self) -> dict[str, Any]:
        kps = store.list_kps()
        approved = sum(1 for k in kps if k.status in {"approved", "published"})
        return {
            "status": "ok",
            "workstream": "knowledge",
            "ready": True,
            "kp_count": len(kps),
            "approved_count": approved,
            "document_count": len(list_documents()),
            "extractor": "heuristic",
            "llm_extractor": "pluggable_fallback_heuristic",
            "config_version": active_config_version(),
        }

    def import_policy_docs(self, root: Path | None = None) -> list[str]:
        settings = get_settings()
        base = root or (Path(settings.data_root) / "docs")
        if not base.exists():
            # Fall back to repo-relative path when data_root differs
            base = POLICY_DOCS_ROOT
        if not base.exists():
            return []
        imported: list[str] = []
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md"}:
                continue
            try:
                data = path.read_bytes()
                domain_hint = _domain_hint_from_path(path)
                doc = ingest_document(
                    filename=path.name,
                    data=data,
                    uploaded_by="simdata",
                    domain_hint=domain_hint,
                    business_unit=_bu_from_domain(domain_hint),
                    document_id=_stable_doc_id(path),
                )
                imported.append(doc.id)
            except (OSError, ValueError) as exc:
                log.warning("policy_doc_import_failed", path=str(path), error=str(exc))
        return imported

    # --- documents ---
    def upload_document(
        self,
        *,
        filename: str,
        data: bytes,
        uploaded_by: str = "system",
        domain_hint: str = "",
        business_unit: str = "Treasury",
    ) -> StoredDocument:
        return ingest_document(
            filename=filename,
            data=data,
            uploaded_by=uploaded_by,
            domain_hint=domain_hint,
            business_unit=business_unit,
        )

    def list_documents(self) -> list[StoredDocument]:
        return list_documents()

    def get_document(self, document_id: str) -> StoredDocument:
        doc = get_document(document_id)
        if doc is None:
            raise KeyError(f"Unknown document: {document_id}")
        return doc

    def document_side_view(self, document_id: str) -> dict[str, Any]:
        doc = self.get_document(document_id)
        return {
            "id": doc.id,
            "name": doc.name,
            "filename": doc.filename,
            "fingerprint": doc.fingerprint,
            "page_count": doc.page_count,
            "pages": [p.model_dump() for p in doc.pages],
            "full_text_preview": document_full_text(doc)[:4000],
        }

    # --- extract ---
    def discover(
        self,
        document_id: str,
        *,
        config_version: str | None = None,
        domain: str | None = None,
        use_llm: bool = False,
    ) -> ExtractionManifest:
        doc = self.get_document(document_id)
        cfg = config_version or active_config_version(domain)
        extractor = self.llm if use_llm else self.heuristic
        return extractor.discover(doc, config_version=cfg, domain=domain)

    def extract(
        self,
        document_id: str,
        *,
        config_version: str | None = None,
        domain: str | None = None,
        approved_boundaries: list[dict[str, Any]] | None = None,
        persist: bool = True,
        use_llm: bool = False,
    ) -> dict[str, Any]:
        doc = self.get_document(document_id)
        cfg = config_version or active_config_version(domain)
        boundaries = None
        if approved_boundaries is not None:
            boundaries = [ProposedKpBoundary.model_validate(b) for b in approved_boundaries]
        extractor = self.llm if use_llm else self.heuristic
        result = extractor.extract(
            doc,
            approved_boundaries=boundaries,
            config_version=cfg,
            domain=domain,
        )
        saved: list[str] = []
        if persist:
            for kp in result.knowledge_products:
                # Do not silently overwrite approved authoritative KPs
                existing = store.get_kp(kp.id)
                if existing and existing.status in {"approved", "published"} and existing.governance.authoritative:
                    # Write as draft revision identity with version bump marker in audit only
                    from data360.knowledge.review import _bump_version

                    kp.version = _bump_version(existing.version)
                    kp.governance.version = kp.version
                    kp.status = "ready_for_review"
                    kp.governance.status = "ready_for_review"
                    kp.governance.authoritative = False
                    store.save_kp(existing, archive_version=True)
                store.save_kp(kp)
                saved.append(kp.id)
        return {
            "manifest": result.manifest.model_dump(mode="json"),
            "knowledge_products": [kp.model_dump(mode="json") for kp in result.knowledge_products],
            "saved": saved,
            "extractor": result.extractor_name,
        }

    # --- KP CRUD / catalog ---
    def list_kps(
        self,
        *,
        domain: str | None = None,
        status: str | None = None,
        q: str = "",
        approved_effective_only: bool = False,
        persona: str | None = None,
    ) -> list[KnowledgeProduct]:
        return catalog.search_catalog(
            q=q,
            domain=domain,
            status=status,
            approved_effective_only=approved_effective_only,
            persona_bu=persona_business_unit(persona),
        )

    def get_kp(self, kp_id: str) -> KnowledgeProduct:
        kp = store.get_kp(kp_id)
        if kp is None:
            raise KeyError(f"Unknown KP: {kp_id}")
        return kp

    def review(self, kp_id: str, request: ReviewRequest) -> dict[str, Any]:
        result = review_kp(kp_id, request)
        return {
            "kp": result.kp.model_dump(mode="json"),
            "routed_to_supervisor": result.routed_to_supervisor,
            "message": result.message,
        }

    def pending(self, *, supervisor_only: bool = False) -> list[KnowledgeProduct]:
        return pending_reviews(supervisor_only=supervisor_only)

    def search(self, **kwargs: Any) -> list[KnowledgeProduct]:
        return catalog.search_catalog(**kwargs)

    def conflicts(self) -> list[dict[str, Any]]:
        return [c.model_dump(mode="json") for c in conflicts.detect_conflicts()]

    def resolve_conflict(self, payload: dict[str, Any]) -> dict[str, Any]:
        decision = conflicts.OwnerConflictDecision.model_validate(payload)
        return conflicts.apply_owner_decision(decision)

    def delta(self, kp_id: str, from_version: str, to_version: str | None = None) -> dict[str, Any]:
        return versioning.delta_by_ids(kp_id, from_version, to_version).model_dump(mode="json")

    def fingerprint_scan(self) -> list[dict[str, Any]]:
        return [c.model_dump(mode="json") for c in versioning.scan_document_fingerprint_changes()]

    def selective_regen(self, document_id: str, kp_ids: list[str] | None = None) -> dict[str, Any]:
        doc = self.get_document(document_id)
        return versioning.selective_regenerate(doc, kp_ids=kp_ids)

    def config(self) -> dict[str, Any]:
        return config_public_payload()

    def update_domain_config(self, domain: str, updates: dict[str, Any], actor: str) -> dict[str, Any]:
        cfg = update_config(domain, updates=updates, actor=actor)
        return cfg.model_dump(mode="json")

    def share(self, kp_id: str, to_bu: str, granted_by: str, purpose: str = "") -> KnowledgeProduct:
        return grant_sharing(kp_id, to_bu=to_bu, granted_by=granted_by, purpose=purpose)

    def unshare(self, kp_id: str, to_bu: str, actor: str) -> KnowledgeProduct:
        return revoke_sharing(kp_id, to_bu=to_bu, actor=actor)

    def mcp_descriptor(self) -> dict[str, Any]:
        return mcp_tool_descriptor()

    def mcp_list(self, q: str = "", domain: str | None = None) -> list[dict[str, Any]]:
        return list_mcp_resources(q=q, domain=domain)

    def mcp_read(self, kp_id: str) -> dict[str, Any]:
        return read_mcp_resource(kp_id)


def _domain_hint_from_path(path: Path) -> str:
    name = path.name.lower()
    if "credit" in name or "fraud" in name or "loan" in name:
        return "credit"
    if "liquidity" in name or "funding" in name or "contingency" in name:
        return "treasury"
    if "fx" in name or "pnl" in name:
        return "treasury"
    if "limit" in name or "collateral" in name or "exposure" in name or "csa" in name:
        return "treasury"
    if "fraud" in name or "reg" in name:
        return "compliance"
    return "treasury"


def _bu_from_domain(domain: str) -> str:
    mapping = {
        "treasury": "Treasury",
        "credit": "Credit",
        "compliance": "Compliance",
        "risk": "Risk",
    }
    return mapping.get(domain.lower(), "Treasury")


def _stable_doc_id(path: Path) -> str:
    # Stable IDs so re-import is idempotent even before fingerprint match
    stem = path.stem.upper().replace("-", "_").replace(" ", "_")
    stem = "".join(ch if ch.isalnum() or ch == "_" else "" for ch in stem)[:40]
    return f"DOC-{stem}"


@lru_cache
def get_knowledge_service() -> KnowledgeService:
    return KnowledgeService()
