"""Tests for citation existence and metadata validation."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Document, Section  # noqa: E402
from app.services.citation_service import CitationService  # noqa: E402


def _seed_db(tmp_path: Path) -> sessionmaker:
    db_path = tmp_path / "test_citations.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with get_session(factory) as db:
        doc1 = Document(
            title="Information Technology Act, 2000",
            document_type="Act",
            source_url="https://www.meity.gov.in/static/uploads/2024/02/itbill2000.pdf",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Act No. 21 of 2000",
            file_path="data/raw/it_act_2000.pdf",
            checksum="1" * 64,
            processing_status="completed",
        )
        doc2 = Document(
            title="Digital Personal Data Protection Act, 2023",
            document_type="Act",
            source_url="https://www.meity.gov.in/dpdp",
            authority="MeitY",
            publication_date="2023-08-11",
            version="Act No. 22 of 2023",
            file_path="data/raw/dpdp_act_2023.pdf",
            checksum="2" * 64,
            processing_status="completed",
        )
        db.add_all([doc1, doc2])
        db.flush()

        db.add(
            Section(
                document_id=doc1.id,
                section_number="43",
                heading="Penalty for damage to computer, computer system, etc",
                full_text="43. Penalty for damage to computer, computer system, etc. If any person without permission...",
                page_number=15,
                source_location="PDF pp. 15-16",
            )
        )
        db.add(
            Section(
                document_id=doc2.id,
                section_number="6",
                heading="Consent",
                full_text="6. (1) The consent given by the Data Principal shall be free, specific, informed.",
                page_number=5,
                source_location="PDF p. 5",
            )
        )
    return factory


def test_citation_validation_succeeds_for_existing_section(tmp_path: Path) -> None:
    """Verify valid section citation resolves exact document, heading, and viewer URL."""
    factory = _seed_db(tmp_path)
    service = CitationService()

    with get_session(factory) as db:
        result = service.validate_section(db, document_id=1, section_number="43")
        assert result.valid is True
        assert result.citation is not None
        assert result.citation.document_title == "Information Technology Act, 2000"
        assert result.citation.section_number == "43"
        assert result.citation.heading == "Penalty for damage to computer, computer system, etc"
        assert result.citation.source_location == "PDF pp. 15-16"
        assert result.citation.viewer_url == f"/documents/1#section-{result.citation.section_id}"


def test_citation_validation_rejects_missing_and_mismatched_sections(tmp_path: Path) -> None:
    """Verify nonexistent sections or cross-document mismatches are rejected."""
    factory = _seed_db(tmp_path)
    service = CitationService()

    with get_session(factory) as db:
        missing = service.validate_section(db, document_id=1, section_number="999")
        assert missing.valid is False
        assert missing.citation is None
        assert "does not exist" in (missing.error or "")

        mismatch = service.validate_section(db, section_id=1, document_id=2, section_number="43")
        assert mismatch.valid is False
        assert "does not match" in (mismatch.error or "") or "belongs to document_id=1" in (mismatch.error or "")

        num_mismatch = service.validate_section(db, section_id=1, section_number="66")
        assert num_mismatch.valid is False
        assert "does not match" in (num_mismatch.error or "")


def test_citation_validation_normalizes_section_prefixes(tmp_path: Path) -> None:
    """Verify 'Section 43' or '43.' inputs normalize cleanly during citation validation."""
    factory = _seed_db(tmp_path)
    service = CitationService()

    with get_session(factory) as db:
        res_prefix = service.validate_section(db, document_id=1, section_number="Section 43.")
        assert res_prefix.valid is True
        assert res_prefix.citation is not None
        assert res_prefix.citation.section_number == "43"


def test_citation_id_distinct_from_section_number(tmp_path: Path) -> None:
    """Verify viewer_url uses database section_id while citation displays statutory section_number."""
    factory = _seed_db(tmp_path)
    service = CitationService()

    with get_session(factory) as db:
        # In _seed_db, Section 6 of DPDP Act (doc_id=2) has DB id=2 while section_number='6'
        res = service.validate_section(db, document_id=2, section_number="6")
        assert res.valid is True
        assert res.citation is not None
        assert res.citation.section_id == 2
        assert res.citation.section_number == "6"
        assert res.citation.viewer_url == "/documents/2#section-2"
