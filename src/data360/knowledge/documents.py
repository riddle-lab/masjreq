"""Document ingestion for PDF, DOCX, and TXT (KP-03)."""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

from data360.knowledge.paths import documents_dir, index_dir

log = structlog.get_logger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


class DocumentPage(BaseModel):
    page: int
    text: str
    section: str = ""


class StoredDocument(BaseModel):
    id: str
    name: str
    filename: str
    content_type: str = "text/plain"
    version: str = "1"
    fingerprint: str
    uploaded_at: str
    uploaded_by: str = "system"
    domain_hint: str = ""
    business_unit: str = "Treasury"
    char_count: int = 0
    page_count: int = 0
    pages: list[DocumentPage] = Field(default_factory=list)
    storage_path: str = ""


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fingerprint_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint_text(text: str) -> str:
    return fingerprint_bytes(text.encode("utf-8"))


def _split_pages_from_text(text: str) -> list[DocumentPage]:
    """Split on form-feed or '--- Page N ---' markers; else chunk by ~1800 chars."""
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    form_feed_parts = [p.strip() for p in normalized.split("\f") if p.strip()]
    if len(form_feed_parts) > 1:
        return [
            DocumentPage(page=i + 1, text=part, section=_guess_section(part))
            for i, part in enumerate(form_feed_parts)
        ]

    page_marker = re.compile(r"(?m)^---\s*Page\s+(\d+)\s*---\s*$")
    if page_marker.search(normalized):
        parts = page_marker.split(normalized)
        # split yields [pre, num, body, num, body, ...]
        pages: list[DocumentPage] = []
        if parts[0].strip():
            pages.append(
                DocumentPage(page=1, text=parts[0].strip(), section=_guess_section(parts[0]))
            )
        i = 1
        while i + 1 < len(parts):
            num = int(parts[i])
            body = parts[i + 1].strip()
            pages.append(DocumentPage(page=num, text=body, section=_guess_section(body)))
            i += 2
        return pages

    # Soft chunking for long plain text
    chunk_size = 1800
    if len(normalized) <= chunk_size:
        return [DocumentPage(page=1, text=normalized, section=_guess_section(normalized))]

    pages = []
    start = 0
    page_no = 1
    while start < len(normalized):
        end = min(len(normalized), start + chunk_size)
        if end < len(normalized):
            # break on paragraph
            br = normalized.rfind("\n\n", start, end)
            if br > start + 400:
                end = br
        chunk = normalized[start:end].strip()
        if chunk:
            pages.append(DocumentPage(page=page_no, text=chunk, section=_guess_section(chunk)))
            page_no += 1
        start = end if end > start else end + 1
    return pages


