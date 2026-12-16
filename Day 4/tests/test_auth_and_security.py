"""Day 4 Stage 4 tests: authentication, CSRF, input/upload security, citation integrity, and refusals."""

from __future__ import annotations

from dataclasses import replace
import re
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app.config as config_module  # noqa: E402
import app.main as main_module  # noqa: E402
import app.services.auth_service as auth_module  # noqa: E402
import app.services.document_service as document_module  # noqa: E402
import app.services.upload_security as upload_module  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import create_db_engine, get_db, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from app.services.auth_service import (  # noqa: E402
    AuthService,
    AuthValidationError,
    create_signed_session_token,
    hash_password,
    sanitize_next_path,
    verify_password,
    verify_signed_session_token,
)
from app.services.citation_service import CitationService  # noqa: E402
from app.services.evaluation_service import EvaluationService  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.retrieval_service import HybridRetrievalService  # noqa: E402
from app.services.section_service import SectionService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService  # noqa: E402
from app.services.upload_security import (  # noqa: E402
    UploadValidationError,
    sanitize_pdf_filename,
    save_validated_pdf_upload,
)
from tests.auth_test_helper import authenticate_test_client  # noqa: E402


def _make_isolated_env(tmp_path: Path, monkeypatch) -> tuple[object, sessionmaker]:
    db_path = tmp_path / "stage4_sec.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    patched_settings = replace(
        settings,
        raw_data_dir=tmp_path / "raw",
        processed_data_dir=tmp_path / "processed",
        secret_key="stage4-test-only-signing-secret-key-0001",
    )
    for mod in (config_module, main_module, auth_module, upload_module, document_module):
        monkeypatch.setattr(mod, "settings", patched_settings)
    monkeypatch.setenv("SECRET_KEY", "stage4-test-only-signing-secret-key-0001")

    def _override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    main_module.app.dependency_overrides[get_db] = _override_db
    return engine, factory


