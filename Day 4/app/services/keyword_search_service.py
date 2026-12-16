"""SQLite FTS5 keyword retrieval service with BM25 ranking."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models import Document, Section


_QUERY_FILLER_WORDS = {
    "a", "about", "address", "addresses", "an", "and", "are", "as", "at", "be", "between", "by",
    "can", "checklist", "compare", "comparing", "comparison", "could", "cover", "covers", "covered", "deal", "dealing",
    "deals", "dealt", "define", "defined", "defines", "describe", "described",
    "describes", "did", "difference", "differences", "differ", "discuss", "discussed", "discusses",
    "distinction", "distinguish", "do", "does", "explain",
    "explains", "for", "from", "give", "govern", "governs", "governing", "had",
    "happen", "happened", "happens", "has", "have", "highlight", "highlights", "how",
    "if", "in", "into", "is", "it", "its", "may", "me", "mean", "meaning", "means",
    "mention", "mentions", "mentioned", "must", "my", "need", "needed", "needs",
    "now", "of", "on", "or", "our", "outline", "outlined", "outlines", "pertain",
    "pertaining", "please", "provide", "provides", "provided", "regarding", "relate",
    "relates", "relating", "require", "required", "requires", "s", "said", "say",
    "says", "should", "speak", "speaks", "specify", "specifies", "state", "stated",
    "states", "summarise", "summarises", "summarize", "summarizes", "tell", "that",
    "the", "their", "there", "these", "they", "this", "those", "to", "today", "under",
    "was", "way", "we", "were", "what", "when", "where", "which", "who", "why",
    "will", "with", "would", "you", "your",
}

_FTS_DDL = """
CREATE VIRTUAL TABLE IF NOT EXISTS sections_fts USING fts5(
    section_id UNINDEXED,
    document_id UNINDEXED,
    section_number,
    heading,
    full_text,
    tokenize='porter unicode61'
)
"""


@dataclass(frozen=True)
class KeywordSearchResult:
    """Single FTS5 keyword search hit preserving exact statutory metadata and scores."""

    section_id: int
    document_id: int
    document_title: str
    document_type: str
    section_number: str
    heading: str
    full_text: str
    page_number: int | None
    source_location: str
    raw_bm25: float
    score: float


def normalize_bm25_score(raw_bm25: float, scale: float = 4.0) -> float:
    """Convert SQLite FTS5 BM25 (negative, lower is better) to a monotonic [0, 1) score.

    SQLite's `bm25()` returns negative values where more negative values represent
    stronger matches (e.g. -14.5 is significantly stronger than -6.8). Using
    `magnitude / (scale + magnitude)` with `scale=4.0` preserves strict ordering
    in `[0.0, 1.0)` while avoiding over-compression across strong legal matches.
    """
    magnitude = max(0.0, -float(raw_bm25))
    if magnitude == 0.0:
        return 0.0
    return magnitude / (scale + magnitude)


def build_safe_fts_query(raw_query: str) -> str:
    """Convert arbitrary user text into a safe, injection-proof FTS5 MATCH expression."""
    tokens = re.findall(r"[A-Za-z0-9]+", raw_query.lower())
    if not tokens:
        return ""

    content_tokens = [
        tok
        for tok in tokens
        if tok not in _QUERY_FILLER_WORDS and (len(tok) > 1 or tok.isdigit())
    ]
    chosen = content_tokens if content_tokens else tokens

    deduped: list[str] = []
    seen: set[str] = set()
    for tok in chosen:
        if tok not in seen:
            seen.add(tok)
            # Double-quoting prevents FTS5 operators (AND/OR/NOT/NEAR) from causing syntax errors
            deduped.append(f'"{tok}"')

    return " OR ".join(deduped)


class KeywordSearchService:
    """Full-text keyword retrieval backed by SQLite FTS5 and BM25 ranking."""

    def ensure_fts_table(self, db: Session) -> None:
        """Create the FTS5 virtual table if it does not yet exist."""
        db.execute(text(_FTS_DDL))

    def build_fts_index(self, db: Session) -> int:
        """Rebuild the entire sections_fts virtual table cleanly from stored sections."""
        self.ensure_fts_table(db)
        db.execute(text("DELETE FROM sections_fts"))
        db.execute(
            text(
                """
                INSERT INTO sections_fts (section_id, document_id, section_number, heading, full_text)
                SELECT id, document_id, section_number, heading, full_text
                FROM sections
                ORDER BY id
                """
            )
        )
        db.flush()
        count = db.execute(text("SELECT COUNT(*) FROM sections_fts")).scalar_one()
        return int(count)

    def sync_document(self, db: Session, document_id: int) -> int:
        """Synchronize FTS5 rows for a single document without duplicates."""
        self.ensure_fts_table(db)
        db.execute(
            text("DELETE FROM sections_fts WHERE CAST(document_id AS INTEGER) = :document_id"),
            {"document_id": document_id},
        )
        db.execute(
            text(
                """
                INSERT INTO sections_fts (section_id, document_id, section_number, heading, full_text)
                SELECT id, document_id, section_number, heading, full_text
                FROM sections
                WHERE document_id = :document_id
                ORDER BY id
                """
            ),
            {"document_id": document_id},
        )
        db.flush()
        count = db.execute(
            text("SELECT COUNT(*) FROM sections_fts WHERE CAST(document_id AS INTEGER) = :document_id"),
            {"document_id": document_id},
        ).scalar_one()
        return int(count)

    def _ensure_index_synced(self, db: Session) -> int:
        """Ensure sections_fts exists and stays aligned with the sections table."""
        total_sections = int(db.scalar(select(func.count(Section.id))) or 0)
        if total_sections == 0:
            return 0
        self.ensure_fts_table(db)
        fts_count = int(db.execute(text("SELECT COUNT(*) FROM sections_fts")).scalar_one())
        if fts_count != total_sections:
            return self.build_fts_index(db)
        return fts_count

    def search(
        self,
        db: Session,
        query: str,
        document_id: int | None = None,
        limit: int = 10,
    ) -> list[KeywordSearchResult]:
        """Run a parameterized SQLite FTS5 BM25 search over stored sections."""
        if limit <= 0:
            return []

        fts_query = build_safe_fts_query(query)
        if not fts_query:
            return []

        if self._ensure_index_synced(db) == 0:
            return []

        base_sql = """
            SELECT
                s.id AS section_id,
                s.document_id AS document_id,
                d.title AS document_title,
                d.document_type AS document_type,
                s.section_number AS section_number,
                s.heading AS heading,
                s.full_text AS full_text,
                s.page_number AS page_number,
                s.source_location AS source_location,
                bm25(sections_fts, 0.0, 0.0, 8.0, 5.0, 1.0) AS raw_bm25
            FROM sections_fts
            JOIN sections AS s ON s.id = CAST(sections_fts.section_id AS INTEGER)
            JOIN documents AS d ON d.id = s.document_id
            WHERE sections_fts MATCH :fts_query
        """
        params: dict[str, object] = {"fts_query": fts_query, "limit": limit}
        if document_id is not None:
            base_sql += " AND s.document_id = :document_id"
            params["document_id"] = document_id

        # SQLite FTS5 bm25() returns negative scores: lower (more negative) = better match
        base_sql += " ORDER BY raw_bm25 ASC, s.document_id ASC, s.id ASC LIMIT :limit"

        try:
            rows = db.execute(text(base_sql), params).mappings().all()
        except OperationalError:
            return []

        results: list[KeywordSearchResult] = []
        seen_section_ids: set[int] = set()
        for row in rows:
            sec_id = int(row["section_id"])
            if sec_id in seen_section_ids:
                continue
            seen_section_ids.add(sec_id)
            raw_bm25 = float(row["raw_bm25"])
            results.append(
                KeywordSearchResult(
                    section_id=sec_id,
                    document_id=int(row["document_id"]),
                    document_title=str(row["document_title"]),
                    document_type=str(row["document_type"]),
                    section_number=str(row["section_number"]),
                    heading=str(row["heading"]),
                    full_text=str(row["full_text"]),
                    page_number=row["page_number"],
                    source_location=str(row["source_location"]),
                    raw_bm25=raw_bm25,
                    score=normalize_bm25_score(raw_bm25),
                )
            )
        return results
