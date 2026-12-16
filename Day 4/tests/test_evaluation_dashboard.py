"""Unit and integration tests for the Day 4 Stage 3 Evaluation Dashboard."""

from __future__ import annotations

import csv
import io
import json
import sys
import threading
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app.main as main_module  # noqa: E402
from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Answer, Document, EvaluationRun, Section, Thread  # noqa: E402
from app.services.answer_service import AnswerClaim, AnswerResponse  # noqa: E402
from app.services.citation_service import CitationRecord  # noqa: E402
from app.services.evaluation_service import EvaluationService  # noqa: E402
from tests.auth_test_helper import authenticate_test_client  # noqa: E402


def _seed_eval_fixture(tmp_path: Path) -> tuple[sessionmaker, Path, dict[str, int]]:
    db_path = tmp_path / "eval_unit.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with get_session(factory) as db:
        doc1 = Document(
            title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
            document_type="Act",
            source_url="https://www.meity.gov.in/it2000",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Historical Original Enactment Only",
            file_path="data/raw/it_act_2000.pdf",
            checksum="1" * 64,
            processing_status="completed",
        )
        doc2 = Document(
            title="Digital Personal Data Protection Rules, 2025",
            document_type="Rules",
            source_url="https://www.meity.gov.in/dpdp_rules",
            authority="MeitY",
            publication_date="2025-11-13",
            version="G.S.R. 846(E)",
            file_path="data/raw/dpdp_rules_2025.pdf",
            checksum="2" * 64,
            processing_status="completed",
        )
        db.add_all([doc1, doc2])
        db.flush()

        sec43 = Section(
            document_id=doc1.id,
            section_number="43",
            heading="Penalty for damage to computer, computer system, etc",
            full_text="43. If any person without permission accesses a computer system, he shall be liable to pay damages.",
            page_number=15,
            source_location="PDF pp. 15-16",
        )
        sec66 = Section(
            document_id=doc1.id,
            section_number="66",
            heading="Hacking with computer system",
            full_text="66. Whoever with intent to cause wrongful loss alters or destroys information commits hacking.",
            page_number=19,
            source_location="PDF p. 19",
        )
        rule6 = Section(
            document_id=doc2.id,
            section_number="6",
            heading="Reasonable security safeguards",
            full_text="6. A Data Fiduciary shall protect personal data using encryption and security safeguards.",
            page_number=26,
            source_location="PDF p. 26",
        )
        db.add_all([sec43, sec66, rule6])
        db.flush()
        ids = {
            "doc1_id": doc1.id,
            "doc2_id": doc2.id,
            "sec43_id": sec43.id,
            "sec66_id": sec66.id,
            "rule6_id": rule6.id,
            "engine": engine,
        }

    dataset = {
        "dataset_name": "Fixture Eval Dataset",
        "version": "1.0.0-test",
        "questions": [
            {
                "question_id": "T-01",
                "category": "Penalties",
                "question": "Supported exact match question",
                "support_status": "supported",
                "expected_document_id": ids["doc1_id"],
                "expected_document": "Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
                "expected_section_ids": [ids["sec43_id"]],
                "expected_section_numbers": ["43"],
                "relevance_explanation": "Sec 43 damages",
            },
            {
                "question_id": "T-02",
                "category": "Security",
                "question": "Supported multi-expected with extra non-expected existing citation",
                "support_status": "supported",
                "expected_document_id": ids["doc2_id"],
                "expected_document": "Digital Personal Data Protection Rules, 2025",
                "expected_section_ids": [ids["rule6_id"]],
                "expected_section_numbers": ["6"],
                "relevance_explanation": "Rule 6 safeguards",
            },
            {
                "question_id": "T-03",
                "category": "Offences",
                "question": "Supported question failing with nonexistent citation + missing expected",
                "support_status": "supported",
                "expected_document_id": ids["doc1_id"],
                "expected_document": "Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
                "expected_section_ids": [ids["sec66_id"]],
                "expected_section_numbers": ["66"],
                "relevance_explanation": "Sec 66 hacking",
            },
            {
                "question_id": "T-04",
                "category": "Unsupported",
                "question": "Unsupported question properly refused",
                "support_status": "unsupported",
                "expected_document_id": None,
                "expected_document": "Unsupported / Out of Scope",
                "expected_section_ids": [],
                "expected_section_numbers": [],
                "relevance_explanation": "Not in corpus",
            },
            {
                "question_id": "T-05",
                "category": "Unsupported",
                "question": "Unsupported question wrongly answered with citation",
                "support_status": "unsupported",
                "expected_document_id": None,
                "expected_document": "Unsupported / Out of Scope",
                "expected_section_ids": [],
                "expected_section_numbers": [],
                "relevance_explanation": "Not in corpus",
            },
        ],
    }
    ds_path = tmp_path / "fixture_eval.json"
    ds_path.write_text(json.dumps(dataset), encoding="utf-8")
    return factory, ds_path, ids


