"""Section retrieval and corpus-only search services."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Document, Section
from app.services.keyword_search_service import KeywordSearchService


class SectionService:
    """Queries stored legal sections from SQLite without external fabrication."""

    def __init__(self, keyword_service: KeywordSearchService | None = None) -> None:
        self.keyword_service = keyword_service or KeywordSearchService()

    def get_section_by_id(self, db: Session, section_id: int) -> Section | None:
        """Fetch a section and its parent document by primary key."""
        stmt = select(Section).options(joinedload(Section.document)).where(Section.id == section_id)
        return db.scalar(stmt)

    def get_sections_for_document(self, db: Session, document_id: int) -> list[Section]:
        """Return all sections belonging to a document in insertion order."""
        stmt = (
            select(Section)
            .where(Section.document_id == document_id)
            .order_by(Section.id)
        )
        return list(db.scalars(stmt).all())

    def get_section_by_number(
        self,
        db: Session,
        document_id: int,
        section_number: str,
    ) -> Section | None:
        """Look up an exact section/rule number inside a specific document."""
        normalized = self.normalize_section_number(section_number)
        stmt = (
            select(Section)
            .options(joinedload(Section.document))
            .where(
                Section.document_id == document_id,
                Section.section_number.ilike(normalized),
            )
        )
        return db.scalar(stmt)

    def find_sections_by_number_across_corpus(
        self,
        db: Session,
        section_number: str,
    ) -> list[Section]:
        """Find all sections matching a given number across all imported documents."""
        normalized = self.normalize_section_number(section_number)
        stmt = (
            select(Section)
            .options(joinedload(Section.document))
            .where(Section.section_number.ilike(normalized))
            .order_by(Section.document_id, Section.id)
        )
        return list(db.scalars(stmt).all())

    def search_sections(
        self,
        db: Session,
        query: str,
        document_id: int | None = None,
        limit: int = 5,
    ) -> list[tuple[Section, float]]:
        """Rank stored sections using SQLite FTS5 BM25 full-text search."""
        hits = self.keyword_service.search(db=db, query=query, document_id=document_id, limit=limit)
        if not hits:
            return []

        section_ids = [hit.section_id for hit in hits]
        stmt = select(Section).options(joinedload(Section.document)).where(Section.id.in_(section_ids))
        by_id = {sec.id: sec for sec in db.scalars(stmt).all()}

        ranked: list[tuple[Section, float]] = []
        for hit in hits:
            sec = by_id.get(hit.section_id)
            if sec is not None:
                ranked.append((sec, hit.score))
        return ranked

    def match_document_from_query(self, db: Session, query: str) -> tuple[Document | None, str | None]:
        """Identify which imported document a user question targets, if specified.

        Returns (matched_document, requested_but_missing_doc_label).
        """
        q = query.lower()
        docs = list(db.scalars(select(Document).order_by(Document.id)).all())

        rules_2021_markers = ("intermediary guidelines", "digital media ethics", "it rules", "rules, 2021", "rules 2021")
        dpdp_rules_markers = ("dpdp rules", "data protection rules", "protection rules, 2025", "protection rules 2025")
        dpdp_act_markers = ("dpdp act", "dpdpa", "digital personal data protection act", "protection act, 2023", "protection act 2023")
        it_act_markers = ("information technology act", "it act", "act, 2000", "act 2000")

        target_predicate = None
        requested_label: str | None = None

        if any(m in q for m in rules_2021_markers):
            requested_label = "Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021"
            target_predicate = lambda d: d.document_type == "Rules" and "intermediary guidelines" in d.title.lower()
        elif any(m in q for m in dpdp_rules_markers):
            requested_label = "Digital Personal Data Protection Rules, 2025"
            target_predicate = lambda d: d.document_type == "Rules" and "protection rules" in d.title.lower()
        elif any(m in q for m in dpdp_act_markers):
            requested_label = "Digital Personal Data Protection Act, 2023"
            target_predicate = lambda d: d.document_type == "Act" and "protection act" in d.title.lower()
        elif any(m in q for m in it_act_markers):
            requested_label = "Information Technology Act, 2000"
            target_predicate = lambda d: d.document_type == "Act" and "information technology act" in d.title.lower()

        if target_predicate is None:
            return None, None

        for doc in docs:
            if target_predicate(doc):
                return doc, None
        return None, requested_label

    @staticmethod
    def normalize_section_number(raw: str) -> str:
        """Normalize references like 'Section 43', 's.43', or 'Rule 3A' to '43' or '3A'."""
        cleaned = re.sub(r"^(?:section|sec\.?|s\.?|rule|r\.?)\s*", "", raw.strip(), flags=re.IGNORECASE)
        return cleaned.rstrip(".").strip()