def _guess_section(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if re.match(r"^(section|chapter|part|policy|article)\b", stripped, re.I):
            return stripped[:120]
        if stripped.isupper() and 3 < len(stripped) < 80:
            return stripped[:120]
        if re.match(r"^\d+(\.\d+)*\s+\S", stripped):
            return stripped[:120]
        break
    return ""


def extract_text_from_bytes(filename: str, data: bytes) -> tuple[str, list[DocumentPage]]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: pdf, docx, txt.")

    if ext in {".txt", ".md"}:
        text = data.decode("utf-8", errors="replace")
        return text, _split_pages_from_text(text)

    if ext == ".docx":
        text = _extract_docx(data)
        return text, _split_pages_from_text(text)

    if ext == ".pdf":
        text, pages = _extract_pdf(data)
        if pages:
            return text, pages
        return text, _split_pages_from_text(text)

    raise ValueError(f"Unsupported file type '{ext}'.")


def _extract_docx(data: bytes) -> str:
    """Parse OOXML docx via stdlib zip/xml (works with WS-A minimal writers)."""
    import zipfile
    from io import BytesIO
    from xml.etree import ElementTree as ET

    try:
        with zipfile.ZipFile(BytesIO(data)) as zf:
            xml = zf.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ValueError("Invalid DOCX file.") from exc

    root = ET.fromstring(xml)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: list[str] = []
    for para in root.findall(".//w:p", ns):
        texts = [node.text or "" for node in para.findall(".//w:t", ns)]
        line = "".join(texts).strip()
        if line:
            paragraphs.append(line)
    if not paragraphs:
        raise ValueError("DOCX contained no extractable text.")
    return "\n\n".join(paragraphs)


def _extract_pdf(data: bytes) -> tuple[str, list[DocumentPage]]:
    """Extract text from simple demo PDFs (WS-A Helvetica Tj streams) or pypdf if present."""
    decoded = data.decode("latin-1", errors="replace")
    tj_matches = re.findall(r"\((?:\\.|[^\\)])*\)\s*Tj", decoded)
    if tj_matches:
        lines: list[str] = []
        for token in tj_matches:
            inner = token[1 : token.rfind(")")]
            inner = inner.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
            lines.append(inner)
        text = "\n".join(line for line in lines if line.strip())
        if text.strip():
            return text, _split_pages_from_text(text)

    try:
        from io import BytesIO

        from pypdf import PdfReader  # type: ignore[import-untyped]
    except ImportError as exc:
        raise ValueError(
            "Could not extract PDF text with the built-in parser, and pypdf is not installed. "
            "Upload TXT/DOCX or install pypdf."
        ) from exc

    reader = PdfReader(BytesIO(data))
    pages: list[DocumentPage] = []
    texts: list[str] = []
    for i, page in enumerate(reader.pages):
        raw = page.extract_text() or ""
        cleaned = raw.strip()
        texts.append(cleaned)
        pages.append(DocumentPage(page=i + 1, text=cleaned, section=_guess_section(cleaned)))
    return "\n\n".join(texts), pages


def _doc_meta_path(doc_id: str) -> Path:
    return index_dir() / f"doc_{doc_id}.json"


def save_document_meta(doc: StoredDocument) -> Path:
    path = _doc_meta_path(doc.id)
    path.write_text(doc.model_dump_json(indent=2), encoding="utf-8")
    return path


def get_document(doc_id: str) -> StoredDocument | None:
    path = _doc_meta_path(doc_id)
    if not path.exists():
        return None
    return StoredDocument.model_validate_json(path.read_text(encoding="utf-8"))


def list_documents() -> list[StoredDocument]:
    docs: list[StoredDocument] = []
    for path in sorted(index_dir().glob("doc_*.json")):
        try:
            docs.append(StoredDocument.model_validate_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            log.warning("document_meta_load_failed", path=str(path), error=str(exc))
    return docs


def find_document_by_fingerprint(fingerprint: str) -> StoredDocument | None:
    for doc in list_documents():
        if doc.fingerprint == fingerprint:
            return doc
    return None


def ingest_document(
    *,
    filename: str,
    data: bytes,
    uploaded_by: str = "system",
    domain_hint: str = "",
    business_unit: str = "Treasury",
    document_id: str | None = None,
) -> StoredDocument:
    text, pages = extract_text_from_bytes(filename, data)
    fp = fingerprint_bytes(data)
    existing = find_document_by_fingerprint(fp)
    if existing is not None:
        log.info("document_reuse", document_id=existing.id, fingerprint=fp)
        return existing

    doc_id = document_id or f"DOC-{uuid.uuid4().hex[:10].upper()}"
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
    storage = documents_dir() / f"{doc_id}__{safe_name}"
    storage.write_bytes(data)

    # Also keep extracted text for side-view without re-parse
    text_path = documents_dir() / f"{doc_id}.txt"
    text_path.write_text(text, encoding="utf-8")

    doc = StoredDocument(
        id=doc_id,
        name=Path(filename).stem.replace("_", " "),
        filename=Path(filename).name,
        content_type=_content_type(filename),
        fingerprint=fp,
        uploaded_at=_utc_now(),
        uploaded_by=uploaded_by,
        domain_hint=domain_hint,
        business_unit=business_unit,
        char_count=len(text),
        page_count=len(pages),
        pages=pages,
        storage_path=str(storage),
    )
    save_document_meta(doc)
    log.info(
        "document_ingested",
        document_id=doc.id,
        pages=doc.page_count,
        fingerprint=fp[:12],
    )
    return doc


def ingest_text_document(
    *,
    name: str,
    text: str,
    uploaded_by: str = "system",
    domain_hint: str = "",
    business_unit: str = "Treasury",
    document_id: str | None = None,
) -> StoredDocument:
    return ingest_document(
        filename=f"{name}.txt",
        data=text.encode("utf-8"),
        uploaded_by=uploaded_by,
        domain_hint=domain_hint,
        business_unit=business_unit,
        document_id=document_id,
    )


def document_full_text(doc: StoredDocument) -> str:
    text_path = documents_dir() / f"{doc.id}.txt"
    if text_path.exists():
        return text_path.read_text(encoding="utf-8")
    return "\n\n".join(p.text for p in doc.pages)


def _content_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain",
        ".md": "text/markdown",
    }.get(ext, "application/octet-stream")


def documents_index_payload() -> list[dict[str, Any]]:
    return [
        {
            "id": d.id,
            "name": d.name,
            "filename": d.filename,
            "fingerprint": d.fingerprint,
            "version": d.version,
            "page_count": d.page_count,
            "uploaded_at": d.uploaded_at,
            "domain_hint": d.domain_hint,
            "business_unit": d.business_unit,
        }
        for d in list_documents()
    ]
