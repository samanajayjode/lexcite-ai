"""Day 4 Stage 1 regression tests for stability, cross-doc boundaries, citation grounding, and UI/persistence."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app.main as main_module  # noqa: E402
from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.retrieval_service import HybridRetrievalService  # noqa: E402
from app.services.section_service import SectionService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService, normalize_vectors  # noqa: E402
from tests.auth_test_helper import authenticate_test_client  # noqa: E402


def _norm_ws(text: str) -> str:
    return " ".join(text.split())


def test_hybrid_multi_document_boundaries_and_relevance_pruning(tmp_path: Path) -> None:
    """BUG-02 & Section 4: HybridRetrievalService enforces multi-doc boundaries and prunes off-topic citations."""
    import numpy as np

    db_path = tmp_path / "multi_boundary.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with get_session(factory) as db:
        it_act = Document(
            title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
            document_type="Act",
            source_url="https://www.meity.gov.in/it2000",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Historical Original Enactment Only — NOT current consolidated law",
            file_path="data/raw/it2000.pdf",
            checksum="1" * 64,
            processing_status="completed",
        )
        dpdp_act = Document(
            title="Digital Personal Data Protection Act, 2023",
            document_type="Act",
            source_url="https://www.meity.gov.in/dpdp2023",
            authority="MeitY",
            publication_date="2023-08-11",
            version="Act No. 22 of 2023",
            file_path="data/raw/dpdp2023.pdf",
            checksum="2" * 64,
            processing_status="completed",
        )
        dpdp_rules = Document(
            title="Digital Personal Data Protection Rules, 2025",
            document_type="Rules",
            source_url="https://www.meity.gov.in/dpdprules",
            authority="MeitY",
            publication_date="2025-11-13",
            version="G.S.R. 846(E)",
            file_path="data/raw/dpdprules.pdf",
            checksum="3" * 64,
            processing_status="completed",
        )
        db.add_all([it_act, dpdp_act, dpdp_rules])
        db.flush()

        # Deliberately plant an unrelated "personal data breach" mention in IT Act + off-topic Section 10 SDF in DPDP Act
        it_noise = Section(
            document_id=it_act.id,
            section_number="43",
            heading="Penalty for damage to computer, computer system, etc",
            full_text="43. Penalty for unauthorized computer damage or personal data breach liability.",
            page_number=15,
            source_location="PDF p. 15",
        )
        sec8 = Section(
            document_id=dpdp_act.id,
            section_number="8",
            heading="General obligations of Data Fiduciary",
            full_text=(
                "8. (1) A Data Fiduciary shall comply with this Act.\n"
                "(6) In the event of a personal data breach, the Data Fiduciary shall give the Board "
                "and each affected Data Principal, intimation of such breach in such form and manner as may be prescribed."
            ),
            page_number=7,
            source_location="PDF pp. 7-8",
        )
        sec10_sdf = Section(
            document_id=dpdp_act.id,
            section_number="10",
            heading="Additional obligations of Significant Data Fiduciary",
            full_text=(
                "10. (1) A Significant Data Fiduciary shall appoint a Data Protection Officer and conduct "
                "periodic personal data protection impact assessments and audits."
            ),
            page_number=8,
            source_location="PDF p. 8",
        )
        rule7 = Section(
            document_id=dpdp_rules.id,
            section_number="7",
            heading="Intimation of personal data breach",
            full_text=(
                "7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, "
                "the Data Fiduciary shall intimate each affected Data Principal without delay and report to the Board within 72 hours."
            ),
            page_number=26,
            source_location="PDF p. 26",
        )
        db.add_all([it_noise, sec8, sec10_sdf, rule7])
        db.flush()
        for sec in db.scalars(select(Section)).all():
            db.add(Chunk(section_id=sec.id, chunk_index=0, content=sec.full_text, token_count=len(sec.full_text.split())))
        db.flush()
        KeywordSearchService().build_fts_index(db)

        class _AxisEncoder:
            def encode(self, sentences, batch_size=32, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=False):
                rows = []
                for txt in sentences:
                    low = txt.lower()
                    v = [
                        float(sum(1 for k in ("personal", "data", "breach", "intimation", "reporting", "board") if k in low)) * 2.0 + 0.2,
                        float(sum(1 for k in ("significant", "fiduciary", "audit", "impact", "personal", "data") if k in low)) * 2.0 + 0.2,
                    ]
                    rows.append(v)
                arr = np.asarray(rows, dtype=np.float32)
                return normalize_vectors(arr) if normalize_embeddings else arr

        sem_service = SemanticSearchService(
            index_path=tmp_path / "m.faiss",
            meta_path=tmp_path / "m_meta.json",
            encoder=_AxisEncoder(),
        )
        sem_service.build_faiss_index(db)
        sec_service = SectionService()
        ret_service = HybridRetrievalService(
            keyword_service=sec_service.keyword_service,
            semantic_service=sem_service,
            section_service=sec_service,
        )
        ans_service = AnswerService(section_service=sec_service, retrieval_service=ret_service)

        query = "Compare the personal data breach reporting duties in the DPDP Act, 2023 and the DPDP Rules, 2025."
        hits = ret_service.retrieve(db, query, top_k=6, auto_detect_document=True)
        # Document boundary check: only DPDP Act and DPDP Rules returned; IT Act excluded
        assert hits
        assert {h.document_id for h in hits}.issubset({dpdp_act.id, dpdp_rules.id})
        assert it_noise.document_id not in {h.document_id for h in hits}

        # Relevance check: Section 8 and Rule 7 cited; off-topic Section 10 (no breach text) pruned
        res = ans_service.answer_question(db, query, persist=False)
        assert res.answered is True
        cited_sec_ids = {c.section_id for c in res.citations}
        assert {sec8.id, rule7.id}.issubset(cited_sec_ids)
        assert sec10_sdf.id not in cited_sec_ids

        # Citation-to-text grounding check: every claim's supporting passage exists inside its stored section text
        for claim in res.claims:
            stored = sec_service.get_section_by_id(db, claim.section_id)
            assert stored is not None
            assert claim.document_id == stored.document_id
            snippet = claim.supporting_passage.rstrip(".").strip()
            assert snippet and _norm_ws(snippet) in _norm_ws(stored.full_text)

        # Missing external legislation returns [] from HybridRetrievalService too
        assert ret_service.retrieve(db, "What does the Digital India Act, 2026 prescribe?", auto_detect_document=True) == []
    engine.dispose()


def test_real_corpus_preserved_workflows_citations_and_refusals() -> None:
    """Section 4 & 5: Verify real Day 4 SQLite + FAISS corpus preserves all core lookups, warnings, and refusals."""
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        ans_service = AnswerService()
        sec_service = ans_service.section_service

        # Verify corpus integrity (13 documents, 206 sections)
        assert db.query(Document).count() == 13
        assert db.query(Section).count() == 206

        # 1. IT Act Section 43 + historical warning + claim text verification
        r43 = ans_service.answer_question(db, "What does Section 43 of the Information Technology Act, 2000 deal with?", persist=False)
        assert r43.answered is True
        assert r43.citations[0].section_id == 43
        assert any("Historical Version Warning" in w for w in r43.warnings)

        # 2. DPDP Act Section 6 + Section 9
        r6 = ans_service.answer_question(db, "What is consent under Section 6 of the DPDP Act, 2023?", persist=False)
        assert r6.answered is True and r6.citations[0].section_number == "6" and r6.citations[0].document_id == 2
        r9 = ans_service.answer_question(db, "How must personal data of children be protected under the DPDP Act, 2023?", persist=False)
        assert r9.answered is True and r9.citations[0].section_number == "9" and r9.citations[0].document_id == 2

        # 3. IT Rules Rule 3A + Section 79 & Rules 3 and 7 cross-doc
        r3a = ans_service.answer_question(db, "Where can a user appeal a social media grievance decision under IT Rules?", persist=False)
        assert r3a.answered is True and r3a.citations[0].section_number == "3A" and r3a.citations[0].document_id == 3

        r_cross_it = ans_service.answer_question(
            db,
            "How do Section 79 of the IT Act and Rules 3 and 7 of the IT Rules regulate intermediary safe harbour and due diligence?",
            persist=False,
        )
        assert r_cross_it.answered is True
        assert {(c.document_id, c.section_number) for c in r_cross_it.citations} >= {(1, "79"), (3, "3"), (3, "7")}

        # 4. DPDP Rules Rule 6 & Rule 7 + QA-26 breach comparison
        r_safe = ans_service.answer_question(db, "What safeguards are required to protect personal data and prevent a personal data breach?", persist=False)
        assert r_safe.answered is True and r_safe.citations[0].section_number == "6" and r_safe.citations[0].document_id == 4

        r_breach = ans_service.answer_question(db, "Within how many hours must a personal data breach be reported to the Board?", persist=False)
        assert r_breach.answered is True and r_breach.citations[0].section_number == "7" and r_breach.citations[0].document_id == 4

        r_qa26 = ans_service.answer_question(
            db,
            "Compare the personal data breach reporting duties in the DPDP Act, 2023 and the DPDP Rules, 2025.",
            persist=False,
        )
        assert r_qa26.answered is True
        qa26_pairs = {(c.document_id, c.section_number) for c in r_qa26.citations}
        assert {(2, "8"), (4, "7")}.issubset(qa26_pairs)
        assert (2, "The Schedule") not in qa26_pairs
        assert (2, "10") not in qa26_pairs
        assert "Statutory duties under the Act vs. operational requirements under the Rules" in r_qa26.summary_text

        # Verify citation-to-text grounding on every returned answer above
        for res in (r43, r6, r9, r3a, r_cross_it, r_safe, r_breach, r_qa26):
            for claim in res.claims:
                stored = sec_service.get_section_by_id(db, claim.section_id)
                assert stored is not None
                assert claim.document_id == stored.document_id
                assert claim.viewer_url == f"/documents/{stored.document_id}#section-{stored.id}"
                snippet = claim.supporting_passage.rstrip(".").strip()
                assert snippet and _norm_ws(snippet) in _norm_ws(stored.full_text)

        # 5. Unsupported / unrelated topic refusals
        r_sebi = ans_service.answer_question(db, "What capital adequacy requirements does SEBI impose on mutual funds?", persist=False)
        assert r_sebi.answered is False and r_sebi.status == "out_of_scope" and r_sebi.citations == []

        r_dia = ans_service.answer_question(db, "What does the Digital India Act, 2026 prescribe for intermediaries?", persist=False)
        assert r_dia.answered is False and r_dia.status == "not_found" and r_dia.citations == []

        r_crypto = ans_service.answer_question(db, "What is the licensing fee for cryptocurrency mining in India?", persist=False)
        assert r_crypto.answered is False and r_crypto.citations == [] and len(r_crypto.closest_sections) <= 3
    finally:
        db.close()


def test_ui_modal_css_library_navigation_and_reload_persistence(tmp_path: Path, monkeypatch) -> None:
    """BUG-01, BUG-04, BUG-08, Section 4 & 5: Verify delete modal CSS, library routes, PRG reload, and restart persistence."""
    css_text = (PROJECT_ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert ".modal-content" in css_text and "background-color: #ffffff !important;" in css_text
    assert ".modal-backdrop.show" in css_text and "opacity: 0.55 !important;" in css_text
    assert "::picker-icon" in css_text

    from tests.test_library_and_matters import _configure_isolated_app, _seed_corpus

    db_path = tmp_path / "stage1_ui.db"
    engine1, factory1 = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    ids = _seed_corpus(factory1)
    try:
        client1 = TestClient(main_module.app)
        csrf1 = authenticate_test_client(client1, factory1)
        # Create matter via form redirect
        create = client1.post(
            "/matters",
            data={"name": "Stage 1 Reload Check", "description": "Reload + pin/unpin test.", "csrf_token": csrf1},
            follow_redirects=False,
        )
        assert create.status_code == 303
        loc = create.headers["location"]
        tid = int(loc.rsplit("/", 1)[-1])

        detail = client1.get(loc)
        assert detail.status_code == 200
        sub_id = re.search(r'name="submission_id"\s+value="([^"]+)"', detail.text).group(1)

        # Ask once via form -> 303 PRG redirect
        ask = client1.post(
            f"/matters/{tid}/ask",
            data={"question": "What does Section 43 of the Information Technology Act, 2000 address?", "submission_id": sub_id, "csrf_token": csrf1},
            follow_redirects=False,
        )
        assert ask.status_code == 303
        assert client1.post(f"/api/threads/{tid}/pins", json={"section_id": ids["sec43_id"]}).status_code == 201
        assert client1.get(f"/matters/{tid}").status_code == 200
        assert client1.delete(f"/api/threads/{tid}/pins/{ids['sec43_id']}").status_code == 200
        assert client1.post(f"/api/threads/{tid}/pins", json={"section_id": ids["sec43_id"]}).status_code == 201
        assert client1.get(f"/matters/{tid}/note").status_code == 200
        assert client1.get(f"/documents/{ids['it_act_id']}").status_code == 200
    finally:
        main_module.app.dependency_overrides.clear()
        engine1.dispose()

    # Reopen on fresh engine to verify persistence after reload/restart
    engine2, factory2 = _configure_isolated_app(tmp_path, db_path, monkeypatch)
    try:
        client2 = TestClient(main_module.app)
        authenticate_test_client(client2, factory2)
        snap = client2.get(f"/api/threads/{tid}").json()
        assert snap["answer_count"] == 1
        assert snap["pinned_count"] == 1
        assert snap["answers"][0]["citations"][0]["section_id"] == ids["sec43_id"]
    finally:
        main_module.app.dependency_overrides.clear()
        engine2.dispose()
