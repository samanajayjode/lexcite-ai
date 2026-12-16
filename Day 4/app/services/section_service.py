"""Section retrieval and corpus-only search services."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Document, Section
from app.services.keyword_search_service import KeywordSearchService


_NAMED_STATUTE_RE = re.compile(
    r"\b((?:[A-Z][A-Za-z0-9&()-]+\s+|(?:of|to|and|for|the|in|on)\s+){1,8}"
    r"(?:Act|Bill|Rules|Code|Regulations)(?:,\s*\d{4})?)\b"
)

_CORPUS_KNOWN_STATUTE_FRAGMENTS = (
    "information technology",
    "it act",
    "it rules",
    "intermediary guidelines",
    "digital media ethics",
    "personal data protection",
    "dpdp",
    "dpdpa",
    "jan vishwas",
    "code of ethics",
)

_GENERIC_STATUTE_PHRASES = {
    "indian act",
    "central act",
    "state act",
    "amending act",
    "parent act",
    "applicable law",
    "indian law",
    "other act",
    "prior act",
    "statutory rules",
}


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
        found = db.scalar(stmt)
        if found is None and normalized.lower() in {"the schedule", "schedule"}:
            alt = "Schedule" if normalized.lower() == "the schedule" else "The Schedule"
            found = db.scalar(
                select(Section)
                .options(joinedload(Section.document))
                .where(
                    Section.document_id == document_id,
                    Section.section_number.ilike(alt),
                )
            )
        return found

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

    def match_documents_from_query(self, db: Session, query: str) -> tuple[list[Document], list[str]]:
        """Identify all imported documents targeted by a query plus any explicitly named missing statutes.

        Supports multi-document queries (e.g., DPDP Act, 2023 + DPDP Rules, 2025; IT Act, 2000 + IT Rules, 2021)
        while preserving priority for specific Gazette amendment/order/corrigendum instruments and flagging
        unavailable named statutes such as 'Digital India Act, 2026'.
        """
        q = query.lower()
        docs = list(db.scalars(select(Document).order_by(Document.id)).all())

        # Detect any explicitly named capitalized legislation not belonging to the imported corpus.
        missing_labels: list[str] = []
        lead_strip_re = re.compile(
            r"^(?:Under|What|Does|Do|Did|Is|Are|In|Of|The|Across|Between|Compare|Explain|Describe|Summarize|Regarding|About|of|to|and|for|the|in|on)\s+",
            re.IGNORECASE,
        )
        for m in _NAMED_STATUTE_RE.finditer(query):
            phrase = m.group(1).strip()
            while True:
                trimmed = lead_strip_re.sub("", phrase).strip()
                if trimmed == phrase:
                    break
                phrase = trimmed
            p_low = phrase.lower()
            if (
                not phrase
                or len(phrase.split()) < 2
                or phrase.count("(") != phrase.count(")")
                or p_low in _GENERIC_STATUTE_PHRASES
            ):
                continue
            if any(frag in p_low for frag in _CORPUS_KNOWN_STATUTE_FRAGMENTS):
                continue
            if phrase not in missing_labels:
                missing_labels.append(phrase)

        matched_docs: list[Document] = []
        seen_doc_ids: set[int] = set()

        def _add_matching(label: str, predicate) -> None:
            for d in docs:
                if predicate(d):
                    if d.id not in seen_doc_ids:
                        matched_docs.append(d)
                        seen_doc_ids.add(d.id)
                    return
            if label not in missing_labels:
                missing_labels.append(label)

        # 1. Specific Gazette / amendment instruments
        has_specific_supplement = False
        if "s.o. 4745" in q or ("jan vishwas" in q and "commencement" in q):
            has_specific_supplement = True
            _add_matching(
                "Jan Vishwas Act, 2023 — IT Act Commencement Notification (S.O. 4745(E))",
                lambda d: "s.o. 4745" in d.title.lower(),
            )
        elif "jan vishwas" in q or "serial 32" in q:
            has_specific_supplement = True
            _add_matching(
                "Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32)",
                lambda d: d.document_type == "Amendment" and "jan vishwas" in d.title.lower(),
            )

        if "s.o. 4720" in q or ("first schedule" in q and "amendment" in q):
            has_specific_supplement = True
            _add_matching(
                "IT Act First Schedule Amendment Notification (S.O. 4720(E))",
                lambda d: "s.o. 4720" in d.title.lower(),
            )
        if "g.s.r. 148" in q or ("corrigendum" in q and "it rules" in q):
            has_specific_supplement = True
            _add_matching(
                "IT Rules Amendment 2026 Corrigendum (G.S.R. 148(E))",
                lambda d: "g.s.r. 148" in d.title.lower(),
            )
        if "g.s.r. 788" in q or ("commencement" in q and ("it act" in q or "information technology act" in q)):
            has_specific_supplement = True
            _add_matching(
                "IT Act, 2000 Commencement Notification (G.S.R. 788(E))",
                lambda d: "g.s.r. 788" in d.title.lower(),
            )
        if "g.s.r. 843" in q or ("commencement" in q and ("dpdp" in q or "data protection" in q)):
            has_specific_supplement = True
            _add_matching(
                "DPDP Act, 2023 Commencement Notification (G.S.R. 843(E))",
                lambda d: "g.s.r. 843" in d.title.lower(),
            )
        if "g.s.r. 892" in q or ("corrigendum" in q and ("dpdp" in q or "data protection" in q)):
            has_specific_supplement = True
            _add_matching(
                "DPDP Rules, 2025 Corrigendum (G.S.R. 892(E))",
                lambda d: "g.s.r. 892" in d.title.lower(),
            )
        if "s.o. 5458" in q or ("removal of difficulties" in q and ("order" in q or "2026" in q or "dpdp" in q or "data protection" in q)):
            has_specific_supplement = True
            _add_matching(
                "Digital Personal Data Protection (Removal of Difficulties) Order, 2026 (S.O. 5458(E))",
                lambda d: d.document_type == "Order" and "removal of difficulties" in d.title.lower(),
            )
        if "amendment act, 2008" in q or "amendment act 2008" in q or "act no. 10 of 2009" in q:
            has_specific_supplement = True
            _add_matching(
                "Information Technology (Amendment) Act, 2008 (Act No. 10 of 2009)",
                lambda d: d.document_type == "Amendment" and "2008" in d.title.lower(),
            )

        # 2. Primary statutory instruments checked independently to support multi-document queries
        if not has_specific_supplement:
            rules_2021_markers = ("intermediary guidelines", "digital media ethics", "it rules", "rules, 2021", "rules 2021")
            dpdp_rules_markers = ("dpdp rules", "data protection rules", "protection rules, 2025", "protection rules 2025")
            dpdp_act_markers = ("dpdp act", "dpdpa", "digital personal data protection act", "protection act, 2023", "protection act 2023")
            it_act_markers = ("information technology act", "act, 2000", "act 2000")

            if any(m in q for m in rules_2021_markers):
                _add_matching(
                    "Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
                    lambda d: d.document_type == "Rules" and "intermediary guidelines" in d.title.lower(),
                )
            if any(m in q for m in dpdp_rules_markers):
                _add_matching(
                    "Digital Personal Data Protection Rules, 2025",
                    lambda d: d.document_type == "Rules" and "protection rules" in d.title.lower(),
                )
            if any(m in q for m in dpdp_act_markers):
                _add_matching(
                    "Digital Personal Data Protection Act, 2023",
                    lambda d: d.document_type == "Act" and "protection act" in d.title.lower(),
                )
            if any(m in q for m in it_act_markers) or re.search(r"\bit\s+act\b", q):
                _add_matching(
                    "Information Technology Act, 2000",
                    lambda d: d.document_type == "Act" and "information technology act" in d.title.lower(),
                )

        return matched_docs, missing_labels

    def match_document_from_query(self, db: Session, query: str) -> tuple[Document | None, str | None]:
        """Return the primary matched document (or first missing named document) for single-doc callers."""
        matched_docs, missing_labels = self.match_documents_from_query(db, query)
        if missing_labels:
            return None, missing_labels[0]
        if matched_docs:
            return matched_docs[0], None
        return None, None

    @staticmethod
    def normalize_section_number(raw: str) -> str:
        """Normalize references like 'Section 43', 's.43', or 'Rule 3A' while preserving 'Serial 32' / 'S.O.'."""
        cleaned = re.sub(
            r"^(?:(?:section|sec\.?|rule)\s+|(?:section|sec\.?|rule|s\.?|r\.?)\s*(?=\d))",
            "",
            raw.strip(),
            flags=re.IGNORECASE,
        )
        return cleaned.rstrip(".").strip()
