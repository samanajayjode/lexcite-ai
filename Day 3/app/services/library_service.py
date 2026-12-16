"""Legal library browser service querying stored Acts, Rules, and statutory sections."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, Section
from app.services.document_service import DocumentService
from app.services.keyword_search_service import KeywordSearchService
from app.services.section_service import SectionService


class LibraryService:
    """Provides document-tree browsing, keyword/section filtering, and verbatim text lookup."""

    def __init__(
        self,
        document_service: DocumentService | None = None,
        section_service: SectionService | None = None,
        keyword_service: KeywordSearchService | None = None,
    ) -> None:
        self.document_service = document_service or DocumentService()
        self.section_service = section_service or SectionService()
        self.keyword_service = keyword_service or self.section_service.keyword_service

    def get_library_tree(
        self,
        db: Session,
        query: str | None = None,
        document_id: int | None = None,
    ) -> dict[str, object]:
        """Return documents with their nested section trees, optionally filtered by query or document."""
        cleaned_query = " ".join((query or "").split()).strip()

        if document_id is not None:
            doc = self.document_service.get_document_by_id(db, document_id)
            docs = [doc] if doc is not None else []
        else:
            docs = self.document_service.list_documents(db)

        if not docs:
            return {
                "query": cleaned_query,
                "document_id": document_id,
                "total_documents": 0,
                "total_sections": 0,
                "documents": [],
            }

        doc_ids = [doc.id for doc in docs]
        sections_stmt = (
            select(Section)
            .where(Section.document_id.in_(doc_ids))
            .order_by(Section.document_id, Section.id)
        )
        all_sections = list(db.scalars(sections_stmt).all())

        # Track keyword FTS relevance scores when a query is present.
        fts_scores: dict[int, float] = {}
        matched_ids: set[int] | None = None
        if cleaned_query:
            matched_ids = set()
            normalized_num = SectionService.normalize_section_number(cleaned_query).lower()
            q_lower = cleaned_query.lower()

            for sec in all_sections:
                sec_num_lower = sec.section_number.lower()
                heading_lower = (sec.heading or "").lower()
                if (
                    normalized_num
                    and (sec_num_lower == normalized_num or normalized_num in sec_num_lower)
                ) or q_lower in heading_lower or q_lower in sec.full_text.lower():
                    matched_ids.add(sec.id)

            fts_hits = self.keyword_service.search(
                db=db,
                query=cleaned_query,
                document_id=document_id,
                limit=max(len(all_sections), 50),
            )
            for hit in fts_hits:
                matched_ids.add(hit.section_id)
                fts_scores[hit.section_id] = max(fts_scores.get(hit.section_id, 0.0), hit.score)

        sections_by_doc: dict[int, list[dict[str, object]]] = {doc.id: [] for doc in docs}
        total_by_doc: dict[int, int] = {doc.id: 0 for doc in docs}

        for sec in all_sections:
            total_by_doc[sec.document_id] += 1
            if matched_ids is not None and sec.id not in matched_ids:
                continue
            sections_by_doc[sec.document_id].append(
                {
                    "id": sec.id,
                    "document_id": sec.document_id,
                    "section_number": sec.section_number,
                    "heading": sec.heading,
                    "page_number": sec.page_number,
                    "source_location": sec.source_location,
                    "viewer_url": f"/documents/{sec.document_id}#section-{sec.id}",
                    "relevance_score": round(fts_scores.get(sec.id, 1.0 if matched_ids else 0.0), 4),
                }
            )

        tree_docs: list[dict[str, object]] = []
        total_matching_sections = 0
        for doc in docs:
            doc_sections = sections_by_doc.get(doc.id, [])
            if cleaned_query and not doc_sections and cleaned_query.lower() not in doc.title.lower():
                continue
            total_matching_sections += len(doc_sections)
            tree_docs.append(
                {
                    "id": doc.id,
                    "title": doc.title,
                    "document_type": doc.document_type,
                    "authority": doc.authority,
                    "publication_date": doc.publication_date,
                    "version": doc.version,
                    "source_url": doc.source_url,
                    "checksum": doc.checksum,
                    "processing_status": doc.processing_status,
                    "total_section_count": total_by_doc.get(doc.id, 0),
                    "matching_section_count": len(doc_sections),
                    "sections": doc_sections,
                }
            )

        return {
            "query": cleaned_query,
            "document_id": document_id,
            "total_documents": len(tree_docs),
            "total_sections": total_matching_sections,
            "documents": tree_docs,
        }

    def get_section_detail(self, db: Session, section_id: int) -> dict[str, object] | None:
        """Fetch full original stored legal text and parent document metadata for one section."""
        sec = self.section_service.get_section_by_id(db, section_id)
        if sec is None or sec.document is None:
            return None
        doc = sec.document
        return {
            "id": sec.id,
            "document_id": sec.document_id,
            "document_title": doc.title,
            "document_type": doc.document_type,
            "authority": doc.authority,
            "publication_date": doc.publication_date,
            "version": doc.version,
            "source_url": doc.source_url,
            "checksum": doc.checksum,
            "processing_status": doc.processing_status,
            "section_number": sec.section_number,
            "heading": sec.heading,
            "full_text": sec.full_text,
            "page_number": sec.page_number,
            "source_location": sec.source_location,
            "viewer_url": f"/documents/{sec.document_id}#section-{sec.id}",
        }
