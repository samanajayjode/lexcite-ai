"""Tests for SQLite FTS5 keyword retrieval and BM25 ranking."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Document, Section  # noqa: E402
from app.services.keyword_search_service import (  # noqa: E402
    KeywordSearchService,
    normalize_bm25_score,
)
from app.services.section_service import SectionService  # noqa: E402


def _make_seeded_factory(tmp_path: Path, populate: bool = True) -> sessionmaker:
    db_path = tmp_path / "test_fts5.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    if populate:
        with get_session(factory) as db:
            it_act = Document(
                title="Information Technology Act, 2000",
                document_type="Act",
                source_url="https://www.meity.gov.in/it-act",
                authority="MeitY",
                publication_date="2000-06-09",
                version="Act No. 21 of 2000",
                file_path="data/raw/it_act_2000.pdf",
                checksum="a" * 64,
                processing_status="completed",
            )
            dpdp_act = Document(
                title="Digital Personal Data Protection Act, 2023",
                document_type="Act",
                source_url="https://www.meity.gov.in/dpdp-act",
                authority="MeitY",
                publication_date="2023-08-11",
                version="Act No. 22 of 2023",
                file_path="data/raw/dpdp_act_2023.pdf",
                checksum="b" * 64,
                processing_status="completed",
            )
            db.add_all([it_act, dpdp_act])
            db.flush()

            db.add_all(
                [
                    Section(
                        document_id=it_act.id,
                        section_number="43",
                        heading="Penalty for damage to computer, computer system, etc",
                        full_text=(
                            "43. Penalty for damage to computer, computer system, etc.\n"
                            "If any person without permission of the owner introduces any computer virus "
                            "or damages data in a computer system, he shall be liable to pay damages by way "
                            "of compensation to the person so affected."
                        ),
                        page_number=15,
                        source_location="PDF pp. 15-16",
                    ),
                    Section(
                        document_id=it_act.id,
                        section_number="66",
                        heading="Hacking with computer system",
                        full_text=(
                            "66. Hacking with computer system.\n"
                            "Whoever with the intent to cause wrongful loss destroys or alters information "
                            "residing in a computer resource commits hacking."
                        ),
                        page_number=20,
                        source_location="PDF p. 20",
                    ),
                    Section(
                        document_id=dpdp_act.id,
                        section_number="6",
                        heading="Consent",
                        full_text=(
                            "6. (1) The consent given by the Data Principal shall be free, specific, "
                            "informed, unconditional and unambiguous with a clear affirmative action."
                        ),
                        page_number=5,
                        source_location="PDF pp. 5-6",
                    ),
                    Section(
                        document_id=dpdp_act.id,
                        section_number="8",
                        heading="General obligations of Data Fiduciary",
                        full_text=(
                            "8. (1) A Data Fiduciary shall protect personal data using reasonable security "
                            "safeguards to prevent personal data breach."
                        ),
                        page_number=7,
                        source_location="PDF pp. 7-8",
                    ),
                ]
            )
    return factory


def test_fts5_index_creation_and_rebuild_without_duplicates(tmp_path: Path) -> None:
    """Verify FTS5 table creation, rebuild idempotency, and zero duplicate rows."""
    factory = _make_seeded_factory(tmp_path, populate=True)
    service = KeywordSearchService()

    with get_session(factory) as db:
        count_1 = service.build_fts_index(db)
        count_2 = service.build_fts_index(db)
        assert count_1 == 4
        assert count_2 == 4

        fts_rows = db.execute(text("SELECT COUNT(*) FROM sections_fts")).scalar_one()
        assert fts_rows == 4

        service.sync_document(db, document_id=1)
        fts_rows_after_sync = db.execute(text("SELECT COUNT(*) FROM sections_fts")).scalar_one()
        assert fts_rows_after_sync == 4


def test_exact_section_number_and_keyword_matching(tmp_path: Path) -> None:
    """Verify exact section number search, keyword matching, and exact text preservation."""
    factory = _make_seeded_factory(tmp_path, populate=True)
    service = KeywordSearchService()

    with get_session(factory) as db:
        service.build_fts_index(db)

        sec_hits = service.search(db, "43")
        assert len(sec_hits) >= 1
        assert sec_hits[0].section_number == "43"
        assert sec_hits[0].document_title == "Information Technology Act, 2000"
        assert sec_hits[0].heading == "Penalty for damage to computer, computer system, etc"
        assert "he shall be liable to pay damages by way of compensation" in sec_hits[0].full_text

        stem_hits = service.search(db, "damaging computers viruses")
        assert len(stem_hits) >= 1
        assert stem_hits[0].section_number == "43"


def test_multiword_search_and_bm25_ranking_direction(tmp_path: Path) -> None:
    """Verify SQLite negative BM25 ranking prioritizes stronger multi-word matches."""
    factory = _make_seeded_factory(tmp_path, populate=True)
    service = KeywordSearchService()

    with get_session(factory) as db:
        service.build_fts_index(db)

        hits = service.search(db, "computer virus damage compensation")
        assert len(hits) >= 2
        assert hits[0].section_number == "43"
        # SQLite bm25() returns negative scores where lower (more negative) is better
        assert hits[0].raw_bm25 < hits[1].raw_bm25
        # Normalized score reverses direction so higher is better
        assert hits[0].score > hits[1].score
        assert 0.0 < hits[0].score < 1.0
        assert normalize_bm25_score(-10.0) > normalize_bm25_score(-2.0)
        # Decompressed normalization preserves strong separation among high-magnitude BM25 hits
        assert (normalize_bm25_score(-14.5) - normalize_bm25_score(-6.8)) > 0.10


def test_document_filtering(tmp_path: Path) -> None:
    """Verify document_id filter restricts results strictly to the target document."""
    factory = _make_seeded_factory(tmp_path, populate=True)
    service = KeywordSearchService()

    with get_session(factory) as db:
        service.build_fts_index(db)

        hits_dpdp = service.search(db, "computer data", document_id=2)
        assert len(hits_dpdp) >= 1
        assert all(hit.document_id == 2 for hit in hits_dpdp)
        assert all(hit.document_title == "Digital Personal Data Protection Act, 2023" for hit in hits_dpdp)


def test_empty_invalid_and_injection_queries(tmp_path: Path) -> None:
    """Verify empty queries, special characters, FTS operators, and SQL injection attempts do not fail."""
    factory = _make_seeded_factory(tmp_path, populate=True)
    service = KeywordSearchService()

    with get_session(factory) as db:
        service.build_fts_index(db)

        assert service.search(db, "") == []
        assert service.search(db, "   ") == []
        assert service.search(db, "??? --- *** () :") == []

        tricky = service.search(db, 'consent AND OR NOT NEAR ("data:principal*) ^')
        assert len(tricky) >= 1
        assert tricky[0].section_number == "6"

        injection = service.search(db, "'; DROP TABLE sections; -- consent")
        assert len(injection) >= 1
        still_exists = db.execute(text("SELECT COUNT(*) FROM sections")).scalar_one()
        assert still_exists == 4


def test_empty_corpus_and_section_service_compatibility(tmp_path: Path) -> None:
    """Verify empty corpus returns [] and SectionService.search_sections delegates cleanly."""
    empty_factory = _make_seeded_factory(tmp_path, populate=False)
    keyword_svc = KeywordSearchService()
    with get_session(empty_factory) as db:
        assert keyword_svc.build_fts_index(db) == 0
        assert keyword_svc.search(db, "consent") == []

    seeded_factory = _make_seeded_factory(tmp_path / "seeded", populate=True)
    section_svc = SectionService()
    with get_session(seeded_factory) as db:
        ranked = section_svc.search_sections(db, "affirmative consent")
        assert len(ranked) >= 1
        sec, score = ranked[0]
        assert sec.section_number == "6"
        assert 0.0 < score < 1.0