def _cit_rec(sec_id: int, doc_id: int, doc_title: str, doc_type: str, sec_num: str, heading: str) -> CitationRecord:
    return CitationRecord(
        section_id=sec_id,
        document_id=doc_id,
        document_title=doc_title,
        document_type=doc_type,
        section_number=sec_num,
        heading=heading,
        source_location="PDF p. 1",
        page_number=1,
        version="v1",
        excerpt="Excerpt",
        viewer_url=f"/documents/{doc_id}#section-{sec_id}",
    )


def test_metrics_citation_existence_vs_support_missing_and_incorrect(tmp_path: Path) -> None:
    """Verify strict separation of citation existence vs support, recall/precision, refusal rate, and no thread pollution."""
    factory, ds_path, ids = _seed_eval_fixture(tmp_path)
    engine = ids["engine"]

    class _StubAnswerService:
        def answer_question(self, db, question: str, thread_id=None, persist: bool = True) -> AnswerResponse:
            assert persist is False
            assert thread_id is None
            if "T-01" in question or question == "Supported exact match question":
                cit = _cit_rec(ids["sec43_id"], ids["doc1_id"], "Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)", "Act", "43", "Penalty")
                claim = AnswerClaim("Claim 43", "Sec 43", ids["sec43_id"], ids["doc1_id"], cit.viewer_url, "liable to pay damages")
                return AnswerResponse(question, True, "answered", "Sec 43 summary", [], [claim], [], [cit])
            if question.startswith("Supported multi-expected"):
                # Emits expected Rule 6 AND an existing-in-DB but non-expected Section 43
                c_ok = _cit_rec(ids["rule6_id"], ids["doc2_id"], "Digital Personal Data Protection Rules, 2025", "Rules", "6", "Safeguards")
                c_extra = _cit_rec(ids["sec43_id"], ids["doc1_id"], "Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)", "Act", "43", "Penalty")
                cl1 = AnswerClaim("Rule 6", "Rule 6", ids["rule6_id"], ids["doc2_id"], c_ok.viewer_url, "encryption and security safeguards")
                cl2 = AnswerClaim("Extra 43", "Sec 43", ids["sec43_id"], ids["doc1_id"], c_extra.viewer_url, "liable to pay damages")
                return AnswerResponse(question, True, "answered", "Rule 6 + extra", [], [cl1, cl2], [], [c_ok, c_extra])
            if question.startswith("Supported question failing"):
                # Emits a fabricated/nonexistent section_id=99999 and misses expected Section 66
                c_fake = _cit_rec(99999, ids["doc1_id"], "Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)", "Act", "999", "Fake")
                return AnswerResponse(question, True, "answered", "Fabricated", [], [], [], [c_fake])
            if question.startswith("Unsupported question properly refused"):
                return AnswerResponse(question, False, "not_found", "Refused cleanly", [], [], [], [])
            # Unsupported question wrongly answered with existing Rule 6
            c_bad = _cit_rec(ids["rule6_id"], ids["doc2_id"], "Digital Personal Data Protection Rules, 2025", "Rules", "6", "Safeguards")
            return AnswerResponse(question, True, "answered", "Wrongly answered unsupported", [], [], [], [c_bad])

    try:
        svc = EvaluationService(dataset_path=ds_path)
        with get_session(factory) as db:
            run_detail = svc.run_benchmark(db, answer_service=_StubAnswerService())

        m = run_detail["metrics"]
        assert m["total_questions"] == 5
        assert m["supported_questions"] == 3
        assert m["unsupported_questions"] == 2
        assert m["correct_supported"] == 2
        assert m["incorrect_supported"] == 1
        assert m["correct_refusals"] == 1
        assert m["incorrect_refusals"] == 1
        assert m["supported_answer_accuracy"] == 66.67
        assert m["refusal_rate"] == 50.0
        assert m["overall_accuracy"] == 60.0

        # Emitted citations: T-01 (1 exists, 1 supported), T-02 (2 exist, 1 supported), T-03 (1 fake: 0 exist, 0 sup), T-05 (1 exists, 0 sup)
        # Total = 5, Existing = 4 (80.0%), Strictly Supported = 2 (40.0%)
        assert m["total_citations"] == 5
        assert m["existing_citations"] == 4
        assert m["supported_citations"] == 2
        assert m["citation_existence_accuracy"] == 80.0
        assert m["strict_citation_support"] == 40.0
        assert m["expected_section_precision"] == 40.0
        # Expected sections across supported (3 total): T-01 matched (1), T-02 matched (1), T-03 missed (0) -> 2/3 = 66.67%
        assert m["expected_section_recall"] == 66.67

        by_qid = {r["question_id"]: r for r in run_detail["results"]}
        assert by_qid["T-01"]["passed"] is True and not by_qid["T-01"]["has_citation_error"]
        assert by_qid["T-02"]["passed"] is True and by_qid["T-02"]["has_citation_error"] is True
        assert len(by_qid["T-02"]["incorrect_citations"]) == 1
        assert by_qid["T-03"]["passed"] is False and len(by_qid["T-03"]["missing_expected"]) == 1
        assert by_qid["T-04"]["passed"] is True
        assert by_qid["T-05"]["passed"] is False and by_qid["T-05"]["has_citation_error"] is True

        # Persistence & zero thread/answer pollution check
        with get_session(factory) as db:
            assert db.query(Thread).count() == 0
            assert db.query(Answer).count() == 0
            assert db.query(EvaluationRun).count() == 1
            reloaded = svc.get_run_detail(db, run_detail["run_id"])
            assert reloaded is not None and len(reloaded["results"]) == 5

            json_export = json.loads(svc.export_run_json(db, run_detail["run_id"]) or "{}")
            assert json_export["metrics"]["strict_citation_support"] == 40.0
            assert len(json_export["results"]) == 5

            csv_text = svc.export_run_csv(db, run_detail["run_id"]) or ""
            rows = list(csv.reader(io.StringIO(csv_text)))
            assert any(r and r[0] == "metric.citation_existence_accuracy" and r[1] == "80.0" for r in rows)
            assert any(r and r[0] == "T-03" for r in rows)
    finally:
        engine.dispose()