def test_password_hashing_bootstrap_and_session_tampering(tmp_path: Path, monkeypatch) -> None:
    """Verify scrypt hashing, no default admin creation, env bootstrap, and token integrity."""
    h1 = hash_password("LexCite#Strong99")
    h2 = hash_password("LexCite#Strong99")
    assert h1.startswith("scrypt$")
    assert h1 != h2  # Unique per-user random salt
    assert "LexCite#Strong99" not in h1
    assert verify_password("LexCite#Strong99", h1) is True
    assert verify_password("wrong-password", h1) is False

    engine, factory = _make_isolated_env(tmp_path, monkeypatch)
    auth = AuthService()
    try:
        monkeypatch.delenv("LEXCITE_ADMIN_USERNAME", raising=False)
        monkeypatch.delenv("LEXCITE_ADMIN_PASSWORD", raising=False)
        clean_settings = replace(auth_module.settings, admin_username="", admin_password="")
        monkeypatch.setattr(auth_module, "settings", clean_settings)

        with get_session(factory) as db:
            # No default admin credentials created automatically
            assert auth.bootstrap_admin_from_env(db) is None
            assert auth.count_users(db) == 0

            # Env-var bootstrap creates admin cleanly once
            monkeypatch.setenv("LEXCITE_ADMIN_USERNAME", "sec_admin")
            monkeypatch.setenv("LEXCITE_ADMIN_PASSWORD", "Bootstrap#Strong2026")
            boot = auth.bootstrap_admin_from_env(db)
            assert boot is not None
            assert boot.username == "sec_admin"
            assert boot.role == "admin"

            # Validation guards
            try:
                auth.create_user(db, "bad user!", "ValidPass123")
                assert False, "Expected AuthValidationError on invalid username"
            except AuthValidationError:
                pass
            try:
                auth.create_user(db, "legal_assoc", "short")
                assert False, "Expected AuthValidationError on short password"
            except AuthValidationError:
                pass

            token, _sid = create_signed_session_token(boot, ttl_seconds=60)
            assert verify_signed_session_token(token)["un"] == "sec_admin"
            assert verify_signed_session_token(token + "tamper") is None
            expired, _ = create_signed_session_token(boot, ttl_seconds=-5)
            assert verify_signed_session_token(expired) is None

        # Open redirect sanitization
        assert sanitize_next_path("/matters/1?q=43") == "/matters/1?q=43"
        assert sanitize_next_path("//evil.example/phish") == "/"
        assert sanitize_next_path("https://evil.example") == "/"
        assert sanitize_next_path("/login") == "/"
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_unauthenticated_access_login_logout_csrf_and_security_headers(tmp_path: Path, monkeypatch) -> None:
    """Verify route protection, login/logout lifecycle, CSRF enforcement, and HTTP security headers."""
    engine, factory = _make_isolated_env(tmp_path, monkeypatch)
    try:
        client = TestClient(main_module.app)

        # /health stays public; protected HTML pages redirect 303 to /login; API routes return 401
        health = client.get("/health")
        assert health.status_code == 200
        assert health.headers["x-content-type-options"] == "nosniff"
        assert health.headers["x-frame-options"] == "DENY"
        assert "content-security-policy" in health.headers

        for html_path in ("/", "/library", "/matters", "/evaluation"):
            resp = client.get(html_path, follow_redirects=False)
            assert resp.status_code == 303
            assert resp.headers["location"].startswith("/login?next=")

        for api_method, api_path in (
            ("GET", "/api/auth/me"),
            ("GET", "/api/library"),
            ("GET", "/api/threads"),
            ("POST", "/api/ask"),
            ("POST", "/api/evaluation/run"),
        ):
            r = client.request(api_method, api_path)
            assert r.status_code == 401

        # Create real account & verify bad login returns 401 without revealing account state
        with get_session(factory) as db:
            AuthService().create_user(db, "associate1", "AssocPass#2026", full_name="Legal Assoc", role="associate")

        login_page = client.get("/login")
        assert login_page.status_code == 200
        login_csrf = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_page.text).group(1)

        # Missing CSRF on login fails 403
        no_csrf_login = client.post(
            "/login",
            data={"username": "associate1", "password": "AssocPass#2026"},
            follow_redirects=False,
        )
        assert no_csrf_login.status_code == 403

        # Wrong password fails 401
        bad_login = client.post(
            "/login",
            data={"username": "associate1", "password": "WrongPassword99", "csrf_token": login_csrf},
            follow_redirects=False,
        )
        assert bad_login.status_code == 401
        assert "Invalid username or password." in bad_login.text

        # Successful login issues HttpOnly cookie & allows authenticated access
        active_csrf = authenticate_test_client(client, factory, username="associate1", password="AssocPass#2026", role="associate")
        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["username"] == "associate1"
        assert me.json()["role"] == "associate"

        # CSRF checks on HTML form and JSON API mutations
        bad_form = client.post("/matters", data={"name": "No CSRF Matter", "csrf_token": "wrong-token"}, follow_redirects=False)
        assert bad_form.status_code == 403

        bad_api = client.post(
            "/api/threads",
            json={"name": "No CSRF Header"},
            headers={"X-CSRF-Token": "tampered"},
        )
        assert bad_api.status_code == 403

        ok_create = client.post("/api/threads", json={"name": "Authorized Matter"})
        assert ok_create.status_code == 201

        # Tampered session cookie rejected cleanly
        tampered_client = TestClient(main_module.app)
        tampered_client.cookies.set(auth_module.settings.session_cookie_name, "ZmFrZQ.badsignature")
        assert tampered_client.get("/api/threads").status_code == 401

        # Logout clears cookie and blocks subsequent requests
        out = client.post("/logout", data={"csrf_token": active_csrf}, follow_redirects=False)
        assert out.status_code == 303
        assert out.headers["location"] == "/login?logged_out=1"
        assert client.get("/api/auth/me").status_code == 401
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_upload_validation_and_input_sanitization(tmp_path: Path, monkeypatch) -> None:
    """Verify PDF upload security (traversal, extension, magic bytes, size, admin role) & API input bounds."""
    # Unit checks on upload_security helpers
    assert sanitize_pdf_filename("DPDP Rules 2025.pdf") == "DPDP_Rules_2025.pdf"
    for bad_name in ("", "../secret.pdf", "sub\\file.pdf", ".env.pdf", "shell.pdf.exe", "notes.txt", "a\x00b.pdf"):
        try:
            sanitize_pdf_filename(bad_name)
            assert False, f"Expected rejection for filename {bad_name!r}"
        except UploadValidationError:
            pass

    try:
        save_validated_pdf_upload("fake.pdf", b"<html><script>alert(1)</script></html>", target_dir=tmp_path)
        assert False, "Expected magic-byte rejection"
    except UploadValidationError as exc:
        assert exc.status_code == 400

    try:
        save_validated_pdf_upload("big.pdf", b"%PDF-1.4\n" + b"A" * 2048, target_dir=tmp_path, max_size_bytes=512)
        assert False, "Expected oversized upload rejection"
    except UploadValidationError as exc:
        assert exc.status_code == 413

    engine, factory = _make_isolated_env(tmp_path, monkeypatch)
    try:
        # Associate role forbidden from corpus upload (403)
        assoc_client = TestClient(main_module.app)
        authenticate_test_client(assoc_client, factory, username="assoc_uploader", role="associate")
        forbidden_up = assoc_client.post(
            "/api/documents/upload",
            files={"file": ("valid.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
            data={"title": "Test Gazette", "document_type": "Notification"},
        )
        assert forbidden_up.status_code == 403

        # Admin upload enforces PDF extension, magic signature, and safe storage inside raw_data_dir
        admin_client = TestClient(main_module.app)
        csrf = authenticate_test_client(admin_client, factory, username="admin_uploader", role="admin")

        bad_ext = admin_client.post(
            "/api/documents/upload",
            files={"file": ("malware.exe", b"%PDF-1.4\n%%EOF", "application/octet-stream")},
            data={"title": "Executable Attempt", "document_type": "Notification"},
        )
        assert bad_ext.status_code == 400

        bad_magic = admin_client.post(
            "/api/documents/upload",
            files={"file": ("spoof.pdf", b"MZ-NOT-A-PDF", "application/pdf")},
            data={"title": "Spoofed PDF", "document_type": "Notification"},
        )
        assert bad_magic.status_code == 400

        bad_trav = admin_client.post(
            "/api/documents/upload",
            files={"file": ("../../escape.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
            data={"title": "Traversal Attempt", "document_type": "Notification"},
        )
        assert bad_trav.status_code == 400

        # Valid minimal PDF using PyMuPDF so parser succeeds cleanly
        import pymupdf

        pdf_doc = pymupdf.open()
        page = pdf_doc.new_page()
        page.insert_text((72, 72), "G.S.R. 999(E) - Official Test Notification under IT Act.")
        pdf_bytes = pdf_doc.tobytes()
        pdf_doc.close()

        good_up = admin_client.post(
            "/api/documents/upload",
            files={"file": ("custom notice.pdf", pdf_bytes, "application/pdf")},
            data={
                "title": "Test Gazette Notification",
                "document_type": "Notification",
                "authority": "MeitY",
                "source_url": "https://www.meity.gov.in/test.pdf",
            },
        )
        assert good_up.status_code == 201
        up_json = good_up.json()
        assert up_json["filename"] == "custom_notice.pdf"
        assert (tmp_path / "raw" / "custom_notice.pdf").exists()

        # Input bounds & injection/XSS checks
        assert admin_client.get("/api/library", params={"q": "x" * 350}).status_code == 400
        assert admin_client.post("/api/ask", json={"question": "q" * 2100}).status_code == 422
        assert admin_client.post("/api/ask", json={"question": "bad\x00question"}).status_code == 400
        assert admin_client.get("/api/sections/0").status_code == 422
        assert admin_client.get("/api/threads/-5").status_code == 422
        assert admin_client.get("/api/evaluation/runs/0/export").status_code == 422

        # SQLi-like search string is parameterized cleanly in FTS/LIKE
        sqli = admin_client.get("/api/library", params={"q": "' OR 1=1 --; DROP TABLE sections;"})
        assert sqli.status_code == 200

        # XSS payload escaped in rendered matters template
        xss_name = "<script>alert('xss')</script>"
        admin_client.post("/matters", data={"name": xss_name, "csrf_token": csrf}, follow_redirects=False)
        matters_html = admin_client.get("/matters")
        assert matters_html.status_code == 200
        assert "<script>alert('xss')</script>" not in matters_html.text
        assert "&lt;script&gt;alert" in matters_html.text
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_citation_checker_edge_cases_and_schedule_resolutions(tmp_path: Path) -> None:
    """Test CitationService edge cases, refusal paths, Schedule cross-refs, and Sec 1 pruning."""
    db_path = tmp_path / "cite_edge.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    class _HashEmbedder:
        dimension = 32

        def encode(self, texts: list[str], **_kwargs):
            import numpy as np

            out = np.zeros((len(texts), self.dimension), dtype="float32")
            for row, txt in enumerate(texts):
                for tok in re.findall(r"[a-z0-9]+", txt.lower()):
                    out[row, sum(ord(c) for c in tok) % self.dimension] += 1.0
                norm = float(np.linalg.norm(out[row]))
                if norm > 0:
                    out[row] /= norm
            return out

    with get_session(factory) as db:
        it_act = Document(
            title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
            document_type="Act",
            source_url="https://example.test/it.pdf",
            authority="MeitY",
            file_path="data/raw/it_act_2000.pdf",
            checksum="e" * 64,
            processing_status="completed",
        )
        dpdp_act = Document(
            title="Digital Personal Data Protection Act, 2023",
            document_type="Act",
            source_url="https://example.test/dpdp.pdf",
            authority="MeitY",
            file_path="data/raw/dpdp_act_2023.pdf",
            checksum="f" * 64,
            processing_status="completed",
        )
        dpdp_rules = Document(
            title="Digital Personal Data Protection Rules, 2025",
            document_type="Rules",
            source_url="https://example.test/dpdp_rules.pdf",
            authority="MeitY",
            file_path="data/raw/dpdp_rules_2025.pdf",
            checksum="9" * 64,
            processing_status="completed",
        )
        db.add_all([it_act, dpdp_act, dpdp_rules])
        db.flush()

        s_sec1 = Section(
            document_id=it_act.id,
            section_number="1",
            heading="Short title, extent, commencement and application",
            full_text="1. Short title, extent, commencement and application. It applies also to any offence or contravention committed outside India.",
            page_number=2,
            source_location="PDF p. 2",
        )
        s_sec75 = Section(
            document_id=it_act.id,
            section_number="75",
            heading="Act to apply for offence or contravention commited outside India",
            full_text="75. Act to apply for offence or contravention commited outside India. Applies to any offence outside India if computer is located in India.",
            page_number=23,
            source_location="PDF p. 23",
        )
        s_sec85 = Section(
            document_id=it_act.id,
            section_number="85",
            heading="Offences by companies",
            full_text="85. Offences by companies. Where a person committing a contravention is a company, every person in charge shall be guilty.",
            page_number=24,
            source_location="PDF p. 24",
        )
        s_empty = Section(
            document_id=it_act.id,
            section_number="99",
            heading="Empty test placeholder",
            full_text="   ",
            page_number=99,
            source_location="PDF p. 99",
        )
        s_dpdp33 = Section(
            document_id=dpdp_act.id,
            section_number="33",
            heading="Penalties",
            full_text="33. (1) If breach is significant, the Board may impose monetary penalty specified in the Schedule having regard to nature and gravity.",
            page_number=16,
            source_location="PDF p. 16",
        )
        s_dpdp_sched = Section(
            document_id=dpdp_act.id,
            section_number="The Schedule",
            heading="The Schedule",
            full_text="THE SCHEDULE [See section 33 (1)] Breach of obligation of Data Fiduciary: Penalty which may extend to two hundred crore rupees.",
            page_number=20,
            source_location="PDF p. 20",
        )
        s_rule4 = Section(
            document_id=dpdp_rules.id,
            section_number="4",
            heading="Registration and obligations of Consent Manager",
            full_text="4. (1) A person fulfilling conditions set out in Part A of First Schedule may apply. (3) The Consent Manager shall have obligations as specified in Part B of First Schedule.",
            page_number=25,
            source_location="PDF p. 25",
        )
        s_sched1 = Section(
            document_id=dpdp_rules.id,
            section_number="First Schedule",
            heading="First Schedule",
            full_text="FIRST SCHEDULE PART A Conditions of registration of Consent Manager: company incorporated in India with net worth not less than two crore rupees.",
            page_number=31,
            source_location="PDF p. 31",
        )
        db.add_all([s_sec1, s_sec75, s_sec85, s_empty, s_dpdp33, s_dpdp_sched, s_rule4, s_sched1])
        db.flush()

        for sec in (s_sec1, s_sec75, s_sec85, s_dpdp33, s_dpdp_sched, s_rule4, s_sched1):
            db.add(Chunk(section_id=sec.id, chunk_index=0, content=sec.full_text, token_count=len(sec.full_text.split())))
        db.flush()

        KeywordSearchService().build_fts_index(db)
        sem = SemanticSearchService(
            index_path=tmp_path / "c.faiss",
            meta_path=tmp_path / "c.json",
            encoder=_HashEmbedder(),
        )
        sem.build_faiss_index(db)

        cit_svc = CitationService()
        # Valid citation check
        assert cit_svc.validate_section(db, s_sec75.id, it_act.id, "75", {s_sec75.id}).valid is True
        # Nonexistent section ID
        assert cit_svc.validate_section(db, 999999, it_act.id, "75", {999999}).valid is False
        # Document-section mismatch
        assert cit_svc.validate_section(db, s_sec75.id, dpdp_act.id, "75", {s_sec75.id}).valid is False
        # Wrong section number
        assert cit_svc.validate_section(db, s_sec75.id, it_act.id, "85", {s_sec75.id}).valid is False
        # Disallowed/unretrieved section ID
        assert cit_svc.validate_section(db, s_sec75.id, it_act.id, "75", {s_sec85.id}).valid is False
        # Empty stored legal text rejected
        assert cit_svc.validate_section(db, s_empty.id, it_act.id, "99", {s_empty.id}).valid is False

        retrieval = HybridRetrievalService(
            section_service=SectionService(),
            keyword_service=KeywordSearchService(),
            semantic_service=sem,
        )
        ans_svc = AnswerService(section_service=SectionService(), citation_service=cit_svc, retrieval_service=retrieval)

        # Dual explicit section + Schedule (EVAL-08 pattern)
        res_08 = ans_svc.answer_question(
            db,
            "How are monetary penalties imposed and quantified under Section 33 and the Schedule of the Digital Personal Data Protection Act, 2023?",
            persist=False,
        )
        assert res_08.answered is True
        assert [c.section_number for c in res_08.citations] == ["33", "The Schedule"]

        # Incorporated Schedule cross-reference (EVAL-20 pattern)
        res_20 = ans_svc.answer_question(
            db,
            "What are the registration conditions and obligations of a Consent Manager under Rule 4 of the DPDP Rules, 2025?",
            persist=False,
        )
        assert res_20.answered is True
        assert [c.section_number for c in res_20.citations] == ["4", "First Schedule"]

        # Short title Section 1 pruned (EVAL-04 pattern)
        res_04 = ans_svc.answer_question(
            db,
            "Does the Information Technology Act, 2000 apply to offences committed outside India and when are companies liable?",
            persist=False,
        )
        assert res_04.answered is True
        cited_nums_04 = [c.section_number for c in res_04.citations]
        assert "1" not in cited_nums_04
        assert "75" in cited_nums_04 or "85" in cited_nums_04

        # Refusals preserved cleanly
        ref_out = ans_svc.answer_question(db, "How does SEBI regulate capital adequacy?", persist=False)
        assert ref_out.answered is False and ref_out.status == "out_of_scope" and ref_out.citations == []

        ref_unimp = ans_svc.answer_question(db, "What does the Digital India Act 2026 provide?", persist=False)
        assert ref_unimp.answered is False and ref_unimp.status == "not_found" and ref_unimp.citations == []
    engine.dispose()


def test_csv_formula_neutralization(tmp_path: Path) -> None:
    """Verify EvaluationService.export_run_csv prefixes spreadsheet formula triggers."""
    from app.models import EvaluationResult, EvaluationRun

    db_path = tmp_path / "csv_safe.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with get_session(factory) as db:
        run = EvaluationRun(dataset_name="test", dataset_version="1.0", status="completed", total_questions=1, completed_questions=1)
        db.add(run)
        db.flush()
        db.add(
            EvaluationResult(
                run_id=run.id,
                question_id="=EVIL()",
                category="+CAT",
                support_status="supported",
                question_text="@SUM(1,2)",
                expected_document="IT Act",
                actual_answered=True,
                actual_status="answered",
            )
        )
        db.flush()
        csv_text = EvaluationService().export_run_csv(db, run.id)
        assert csv_text is not None
        assert "'=EVIL()" in csv_text
        assert "'+CAT" in csv_text
        assert "'@SUM(1,2)" in csv_text
    engine.dispose()
