"""Pluggable extractor protocol (heuristic now; private LLM later via WS-F)."""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, Field

from data360.domain.knowledge import KnowledgeProduct
from data360.knowledge.documents import StoredDocument


class ProposedKpBoundary(BaseModel):
    proposed_id: str
    name: str
    description: str
    domain: str = ""
    sub_domain: str = ""
    source_coverage: list[str] = Field(default_factory=list)
    start_page: int | None = None
    end_page: int | None = None
    confidence: str = "medium"


class ExtractionManifest(BaseModel):
    document_id: str
    config_version: str
    proposed_kps: list[ProposedKpBoundary] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    repeatable_key: str = ""


class ExtractionResult(BaseModel):
    manifest: ExtractionManifest
    knowledge_products: list[KnowledgeProduct] = Field(default_factory=list)
    extractor_name: str = "heuristic"


class Extractor(Protocol):
    name: str

    def discover(
        self,
        document: StoredDocument,
        *,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionManifest: ...

    def extract(
        self,
        document: StoredDocument,
        *,
        approved_boundaries: list[ProposedKpBoundary] | None = None,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionResult: ...
