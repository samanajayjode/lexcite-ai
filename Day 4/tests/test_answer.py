"""Tests for end-to-end question answering, refusal handling, and FastAPI routes."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_db, get_session, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Document, Section  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from tests.auth_test_helper import authenticate_test_client  # noqa: E402


def _make_test_factory(tmp_path: Path, populate: bool = True) -> sessionmaker:
    db_path = tmp_path / "test_qa.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    if populate:
        with get_session(factory) as db:
            doc = Document(
                title="Information Technology Act, 2000",
                document_type="Act",
                source_url="https://www.meity.gov.in/static/uploads/2024/02/itbill2000.pdf",
                authority="MeitY",
                publication_date="2000-06-09",
                version="Act No. 21 of 2000",
                file_path="data/raw/it_act_2000.pdf",
                checksum="c" * 64,
                processing_status="completed",
            )
            db.add(doc)
            db.flush()
            db.add(
                Section(
                    document_id=doc.id,
                    section_number="43",
                    heading="Penalty for damage to computer, computer system, etc",
                    full_text=(
                        "43. Penalty for damage to computer, computer system, etc.\n"
                        "If any person without permission of the owner or any other person who is incharge of a "
                        "computer, computer system or computer network,—\n"
                        "(a) accesses or secures access to such computer, computer system or computer network;\n"
                        "(b) downloads, copies or extracts any data, computer data base or information;\n"
                        "he shall be liable to pay damages by way of compensation not exceeding one crore rupees "
                        "to the person so affected."
                    ),
                    page_number=15,
                    source_location="PDF pp. 15-16",
                )
            )
    return factory


def test_answer_section_43_uses_retrieved_text_and_validates_citation(tmp_path: Path) -> None:
    """Verify QA retrieves Section 43 from DB, builds extractive answer, and validates citation."""
    factory = _make_test_factory(tmp_path, populate=True)
    service = AnswerService()

    with get_session(factory) as db:
        res = service.answer_question(
            db,
            "What does Section 43 of the Information Technology Act, 2000 address?",
        )
        assert res.answered is True
        assert res.status == "answered"
        assert len(res.citations) == 1
        assert res.citations[0].section_number == "43"
        assert res.citations[0].heading == "Penalty for damage to computer, computer system, etc"
        assert "without permission of the owner" in res.summary_text
        assert "one crore rupees" in res.summary_text
        assert len(res.key_points) == 2


def test_missing_document_and_missing_section_refusal(tmp_path: Path) -> None:
    """Verify clear refusal when requested document or section is absent from corpus."""
    factory = _make_test_factory(tmp_path, populate=True)
    service = AnswerService()

    with get_session(factory) as db:
        missing_doc = service.answer_question(
            db,
            "What does Section 6 of the Digital Personal Data Protection Act, 2023 say?",
        )
        assert missing_doc.answered is False
        assert missing_doc.status == "not_found"
        assert "Source document unavailable" in missing_doc.summary_text
        assert missing_doc.citations == []

        missing_sec = service.answer_question(
            db,
            "What does Section 999 of the Information Technology Act, 2000 address?",
        )
        assert missing_sec.answered is False
        assert missing_sec.status == "not_found"
        assert "could not be located" in missing_sec.summary_text
        assert missing_sec.citations == []


def test_out_of_scope_and_empty_corpus_refusal(tmp_path: Path) -> None:
    """Verify case-law queries and empty-corpus queries are refused cleanly."""
    empty_factory = _make_test_factory(tmp_path, populate=False)
    service = AnswerService()

    with get_session(empty_factory) as db:
        out_of_scope = service.answer_question(db, "What did the Supreme Court rule on Section 66A?")
        assert out_of_scope.answered is False
        assert out_of_scope.status == "out_of_scope"

        empty_res = service.answer_question(db, "What does Section 43 of the IT Act, 2000 address?")
        assert empty_res.answered is False
        assert empty_res.status == "empty_corpus"


def test_fastapi_web_and_api_end_to_end(tmp_path: Path) -> None:
    """Verify UI HTML endpoints and JSON API endpoints work end to end."""
    factory = _make_test_factory(tmp_path, populate=True)

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        csrf = authenticate_test_client(client, factory)

        home = client.get("/")
        assert home.status_code == 200
        assert "LexCite AI" in home.text
        assert "Ready for Cited Statutory Research" in home.text

        ask_html = client.post(
            "/ask",
            data={"question": "What does Section 43 of the Information Technology Act, 2000 address?", "csrf_token": csrf},
        )
        assert ask_html.status_code == 200
        assert "Penalty for damage to computer, computer system, etc" in ask_html.text
        assert "/documents/1#section-1" in ask_html.text
        assert "Commencement &amp; Version Notice" in ask_html.text

        doc_view = client.get("/documents/1?section=43")
        assert doc_view.status_code == 200
        assert "Section 43" in doc_view.text
        assert "lex-section-highlight" in doc_view.text

        ask_json = client.post(
            "/api/ask",
            json={"question": "What does Section 43 of the Information Technology Act, 2000 address?"},
        )
        assert ask_json.status_code == 200
        payload = ask_json.json()
        assert payload["answered"] is True
        assert payload["citations"][0]["section_number"] == "43"
        assert len(payload["warnings"]) >= 1

        bad_json = client.post("/api/ask", json={"question": "   "})
        assert bad_json.status_code == 400
        assert bad_json.json()["status"] == "invalid_input"
    finally:
        app.dependency_overrides.clear()


def test_section_43a_absent_in_2000_text_not_confused_with_section_43(tmp_path: Path) -> None:
    """Verify querying absent Section 43A refuses cleanly rather than falling back to Section 43."""
    factory = _make_test_factory(tmp_path, populate=True)
    service = AnswerService()

    with get_session(factory) as db:
        res = service.answer_question(
            db,
            "What does Section 43A of the Information Technology Act, 2000 address?",
        )
        assert res.answered is False
        assert res.status == "not_found"
        assert "43A" in res.summary_text
        assert res.citations == []


def test_subsection_query_matches_parent_rule(tmp_path: Path) -> None:
    """Verify queries referencing subsection/clause notation like Rule 3(1)(b) resolve Rule 3."""
    factory = _make_test_factory(tmp_path, populate=True)
    with get_session(factory) as db:
        rules_doc = Document(
            title="Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
            document_type="Rules",
            source_url="https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf",
            authority="MeitY",
            publication_date="2021-02-25",
            version="Updated as on 10.02.2026",
            file_path="data/raw/it_rules_2021_consolidated.pdf",
            checksum="d" * 64,
            processing_status="completed",
        )
        db.add(rules_doc)
        db.flush()
        db.add(
            Section(
                document_id=rules_doc.id,
                section_number="3",
                heading="Due diligence by an intermediary",
                full_text="3. (1) Due diligence by an intermediary: (b) the intermediary shall inform users...",
                page_number=5,
                source_location="PDF pp. 5-12",
            )
        )

    service = AnswerService()
    with get_session(factory) as db:
        res = service.answer_question(db, "What does Rule 3(1)(b) of the IT Rules, 2021 require?")
        assert res.answered is True
        assert res.citations[0].section_number == "3"
        assert res.citations[0].heading == "Due diligence by an intermediary"
