"""Hybrid retrieval service combining SQLite FTS5 keyword search and FAISS semantic search."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Section
from app.services.keyword_search_service import KeywordSearchResult, KeywordSearchService
from app.services.section_service import SectionService
from app.services.semantic_search_service import SemanticSearchResult, SemanticSearchService


@dataclass(frozen=True)
class HybridRetrievalResult:
    """Section-level retrieval result fusing keyword BM25 and semantic cosine scores."""

    document_id: int
    document_title: str
    document_type: str
    section_id: int
    section_number: str
    heading: str
    full_text: str
    best_chunk: str
    best_chunk_id: int | None
    keyword_score: float
    semantic_score: float
    hybrid_score: float
    page_number: int | None
    source_location: str
    version: str | None
    publication_date: str | None
    authority: str


class HybridRetrievalService:
    """Combines SQLite FTS5 keyword retrieval and FAISS semantic retrieval per section."""

    def __init__(
        self,
        keyword_service: KeywordSearchService | None = None,
        semantic_service: SemanticSearchService | None = None,
        section_service: SectionService | None = None,
        keyword_weight: float | None = None,
        semantic_weight: float | None = None,
        top_k: int | None = None,
        candidate_k: int | None = None,
    ) -> None:
        self.keyword_service = keyword_service or KeywordSearchService()
        self.semantic_service = semantic_service or SemanticSearchService()
        self.section_service = section_service or SectionService(keyword_service=self.keyword_service)

        self.keyword_weight = settings.keyword_weight if keyword_weight is None else float(keyword_weight)
        self.semantic_weight = settings.semantic_weight if semantic_weight is None else float(semantic_weight)
        if self.keyword_weight < 0 or self.semantic_weight < 0:
            raise ValueError("Hybrid retrieval weights must be non-negative.")

        self.top_k = settings.retrieval_top_k if top_k is None else int(top_k)
        self.candidate_k = settings.retrieval_candidate_k if candidate_k is None else int(candidate_k)

    def retrieve(
        self,
        db: Session,
        query: str,
        document_id: int | None = None,
        top_k: int | None = None,
        auto_detect_document: bool = True,
    ) -> list[HybridRetrievalResult]:
        """Run keyword and semantic search, map chunks to sections, deduplicate, and rank."""
        cleaned_query = " ".join(query.split()).strip()
        resolved_top_k = self.top_k if top_k is None else int(top_k)
        if not cleaned_query or resolved_top_k <= 0:
            return []

        effective_doc_ids: list[int] | None = None
        if document_id is not None:
            effective_doc_ids = [document_id]
        elif auto_detect_document:
            matched_docs, missing_labels = self.section_service.match_documents_from_query(db, cleaned_query)
            if missing_labels:
                return []
            if matched_docs:
                effective_doc_ids = [doc.id for doc in matched_docs]

        fetch_k = max(self.candidate_k, resolved_top_k * 3)
        if effective_doc_ids and len(effective_doc_ids) > 1:
            per_doc_limit = max(fetch_k // len(effective_doc_ids), resolved_top_k, 5)
            keyword_hits = []
            semantic_hits = []
            for did in effective_doc_ids:
                keyword_hits.extend(
                    self.keyword_service.search(
                        db=db,
                        query=cleaned_query,
                        document_id=did,
                        limit=per_doc_limit,
                    )
                )
                try:
                    semantic_hits.extend(
                        self.semantic_service.search(
                            query=cleaned_query,
                            document_id=did,
                            limit=per_doc_limit,
                        )
                    )
                except Exception:
                    pass
        else:
            single_doc_id = effective_doc_ids[0] if effective_doc_ids else None
            keyword_hits = self.keyword_service.search(
                db=db,
                query=cleaned_query,
                document_id=single_doc_id,
                limit=fetch_k,
            )
            try:
                semantic_hits = self.semantic_service.search(
                    query=cleaned_query,
                    document_id=single_doc_id,
                    limit=fetch_k,
                )
            except Exception:
                semantic_hits = []

        if not keyword_hits and not semantic_hits:
            return []

        kw_by_section: dict[int, KeywordSearchResult] = {}
        for kw_hit in keyword_hits:
            prev = kw_by_section.get(kw_hit.section_id)
            if prev is None or kw_hit.score > prev.score:
                kw_by_section[kw_hit.section_id] = kw_hit

        sem_by_section: dict[int, SemanticSearchResult] = {}
        for sem_hit in semantic_hits:
            prev = sem_by_section.get(sem_hit.section_id)
            if prev is None or sem_hit.score > prev.score:
                sem_by_section[sem_hit.section_id] = sem_hit

        candidate_ids = sorted(set(kw_by_section.keys()) | set(sem_by_section.keys()))
        if not candidate_ids:
            return []

        stmt = (
            select(Section)
            .options(joinedload(Section.document), joinedload(Section.chunks))
            .where(Section.id.in_(candidate_ids))
        )
        if effective_doc_ids:
            stmt = stmt.where(Section.document_id.in_(effective_doc_ids))

        sections_by_id = {sec.id: sec for sec in db.scalars(stmt).unique().all()}
        if not sections_by_id:
            return []

        results: list[HybridRetrievalResult] = []
        for sec_id, section in sections_by_id.items():
            doc = section.document
            kw_hit = kw_by_section.get(sec_id)
            sem_hit = sem_by_section.get(sec_id)

            keyword_score = float(kw_hit.score) if kw_hit is not None else 0.0
            semantic_score = max(0.0, float(sem_hit.score)) if sem_hit is not None else 0.0
            hybrid_score = (self.keyword_weight * keyword_score) + (self.semantic_weight * semantic_score)

            if sem_hit is not None:
                best_chunk = sem_hit.chunk_content
                best_chunk_id: int | None = sem_hit.chunk_id
            else:
                best_chunk, best_chunk_id = self._select_best_chunk_for_keyword_hit(section, cleaned_query)

            results.append(
                HybridRetrievalResult(
                    document_id=doc.id,
                    document_title=doc.title,
                    document_type=doc.document_type,
                    section_id=section.id,
                    section_number=section.section_number,
                    heading=section.heading,
                    full_text=section.full_text,
                    best_chunk=best_chunk,
                    best_chunk_id=best_chunk_id,
                    keyword_score=keyword_score,
                    semantic_score=semantic_score,
                    hybrid_score=hybrid_score,
                    page_number=section.page_number,
                    source_location=section.source_location,
                    version=doc.version,
                    publication_date=doc.publication_date,
                    authority=doc.authority,
                )
            )

        results.sort(
            key=lambda item: (
                -item.hybrid_score,
                -item.semantic_score,
                -item.keyword_score,
                item.document_id,
                item.section_id,
            )
        )
        return results[:resolved_top_k]

    @staticmethod
    def _select_best_chunk_for_keyword_hit(section: Section, query: str) -> tuple[str, int | None]:
        """Choose the most relevant chunk for a keyword-only section hit."""
        if not section.chunks:
            return section.full_text, None

        tokens = {tok for tok in re.findall(r"[a-z0-9]+", query.lower()) if len(tok) >= 2}
        best_chunk = section.chunks[0]
        best_overlap = -1
        for chunk in section.chunks:
            lower = chunk.content.lower()
            overlap = sum(1 for tok in tokens if tok in lower)
            if overlap > best_overlap:
                best_overlap = overlap
                best_chunk = chunk
        return best_chunk.content, best_chunk.id
