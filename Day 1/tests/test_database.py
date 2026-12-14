"""Tests for SQLAlchemy models, database initialization, constraints, and ingestion."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.document_service import DocumentService  # noqa: E402


def _make_session_factory(tmp_path: Path) -> sessionmaker:
    db_path = tmp_path / "test_lexcite.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def test_document_ingestion_and_idempotent_duplicate_handling(tmp_path: Path) -> None:
    """Verify ingesting the same file twice does not duplicate Document or Section rows."""
    factory = _make_session_factory(tmp_path)
    html_file = tmp_path / "it_act_sample.html"
    html_file.write_text(
        """
        <section id="sec-1" data-section="1">
          <h2>Short title</h2>
          <p>(1) This Act may be called the Information Technology Act, 2000.</p>
        </section>
        <section id="sec-43" data-section="43">
          <h2>Penalty for damage to computer, computer system, etc.</h2>
          <p>If any person without permission accesses a computer system, he shall be liable to pay damages.</p>
        </section>
        """,
        encoding="utf-8",
    )

    service = DocumentService()
    with get_session(factory) as db:
        doc1, res1, created1 = service.ingest_file(
            db=db,
            file_path=html_file,
            title="Information Technology Act, 2000",
            document_type="Act",
            source_url="https://www.meity.gov.in/example",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Sample",
        )
        assert created1 is True
        assert doc1.processing_status == "completed"
        assert res1.summary.successfully_parsed_sections == 2

    with get_session(factory) as db:
        doc2, _res2, created2 = service.ingest_file(
            db=db,
            file_path=html_file,
            title="Information Technology Act, 2000",
            document_type="Act",
            source_url="https://www.meity.gov.in/example",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Sample",
        )
        assert created2 is False
        assert doc2.id == 1
        assert db.scalar(select(func.count(Document.id))) == 1
        assert db.scalar(select(func.count(Section.id))) == 2
        assert db.scalar(select(func.count(Chunk.id))) >= 2


def test_duplicate_section_constraint_enforced(tmp_path: Path) -> None:
    """Verify SQLite uniqueness constraint rejects duplicate section_number per document."""
    factory = _make_session_factory(tmp_path)

    with get_session(factory) as db:
        doc = Document(
            title="DPDP Act, 2023",
            document_type="Act",
            source_url="https://www.meity.gov.in/dpdp",
            authority="MeitY",
            file_path="data/raw/dpdp.pdf",
            checksum="a" * 64,
            processing_status="completed",
        )
        db.add(doc)
        db.flush()

        db.add(
            Section(
                document_id=doc.id,
                section_number="6",
                heading="Consent",
                full_text="6. Consent shall be free, specific, informed.",
                page_number=5,
                source_location="PDF p. 5",
            )
        )
        db.flush()

        db.add(
            Section(
                document_id=doc.id,
                section_number="6",
                heading="Duplicate Consent",
                full_text="Duplicate text",
                page_number=5,
                source_location="PDF p. 5",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