def test_dashboard_routes_duplicate_run_guard_export_and_error_handling(tmp_path: Path, monkeypatch) -> None:
    """Verify /evaluation does not auto-run, blocks concurrent runs with 409, exports JSON/CSV, and handles errors."""
    factory, ds_path, ids = _seed_eval_fixture(tmp_path)
    engine = ids["engine"]

    gate = threading.Event()
    entered = threading.Event()

    class _SlowAnswerService:
        def answer_question(self, db, question: str, thread_id=None, persist: bool = True) -> AnswerResponse:
            entered.set()
            gate.wait(timeout=3.0)
            return AnswerResponse(question, False, "not_found", "Slow refusal", [], [], [], [])

    def _override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    eval_svc = EvaluationService(dataset_path=ds_path)
    monkeypatch.setattr(main_module, "_evaluation_service", eval_svc)
    monkeypatch.setattr(main_module, "_answer_service", _SlowAnswerService())
    main_module.app.dependency_overrides[main_module.get_db] = _override_get_db

    try:
        client = TestClient(main_module.app)
        authenticate_test_client(client, factory)

        # Opening GET /evaluation must NOT auto-run evaluation
        page = client.get("/evaluation")
        assert page.status_code == 200
        assert "Legal Research Evaluation Dashboard" in page.text
        assert client.get("/api/evaluation/runs").json()["runs"] == []

        # Missing run errors (404) & export with no runs (404)
        assert client.get("/api/evaluation/runs/9999").status_code == 404
        assert client.get("/api/evaluation/export?format=json").status_code == 404

        # Start run #1 -> 202 Accepted
        start1 = client.post("/api/evaluation/run")
        assert start1.status_code == 202
        run_id = start1.json()["run_id"]
        assert entered.wait(timeout=2.0)

        # Attempting concurrent run #2 must fail cleanly with 409 Conflict
        start2 = client.post("/api/evaluation/run")
        assert start2.status_code == 409
        assert "already in progress" in start2.json()["detail"].lower()

        # Release worker to finish
        gate.set()
        for _ in range(40):
            st = client.get(f"/api/evaluation/status?run_id={run_id}").json()
            if not st["is_running"] and st["current_run"]["status"] == "completed":
                break
            time.sleep(0.05)

        final_detail = client.get(f"/api/evaluation/runs/{run_id}").json()
        assert final_detail["status"] == "completed"
        assert len(final_detail["results"]) == 5

        # Invalid export format -> 400; valid JSON & CSV exports -> 200
        assert client.get(f"/api/evaluation/runs/{run_id}/export?format=xml").status_code == 400
        exp_json = client.get(f"/api/evaluation/runs/{run_id}/export?format=json")
        assert exp_json.status_code == 200
        assert "attachment" in exp_json.headers.get("content-disposition", "")
        assert exp_json.json()["run_id"] == run_id

        exp_csv = client.get(f"/api/evaluation/runs/{run_id}/export?format=csv")
        assert exp_csv.status_code == 200
        assert "T-01" in exp_csv.text
    finally:
        gate.set()
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def test_real_40_question_benchmark_dataset_execution_in_isolated_run(tmp_path: Path) -> None:
    """Integration check: process all 40 real dataset questions via EvaluationService against real corpus DB without mutating prod DB."""
    from app.config import settings
    from app.database import SessionLocal

    db_path = settings.processed_data_dir / "lexcite.db"
    if not db_path.exists():
        return

    svc = EvaluationService()
    data = svc.load_dataset()
    assert len(data["questions"]) == 40

    # Evaluate all 40 questions read-only against real SQLite + FAISS without writing EvaluationRun rows into dev DB
    with SessionLocal() as db:
        from sqlalchemy.orm import joinedload

        sec_by_id = {
            s.id: s for s in db.scalars(select(Section).options(joinedload(Section.document))).all()
        }
        rows = [
            svc._evaluate_single_question(db, main_module._answer_service, item, sec_by_id)
            for item in data["questions"]
        ]
        metrics = svc.compute_run_metrics(rows)

    assert len(rows) == 40
    assert metrics["supported_questions"] == 37
    assert metrics["unsupported_questions"] == 3
    assert metrics["correct_supported"] == 37
    assert metrics["correct_refusals"] == 3
    assert metrics["citation_existence_accuracy"] == 100.0
    assert metrics["supported_answer_accuracy"] == 100.0
    assert metrics["refusal_rate"] == 100.0
    assert metrics["overall_accuracy"] == 100.0
