"""Day 3 tests for Legal Library Browser, Research Matters, Section Pinning, Notes, and Restart Persistence."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_db, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, PinnedSection, Section, Thread  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService  # noqa: E402
import app.main as main_module  # noqa: E402
from tests.auth_test_helper import authenticate_test_client  # noqa: E402


def _seed_corpus(factory: sessionmaker) -> dict[str, int]:
    """Populate a realistic multi-document statutory corpus and FTS5 index."""
    kw_service = KeywordSearchService()
    with get_session(factory) as db:
        it_act = Document(
            title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
            document_type="Act",
            source_url="https://www.meity.gov.in/static/uploads/2024/02/itbill2000.pdf",
            authority="Ministry of Electronics and Information Technology (MeitY)",
            publication_date="2000-06-09",
            version="Original Enactment (Act No. 21 of 2000)",
            file_path="data/raw/it_act_2000.pdf",
            checksum="1" * 64,
            processing_status="completed",
        )
        dpdp_rules = Document(
            title="Digital Personal Data Protection Rules, 2025",
            document_type="Rules",
            source_url="https://www.meity.gov.in/dpdp-rules-2025.pdf",
            authority="Ministry of Electronics and Information Technology (MeitY)",
            publication_date="2025-11-13",
            version="G.S.R. 846(E)",
            file_path="data/raw/dpdp_rules_2025.pdf",
            checksum="2" * 64,
            processing_status="completed",
        )
        db.add_all([it_act, dpdp_rules])
        db.flush()

        sec43_text = (
            "43. Penalty for damage to computer, computer system, etc.—\n"
            "If any person without permission of the owner or any other person who is incharge of a "
            "computer, computer system or computer network,—\n"
            "(a) accesses or secures access to such computer, computer system or computer network;\n"
            "(b) downloads, copies or extracts any data, computer data base or information;\n"
            "he shall be liable to pay damages by way of compensation not exceeding one crore rupees "
            "to the person so affected."
        )
        sec72_text = (
            "72. Penalty for breach of confidentiality and privacy.—\n"
            "Save as otherwise provided in this Act or any other law for the time being in force, if any "
            "person who, in pursuance of any of the powers conferred under this Act has secured access to any "
            "electronic record or information discloses such record without consent of the person concerned, "
            "he shall be punished with imprisonment for a term which may extend to two years, or with fine."
        )
        rule6_text = (
            "6. Reasonable security safeguards.—\n"
            "(1) A Data Fiduciary shall protect personal data in its possession or under its control "
            "by taking reasonable security safeguards to prevent personal data breach, including encryption, "
            "obfuscation, masking, access control, and retention of logs for one year."
        )

        sec43 = Section(
            document_id=it_act.id,
            section_number="43",
            heading="Penalty for damage to computer, computer system, etc",
            full_text=sec43_text,
            page_number=15,
            source_location="PDF pp. 15-16",
        )
        sec72 = Section(
            document_id=it_act.id,
            section_number="72",
            heading="Penalty for breach of confidentiality and privacy",
            full_text=sec72_text,
            page_number=24,
            source_location="PDF p. 24",
        )
        rule6 = Section(
            document_id=dpdp_rules.id,
            section_number="6",
            heading="Reasonable security safeguards",
            full_text=rule6_text,
            page_number=28,
            source_location="PDF p. 28",
        )
        db.add_all([sec43, sec72, rule6])
        db.flush()

        for sec in (sec43, sec72, rule6):
            db.add(
                Chunk(
                    section_id=sec.id,
                    chunk_index=0,
                    content=sec.full_text,
                    token_count=len(sec.full_text.split()),
                )
            )
        db.flush()
        kw_service.build_fts_index(db)

        return {
            "it_act_id": it_act.id,
            "dpdp_rules_id": dpdp_rules.id,
            "sec43_id": sec43.id,
            "sec72_id": sec72.id,
            "rule6_id": rule6.id,
        }


def _configure_isolated_app(tmp_path: Path, db_path: Path, monkeypatch) -> tuple[object, sessionmaker]:
    """Bind FastAPI `get_db` and semantic service paths to an isolated SQLite test database."""
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    # Isolate semantic search so unit tests do not read the live Day 3 chunks.faiss vectors on disk.
    isolated_sem = SemanticSearchService(
        index_path=tmp_path / "missing.faiss",
        meta_path=tmp_path / "missing_meta.json",
    )
    monkeypatch.setattr(main_module._answer_service.retrieval_service, "semantic_service", isolated_sem)

    def _override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    main_module.app.dependency_overrides[get_db] = _override_get_db
    return engine, factory


def test_legal_library_listing_tree_search_and_original_text(tmp_path: Path, monkeypatch) -> None:
    """Verify Legal Library lists corpus documents, builds expandable trees, filters cleanly, and returns verbatim text."""
    db_path = tmp_path / "library_test.db"
    engine, factory = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    ids = _seed_corpus(factory)

    try:
        client = TestClient(main_module.app)
        authenticate_test_client(client, factory)

        # Document listing and nested tree
        resp = client.get("/api/library")
        assert resp.status_code == 200
        tree = resp.json()
        assert tree["total_documents"] == 2
        assert tree["total_sections"] == 3
        assert len(tree["documents"][0]["sections"]) == 2
        assert len(tree["documents"][1]["sections"]) == 1

        # Search by section number
        num_resp = client.get("/api/library", params={"q": "43"})
        assert num_resp.status_code == 200
        num_data = num_resp.json()
        assert num_data["total_sections"] == 1
        assert num_data["documents"][0]["sections"][0]["section_number"] == "43"

        # Search by heading / keyword
        kw_resp = client.get("/api/library", params={"q": "safeguards"})
        assert kw_resp.status_code == 200
        kw_data = kw_resp.json()
        assert kw_data["total_documents"] == 1
        assert kw_data["documents"][0]["id"] == ids["dpdp_rules_id"]
        assert kw_data["documents"][0]["sections"][0]["id"] == ids["rule6_id"]

        # Original stored text retrieval
        sec_resp = client.get(f"/api/sections/{ids['sec43_id']}")
        assert sec_resp.status_code == 200
        sec_payload = sec_resp.json()
        assert "not exceeding one crore rupees" in sec_payload["full_text"]
        assert sec_payload["document_title"].startswith("Information Technology Act, 2000")
        assert sec_payload["viewer_url"] == f"/documents/{ids['it_act_id']}#section-{ids['sec43_id']}"

        # Library HTML page loads with empty/valid state and error state on missing section
        html_resp = client.get("/library")
        assert html_resp.status_code == 200
        assert "Official Legal Library Browser" in html_resp.text
        assert "Reasonable security safeguards" in html_resp.text
        assert client.get("/api/sections/999999").status_code == 404
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_research_matters_qa_citations_pinning_and_note_workflow(tmp_path: Path, monkeypatch) -> None:
    """Verify creating matters, saving grounded Q&A with citations, duplicate-safe pinning, unpinning, note, and deletion."""
    db_path = tmp_path / "matters_test.db"
    engine, factory = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    ids = _seed_corpus(factory)

    try:
        client = TestClient(main_module.app)
        authenticate_test_client(client, factory)

        # Reject empty matter name
        bad_create = client.post("/api/threads", json={"name": "   "})
        assert bad_create.status_code == 400

        # Create matter
        create_resp = client.post(
            "/api/threads",
            json={
                "name": "Client Breach & Safeguards Review",
                "description": "Assess statutory liability under IT Act Sec 43 and DPDP Rule 6.",
            },
        )
        assert create_resp.status_code == 201
        matter = create_resp.json()
        thread_id = matter["id"]
        assert matter["name"] == "Client Breach & Safeguards Review"

        # List matters
        list_resp = client.get("/api/threads")
        assert list_resp.status_code == 200
        assert len(list_resp.json()["matters"]) == 1

        # Ask two questions inside matter (supported + chronological order)
        ask1 = client.post(
            f"/api/threads/{thread_id}/ask",
            json={"question": "What does Section 43 of the Information Technology Act, 2000 address?"},
        )
        assert ask1.status_code == 200
        q1_data = ask1.json()
        assert q1_data["answered"] is True
        assert q1_data["thread_id"] == thread_id
        assert len(q1_data["citations"]) == 1
        assert q1_data["citations"][0]["section_id"] == ids["sec43_id"]

        ask2 = client.post(
            f"/api/threads/{thread_id}/ask",
            json={"question": "What does Rule 6 of the DPDP Rules, 2025 require?"},
        )
        assert ask2.status_code == 200
        assert ask2.json()["citations"][0]["section_id"] == ids["rule6_id"]

        # Pin a section and enforce duplicate pin prevention
        pin1 = client.post(f"/api/threads/{thread_id}/pins", json={"section_id": ids["sec43_id"]})
        assert pin1.status_code == 201
        assert pin1.json()["section_number"] == "43"

        dup_pin = client.post(f"/api/threads/{thread_id}/pins", json={"section_id": ids["sec43_id"]})
        assert dup_pin.status_code == 409

        pin2 = client.post(f"/api/threads/{thread_id}/pins", json={"section_id": ids["sec72_id"]})
        assert pin2.status_code == 201

        # Verify database-level UniqueConstraint on PinnedSection too
        with get_session(factory) as db:
            db.add(PinnedSection(thread_id=thread_id, section_id=ids["sec43_id"]))
            try:
                db.flush()
                assert False, "Expected IntegrityError on duplicate PinnedSection row"
            except IntegrityError:
                db.rollback()

        # Reopen matter and check chronological Q&A history + preserved citations + pins
        reopen = client.get(f"/api/threads/{thread_id}")
        assert reopen.status_code == 200
        reopened_data = reopen.json()
        assert reopened_data["answer_count"] == 2
        assert reopened_data["pinned_count"] == 2
        assert reopened_data["answers"][0]["question"].startswith("What does Section 43")
        assert reopened_data["answers"][1]["question"].startswith("What does Rule 6")
        assert reopened_data["answers"][0]["citations"][0]["section_number"] == "43"
        assert reopened_data["answers"][0]["warnings"]  # Historical version warning preserved

        # Printable research note (JSON + HTML)
        note_json = client.get(f"/api/threads/{thread_id}/note")
        assert note_json.status_code == 200
        note_payload = note_json.json()
        assert note_payload["app_name"] == "LexCite AI"
        assert note_payload["matter"]["name"] == "Client Breach & Safeguards Review"
        assert len(note_payload["questions_and_answers"]) == 2
        assert len(note_payload["pinned_sections"]) == 2
        assert len(note_payload["source_documents"]) == 2

        note_html = client.get(f"/matters/{thread_id}/note")
        assert note_html.status_code == 200
        assert "Print / Save as PDF" in note_html.text
        assert "Client Breach &amp; Safeguards Review" in note_html.text
        assert "not exceeding one crore rupees" in note_html.text

        # Unpin one section
        unpin_resp = client.delete(f"/api/threads/{thread_id}/pins/{ids['sec72_id']}")
        assert unpin_resp.status_code == 200
        assert client.get(f"/api/threads/{thread_id}").json()["pinned_count"] == 1

        # Delete matter and verify removal
        del_resp = client.delete(f"/api/threads/{thread_id}")
        assert del_resp.status_code == 200
        assert client.get(f"/api/threads/{thread_id}").status_code == 404
        assert client.get("/api/threads").json()["matters"] == []
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_matter_answers_and_pins_persist_across_database_restart(tmp_path: Path, monkeypatch) -> None:
    """Dispose the SQLite engine completely and reopen a fresh session/client to confirm persistence."""
    db_path = tmp_path / "restart_persist.db"
    engine1, factory1 = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    ids = _seed_corpus(factory1)

    thread_id: int
    try:
        client1 = TestClient(main_module.app)
        authenticate_test_client(client1, factory1)
        matter = client1.post(
            "/api/threads",
            json={"name": "Restart Persistence Audit", "description": "Verify restart durability."},
        ).json()
        thread_id = matter["id"]

        ask_res = client1.post(
            f"/api/threads/{thread_id}/ask",
            json={"question": "What does Section 43 of the Information Technology Act, 2000 address?"},
        )
        assert ask_res.status_code == 200
        pin_res = client1.post(f"/api/threads/{thread_id}/pins", json={"section_id": ids["sec43_id"]})
        assert pin_res.status_code == 201
    finally:
        main_module.app.dependency_overrides.clear()
        engine1.dispose()

    # Simulate clean application + database restart with a brand-new engine & sessionmaker
    engine2, _factory2 = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    try:
        client2 = TestClient(main_module.app)
        authenticate_test_client(client2, _factory2)
        reopened = client2.get(f"/api/threads/{thread_id}")
        assert reopened.status_code == 200
        data = reopened.json()
        assert data["name"] == "Restart Persistence Audit"
        assert data["answer_count"] == 1
        assert data["pinned_count"] == 1
        assert data["answers"][0]["citations"][0]["section_id"] == ids["sec43_id"]
        assert data["pinned_sections"][0]["section_id"] == ids["sec43_id"]
        assert client2.get(f"/matters/{thread_id}").status_code == 200
    finally:
        main_module.app.dependency_overrides.clear()
        engine2.dispose()


def test_matter_ask_prg_redirect_and_pin_unpin_no_duplicate_qa(tmp_path: Path, monkeypatch) -> None:
    """Regression (BUG-01, BUG-04, BUG-08, BUG-09): PRG 303 + submission_id prevents duplicate Q&As and UI text/modal render cleanly."""
    import re

    db_path = tmp_path / "prg_test.db"
    engine, factory = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    ids = _seed_corpus(factory)

    try:
        client = TestClient(main_module.app)
        csrf = authenticate_test_client(client, factory)
        matter = client.post(
            "/api/threads",
            json={"name": "PRG Duplicate Guard Matter", "description": "Test 303 redirect and pin reload safety."},
        ).json()
        thread_id = matter["id"]

        # Load GET /matters/{id} to obtain form submission_id
        detail_get = client.get(f"/matters/{thread_id}")
        assert detail_get.status_code == 200
        assert 'id="deleteMatterModal"' in detail_get.text
        token_match = re.search(r'name="submission_id"\s+value="([^"]+)"', detail_get.text)
        assert token_match is not None
        sub_id = token_match.group(1)

        # Submit form once without auto-following redirect -> must return 303 See Other
        post_resp = client.post(
            f"/matters/{thread_id}/ask",
            data={
                "question": "What does Section 43 of the Information Technology Act, 2000 deal with?",
                "submission_id": sub_id,
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )
        assert post_resp.status_code == 303
        assert post_resp.headers["location"] == f"/matters/{thread_id}"

        # Exact single Q&A created + proper singular UI wording ("1 entry", not "1 entrys")
        after_ask = client.get(f"/matters/{thread_id}")
        assert after_ask.status_code == 200
        assert "1 entry</span>" in after_ask.text
        assert "entrys" not in after_ask.text
        assert client.get(f"/api/threads/{thread_id}").json()["answer_count"] == 1

        # Simulate browser refresh (GET /matters/{id}) -> no duplicate Q&A
        assert client.get(f"/matters/{thread_id}").status_code == 200
        assert client.get(f"/api/threads/{thread_id}").json()["answer_count"] == 1

        # Simulate duplicate replay / double-click with same submission_id -> still 303 and no duplicate Q&A
        replay_resp = client.post(
            f"/matters/{thread_id}/ask",
            data={
                "question": "What does Section 43 of the Information Technology Act, 2000 deal with?",
                "submission_id": sub_id,
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )
        assert replay_resp.status_code == 303
        assert client.get(f"/api/threads/{thread_id}").json()["answer_count"] == 1

        # Pin and unpin Section 43, then reopen matter -> answer_count stays 1
        assert client.post(f"/api/threads/{thread_id}/pins", json={"section_id": ids["sec43_id"]}).status_code == 201
        assert client.get(f"/api/threads/{thread_id}").json()["answer_count"] == 1
        assert client.get(f"/api/threads/{thread_id}").json()["pinned_count"] == 1

        assert client.delete(f"/api/threads/{thread_id}/pins/{ids['sec43_id']}").status_code == 200
        reopened = client.get(f"/api/threads/{thread_id}").json()
        assert reopened["answer_count"] == 1
        assert reopened["pinned_count"] == 0

        # Library summary copy fix check ("2 documents · 3 sections")
        lib_html = client.get("/library")
        assert lib_html.status_code == 200
        assert "2 documents &middot; 3 sections" in lib_html.text
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()
