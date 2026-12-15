"""Tests for Stage 6 grounded answers, citation verification, and honest closest-section refusal."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_db, get_session, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from app.services.citation_service import CitationService  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.retrieval_service import HybridRetrievalService  # noqa: E402
from app.services.section_service import SectionService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService, normalize_vectors  # noqa: E402


class _GroundedTestEncoder:
    """Offline deterministic encoder separating supported statutory concepts from out-of-domain text."""

    _AXES = [
        ("computer", "damage", "owner", "permission", "compensation", "virus", "cyber"),
        ("safeguard", "security", "encryption", "obfuscation", "masking", "breach", "personal"),
        ("consent", "free", "specific", "informed", "unconditional", "withdraw", "principal"),
        ("child", "verifiable", "parent", "tracking", "behavioural"),
        ("grievance", "appeal", "appellate", "committee", "intermediary", "moderation"),
    ]

    def encode(
        self,
        sentences: list[str],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = False,
    ) -> np.ndarray:
        rows: list[list[float]] = []
        for text in sentences:
            lower = text.lower()
            # Keep last neutral channel small so orthogonal unrelated text stays near cosine ~0.35
            vec = [0.0] * len(self._AXES) + [1.0]
            for idx, keywords in enumerate(self._AXES):
                hits = sum(1 for kw in keywords if kw in lower)
                vec[idx] = float(hits) * 2.5
            rows.append(vec)
        arr = np.asarray(rows, dtype=np.float32)
        return normalize_vectors(arr) if normalize_embeddings else arr


def _seed_corpus(tmp_path: Path, populate: bool = True) -> sessionmaker:
    db_path = tmp_path / "test_grounded.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    if not populate:
        return factory

    with get_session(factory) as db:
        it_act = Document(
            title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
            document_type="Act",
            source_url="https://www.meity.gov.in/static/uploads/2024/02/itbill2000.pdf",
            authority="MeitY",
            publication_date="2000-06-09",
            version="Original enactment 2000; NOT current consolidated law",
            file_path="data/raw/it_act_2000.pdf",
            checksum="1" * 64,
            processing_status="completed",
        )
        dpdp_act = Document(
            title="Digital Personal Data Protection Act, 2023",
            document_type="Act",
            source_url="https://www.meity.gov.in/dpdp-act",
            authority="MeitY",
            publication_date="2023-08-11",
            version="Act No. 22 of 2023; phased commencement via G.S.R. 843(E)",
            file_path="data/raw/dpdp_act_2023.pdf",
            checksum="2" * 64,
            processing_status="completed",
        )
        it_rules = Document(
            title="Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
            document_type="Rules",
            source_url="https://www.meity.gov.in/it-rules",
            authority="MeitY",
            publication_date="2021-02-25",
            version="Updated 10.02.2026 incorporating G.S.R. 148(E)",
            file_path="data/raw/it_rules_2021.pdf",
            checksum="3" * 64,
            processing_status="completed",
        )
        dpdp_rules = Document(
            title="Digital Personal Data Protection Rules, 2025",
            document_type="Rules",
            source_url="https://www.meity.gov.in/dpdp-rules",
            authority="MeitY",
            publication_date="2025-11-13",
            version="G.S.R. 846(E)",
            file_path="data/raw/dpdp_rules_2025.pdf",
            checksum="4" * 64,
            processing_status="completed",
        )
        db.add_all([it_act, dpdp_act, it_rules, dpdp_rules])
        db.flush()

        sections = [
            Section(
                document_id=it_act.id,
                section_number="43",
                heading="Penalty for damage to computer, computer system, etc",
                full_text=(
                    "43. Penalty for damage to computer, computer system, etc.\n"
                    "If any person without permission of the owner or any other person who is incharge of a "
                    "computer, computer system or computer network,—\n"
                    "(a) accesses or secures access to such computer, computer system or computer network;\n"
                    "(b) introduces or causes to be introduced any computer contaminant or computer virus;\n"
                    "he shall be liable to pay damages by way of compensation not exceeding one crore rupees "
                    "to the person so affected."
                ),
                page_number=15,
                source_location="PDF pp. 15-16",
            ),
            Section(
                document_id=dpdp_act.id,
                section_number="6",
                heading="Consent",
                full_text=(
                    "6. Consent.\n"
                    "(1) The consent given by the Data Principal shall be free, specific, informed, "
                    "unconditional and unambiguous with a clear affirmative action.\n"
                    "(4) Where consent given by the Data Principal is the basis of processing of personal data, "
                    "such Data Principal shall have the right to withdraw her consent at any time."
                ),
                page_number=5,
                source_location="PDF p. 5",
            ),
            Section(
                document_id=dpdp_act.id,
                section_number="9",
                heading="Processing of personal data of children",
                full_text=(
                    "9. Processing of personal data of children.\n"
                    "(1) The Data Fiduciary shall, before processing any personal data of a child, obtain "
                    "verifiable consent of the parent of such child.\n"
                    "(3) A Data Fiduciary shall not undertake tracking or behavioural monitoring of children."
                ),
                page_number=8,
                source_location="PDF p. 8",
            ),
            Section(
                document_id=it_rules.id,
                section_number="3A",
                heading="Appeal to Grievance Appellate Committee(s)",
                full_text=(
                    "3A. Appeal to Grievance Appellate Committee(s).\n"
                    "(3) Any person aggrieved by a decision of the Grievance Officer may prefer an appeal to the "
                    "Grievance Appellate Committee within a period of thirty days from the date of receipt of "
                    "communication from the Grievance Officer."
                ),
                page_number=13,
                source_location="PDF pp. 13-14",
            ),
            Section(
                document_id=dpdp_rules.id,
                section_number="6",
                heading="Reasonable security safeguards",
                full_text=(
                    "6. Reasonable security safeguards.\n"
                    "(1) A Data Fiduciary shall protect personal data in its possession or under its control by "
                    "taking reasonable security safeguards to prevent personal data breach, including encryption, "
                    "obfuscation, masking or use of virtual tokens mapped to that personal data."
                ),
                page_number=24,
                source_location="PDF pp. 24-25",
            ),
            # Intentionally blank text section to test missing-text guard in citation/answer checks
            Section(
                document_id=it_rules.id,
                section_number="99",
                heading="Empty placeholder rule",
                full_text="   ",
                page_number=30,
                source_location="PDF p. 30",
            ),
        ]
        db.add_all(sections)
        db.flush()

        for sec in sections:
            if sec.full_text.strip():
                db.add(
                    Chunk(
                        section_id=sec.id,
                        chunk_index=0,
                        content=sec.full_text,
                        token_count=len(sec.full_text.split()),
                    )
                )
        db.flush()

    return factory


def _build_answer_service(tmp_path: Path, factory: sessionmaker, build_indexes: bool = True) -> AnswerService:
    kw_service = KeywordSearchService()
    sem_service = SemanticSearchService(
        index_path=tmp_path / "chunks.faiss",
        meta_path=tmp_path / "chunks_meta.json",
        encoder=_GroundedTestEncoder(),
    )
    if build_indexes:
        with get_session(factory) as db:
            kw_service.build_fts_index(db)
            sem_service.build_faiss_index(db)

    sec_service = SectionService(keyword_service=kw_service)
    retrieval_service = HybridRetrievalService(
        keyword_service=kw_service,
        semantic_service=sem_service,
        section_service=sec_service,
    )
    return AnswerService(
        section_service=sec_service,
        citation_service=CitationService(),
        retrieval_service=retrieval_service,
    )


def test_conversational_section_43_and_warnings(tmp_path: Path) -> None:
    """Test #1, #4, #11, #13: conversational Section 43 lookup, verified citation, and historical warning."""
    factory = _seed_corpus(tmp_path)
    service = _build_answer_service(tmp_path, factory)

    with get_session(factory) as db:
        res = service.answer_question(db, "What does Section 43 of the Information Technology Act cover?")
        assert res.answered is True
        assert res.status == "answered"
        assert len(res.citations) == 1
        assert res.citations[0].section_number == "43"
        assert res.citations[0].verified is True
        assert res.citations[0].viewer_url == f"/documents/{res.citations[0].document_id}#section-{res.citations[0].section_id}"
        assert "without permission of the owner" in res.summary_text
        assert len(res.claims) == 1
        assert res.claims[0].supporting_passage
        assert any("Historical Version Warning" in w and "2008 Amendment Act PDF" in w for w in res.warnings)
        assert res.closest_sections == []


def test_natural_language_hybrid_retrieval_and_warnings(tmp_path: Path) -> None:
    """Test #2, #3, #11: topical questions route through hybrid retrieval with passage attribution & warnings."""
    factory = _seed_corpus(tmp_path)
    service = _build_answer_service(tmp_path, factory)

    with get_session(factory) as db:
        # DPDP Rules Rule 6
        safeguards = service.answer_question(db, "What safeguards are required to prevent a personal data breach?")
        assert safeguards.answered is True
        assert safeguards.status == "answered"
        assert safeguards.citations[0].section_number == "6"
        assert "Digital Personal Data Protection Rules, 2025" in safeguards.citations[0].document_title
        assert any("Commencement Warning (Rule 1(4))" in w for w in safeguards.warnings)
        assert any("encryption" in c.supporting_passage.lower() for c in safeguards.claims)

        # DPDP Act Section 6 consent (explicit section + matching topic word + phased warning)
        consent = service.answer_question(db, "What is consent under Section 6 of the DPDP Act?")
        assert consent.answered is True
        assert consent.citations[0].section_number == "6"
        assert any("Phased Commencement Warning (G.S.R. 843(E))" in w for w in consent.warnings)

        # IT Rules Rule 3A appeal (consolidated + G.S.R. 148(E) version note)
        appeal = service.answer_question(db, "Where can a user appeal a social media moderation decision?")
        assert appeal.answered is True
        assert appeal.citations[0].section_number == "3A"
        assert any("G.S.R. 148(E)" in w for w in appeal.warnings)


def test_unsupported_questions_refuse_and_show_closest_sections(tmp_path: Path) -> None:
    """Test #6, #7: unsupported topical and off-topic section questions refuse with <=3 closest sections."""
    factory = _seed_corpus(tmp_path)
    service = _build_answer_service(tmp_path, factory)

    with get_session(factory) as db:
        # Unsupported topic even if document is named
        gst_res = service.answer_question(
            db,
            "What is the GST tax rate on cloud computing services under the IT Act?",
        )
        assert gst_res.answered is False
        assert gst_res.status == "insufficient_evidence"
        assert gst_res.citations == []
        assert 0 < len(gst_res.closest_sections) <= 3
        assert all(c.verified and c.viewer_url.startswith("/documents/") for c in gst_res.closest_sections)

        # Valid section + completely unsupported claim ("Section 43 ... cryptocurrency")
        sec_unrelated = service.answer_question(
            db,
            "What does Section 43 of the Information Technology Act say about cryptocurrency?",
        )
        assert sec_unrelated.answered is False
        assert sec_unrelated.status == "insufficient_evidence"
        assert sec_unrelated.citations == []
        assert len(sec_unrelated.closest_sections) == 1
        assert sec_unrelated.closest_sections[0].section_number == "43"


def test_nonexistent_section_and_empty_corpus_refusals(tmp_path: Path) -> None:
    """Test #5, #8: nonexistent section refusal & empty corpus refusal."""
    empty_factory = _seed_corpus(tmp_path / "empty", populate=False)
    empty_service = _build_answer_service(tmp_path / "empty", empty_factory, build_indexes=False)

    with get_session(empty_factory) as db:
        empty_res = empty_service.answer_question(db, "What are reasonable security safeguards?")
        assert empty_res.answered is False
        assert empty_res.status == "empty_corpus"
        assert empty_res.citations == []
        assert empty_res.closest_sections == []

    factory = _seed_corpus(tmp_path / "populated", populate=True)
    service = _build_answer_service(tmp_path / "populated", factory)
    with get_session(factory) as db:
        missing = service.answer_question(db, "What does Section 43A of the IT Act, 2000 say?")
        assert missing.answered is False
        assert missing.status == "not_found"
        assert missing.citations == []
        assert len(missing.closest_sections) <= 3


def test_citation_guards_missing_text_mismatch_and_unretrieved(tmp_path: Path) -> None:
    """Test #5, #9, #10: blank supporting text, doc-section mismatch, and non-retrieved evidence are rejected."""
    factory = _seed_corpus(tmp_path)
    citation_service = CitationService()
    answer_service = _build_answer_service(tmp_path, factory)

    with get_session(factory) as db:
        # Missing supporting text (Rule 99 in IT Rules has whitespace-only full_text)
        blank_check = citation_service.validate_section(db, document_id=3, section_number="99")
        assert blank_check.valid is False
        assert "empty source text" in (blank_check.error or "")

        # Asking AnswerService explicitly for Rule 99 must refuse cleanly
        blank_ans = answer_service.answer_question(db, "What does Rule 99 of the IT Rules, 2021 provide?")
        assert blank_ans.answered is False
        assert blank_ans.citations == []

        # Incorrect document-section combination (Section 43 belongs to doc 1, not doc 2)
        mismatch = citation_service.validate_section(db, section_id=1, document_id=2, section_number="43")
        assert mismatch.valid is False
        assert "belongs to document_id=1" in (mismatch.error or "")

        # Nonexistent document_id
        missing_doc = citation_service.validate_section(db, document_id=9999, section_number="43")
        assert missing_doc.valid is False
        assert "does not exist" in (missing_doc.error or "")

        # Section exists in DB (section_id=1), but NOT in retrieved supporting evidence (allowed_section_ids={2})
        not_retrieved = citation_service.validate_section(
            db,
            section_id=1,
            document_id=1,
            section_number="43",
            allowed_section_ids={2},
        )
        assert not_retrieved.valid is False
        assert "retrieved supporting evidence" in (not_retrieved.error or "")


def test_grounded_api_and_ui_routes_with_closest_sections(tmp_path: Path) -> None:
    """Test #12: FastAPI /api/ask, /ask HTML, and /documents/{id} link resolution."""
    factory = _seed_corpus(tmp_path)
    grounded_service = _build_answer_service(tmp_path, factory)

    import app.main as main_module

    original_answer_service = main_module._answer_service

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    main_module._answer_service = grounded_service
    try:
        client = TestClient(app)

        # 1. Supported natural-language question via JSON API
        supported_json = client.post(
            "/api/ask",
            json={"question": "What safeguards are required to prevent a personal data breach?"},
        )
        assert supported_json.status_code == 200
        s_data = supported_json.json()
        assert s_data["answered"] is True
        assert s_data["status"] == "answered"
        assert s_data["citations"][0]["section_number"] == "6"
        assert len(s_data["claims"]) >= 1
        assert s_data["closest_sections"] == []

        # Verify the cited viewer link resolves and shows the target section text
        viewer_path = s_data["citations"][0]["viewer_url"].split("#", 1)[0]
        viewer_res = client.get(viewer_path)
        assert viewer_res.status_code == 200
        assert "Reasonable security safeguards" in viewer_res.text

        # 2. Unsupported question via HTML /ask + JSON /api/ask
        refusal_json = client.post(
            "/api/ask",
            json={"question": "Does the DPDP Act regulate cryptocurrency mining licenses?"},
        )
        assert refusal_json.status_code == 200
        r_data = refusal_json.json()
        assert r_data["answered"] is False
        assert r_data["status"] == "insufficient_evidence"
        assert r_data["citations"] == []
        assert 0 < len(r_data["closest_sections"]) <= 3

        refusal_html = client.post(
            "/ask",
            data={"question": "Does the DPDP Act regulate cryptocurrency mining licenses?"},
        )
        assert refusal_html.status_code == 200
        assert "Unable to Answer From Imported Corpus" in refusal_html.text
        assert "Closest Relevant Stored Sections" in refusal_html.text
        assert r_data["closest_sections"][0]["viewer_url"] in refusal_html.text

        # 3. Supported natural-language HTML separates explanation from verbatim quotes
        supported_html = client.post(
            "/ask",
            data={"question": "How must companies protect children personal data?"},
        )
        assert supported_html.status_code == 200
        assert "Explanatory Summary (Corpus-Grounded)" in supported_html.text
        assert "Supporting Passage Attribution" in supported_html.text
        assert "Exact Stored Source Text" in supported_html.text
    finally:
        main_module._answer_service = original_answer_service
        app.dependency_overrides.clear()


def test_safeguard_vs_breach_notification_ranking_and_pruning(tmp_path: Path) -> None:
    """Regression: Rule 6 leads safeguard queries, Rule 7 leads breach-reporting queries, and Section 27 is pruned."""
    factory = _seed_corpus(tmp_path)
    with get_session(factory) as db:
        dpdp_act_id = db.query(Document).filter(Document.title == "Digital Personal Data Protection Act, 2023").one().id
        dpdp_rules_id = db.query(Document).filter(Document.title == "Digital Personal Data Protection Rules, 2025").one().id

        rule7 = Section(
            document_id=dpdp_rules_id,
            section_number="7",
            heading="Intimation of personal data breach",
            full_text=(
                "7. Intimation of personal data breach.—(1) On becoming aware of any personal data breach, "
                "the Data Fiduciary shall intimate to each affected Data Principal without delay, including "
                "remedial measures taken to prevent recurrence and protect her interests."
            ),
            page_number=26,
            source_location="PDF p. 26",
        )
        sec27 = Section(
            document_id=dpdp_act_id,
            section_number="27",
            heading="Powers and functions of Board",
            full_text=(
                "27. (1) The Board shall exercise and perform the following powers and functions, namely:— "
                "on receipt of an intimation of personal data breach, direct urgent remedial measures and inquire "
                "into such personal data breach and impose penalty."
            ),
            page_number=18,
            source_location="PDF pp. 18-19",
        )
        db.add_all([rule7, sec27])
        db.flush()
        db.add_all(
            [
                Chunk(section_id=rule7.id, chunk_index=0, content=rule7.full_text, token_count=34),
                Chunk(section_id=sec27.id, chunk_index=0, content=sec27.full_text, token_count=34),
            ]
        )
        db.flush()

    class _SafeguardBreachEncoder:
        """Simulated encoder where Rule 7 slightly edges Rule 6 semantically on breach wording."""

        def encode(
            self,
            sentences: list[str],
            batch_size: int = 32,
            show_progress_bar: bool = False,
            convert_to_numpy: bool = True,
            normalize_embeddings: bool = False,
        ) -> np.ndarray:
            rows: list[list[float]] = []
            for text in sentences:
                lower = text.lower()
                # Axes: [breach/personal/data, safeguard/security, intimation/reported, board/powers, neutral]
                breach = sum(1 for k in ("personal", "data", "breach", "prevent", "protect") if k in lower) * 1.4
                safeguard = sum(1 for k in ("safeguard", "security", "encryption", "masking") if k in lower) * 1.5
                intimate = sum(1 for k in ("intimation", "intimate", "reported", "notify", "occurrence") if k in lower) * 2.2
                board = sum(1 for k in ("board", "powers", "functions", "inquire") if k in lower) * 2.0
                # Simulate short-chunk boost for Rule 7 vs longer Rule 6
                if "remedial measures taken to prevent recurrence" in lower:
                    breach += 1.6
                    safeguard += 1.2
                rows.append([breach, safeguard, intimate, board, 0.8])
            arr = np.asarray(rows, dtype=np.float32)
            return normalize_vectors(arr) if normalize_embeddings else arr

    kw_service = KeywordSearchService()
    sem_service = SemanticSearchService(
        index_path=tmp_path / "reg.faiss",
        meta_path=tmp_path / "reg_meta.json",
        encoder=_SafeguardBreachEncoder(),
    )
    with get_session(factory) as db:
        kw_service.build_fts_index(db)
        sem_service.build_faiss_index(db)

    sec_service = SectionService(keyword_service=kw_service)
    service = AnswerService(
        section_service=sec_service,
        citation_service=CitationService(),
        retrieval_service=HybridRetrievalService(
            keyword_service=kw_service,
            semantic_service=sem_service,
            section_service=sec_service,
        ),
    )

    with get_session(factory) as db:
        # 1. Safeguard-related query -> Rule 6 must rank primary (#1); Rule 7 is secondary; Sec 27 excluded
        sg_res = service.answer_question(
            db,
            "What safeguards are required to protect personal data and prevent a personal data breach?",
        )
        assert sg_res.answered is True
        assert sg_res.citations[0].section_number == "6"
        assert "Reasonable security safeguards" in sg_res.citations[0].heading
        cited_nums = [c.section_number for c in sg_res.citations]
        assert "7" in cited_nums[1:]
        assert "27" not in cited_nums
        assert any("Commencement Warning (Rule 1(4))" in w for w in sg_res.warnings)

        # 2. Breach-notification query -> Rule 7 must rank primary (#1)
        bn_res = service.answer_question(
            db,
            "How and when must a personal data breach be intimated or reported?",
        )
        assert bn_res.answered is True
        assert bn_res.citations[0].section_number == "7"
        assert "Intimation of personal data breach" in bn_res.citations[0].heading


def test_social_media_appeal_children_and_pruning_regression(tmp_path: Path) -> None:
    """Regression: Rule 3A leads grievance appeal queries, Rule 4 is secondary, Rule 12 excluded, Section 9 leads child queries."""
    factory = _seed_corpus(tmp_path)
    with get_session(factory) as db:
        it_rules_id = (
            db.query(Document)
            .filter(Document.document_type == "Rules", Document.title.ilike("%intermediary guidelines%"))
            .one()
            .id
        )
        rule3a_obj = db.query(Section).filter(Section.document_id == it_rules_id, Section.section_number == "3A").one()
        rule3a_obj.full_text = (
            "3A. Appeal to Grievance Appellate Committee(s).—(1) Grievance Appellate Committee for appeal "
            "under Digital Media Ethics Code Rules.\n"
            "(3) Any person aggrieved by a decision of Grievance Officer of an intermediary may prefer an appeal against such "
            "grievance decision to the Grievance Appellate Committee, which shall decide every appeal digitally."
        )
        db.query(Chunk).filter(Chunk.section_id == rule3a_obj.id).update({"content": rule3a_obj.full_text})

        rule3 = Section(
            document_id=it_rules_id,
            section_number="3",
            heading="Due diligence by an intermediary",
            full_text=(
                "3. Due diligence by an intermediary.—An intermediary, including a social media intermediary, "
                "shall observe due diligence, publish rules, and display contact details for user complaints."
            ),
            page_number=5,
            source_location="PDF pp. 5-12",
        )
        rule4 = Section(
            document_id=it_rules_id,
            section_number="4",
            heading="Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary]",
            full_text=(
                "4. Additional due diligence to be observed by significant social media intermediary.—"
                "Appoint Chief Compliance Officer and nodal contact person. A significant social media intermediary "
                "shall observe additional due diligence, enable grievance redressal for user complaints, and notify the decision."
            ),
            page_number=14,
            source_location="PDF pp. 14-18",
        )
        rule10 = Section(
            document_id=it_rules_id,
            section_number="10",
            heading="Furnishing and processing of grievance",
            full_text=(
                "10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding content "
                "published by a publisher in relation to the Code of Ethics may furnish his grievance.\n"
                "(3)(c) Where the complainant is not satisfied with the decision of the publisher, it may prefer "
                "to appeal to the self-regulating body within fifteen days of receiving such a decision."
            ),
            page_number=23,
            source_location="PDF p. 23",
        )
        rule12 = Section(
            document_id=it_rules_id,
            section_number="12",
            heading="Self",
            full_text=(
                "12. Self-regulating body.—A self-regulating body of digital media publishers may hear "
                "an appeal against a publisher grievance decision regarding news media."
            ),
            page_number=21,
            source_location="PDF pp. 21-22",
        )
        dpdp_act_id = (
            db.query(Document)
            .filter(Document.document_type == "Act", Document.title.ilike("%data protection act%"))
            .one()
            .id
        )
        sec29 = Section(
            document_id=dpdp_act_id,
            section_number="29",
            heading="Appeal to Appellate Tribunal",
            full_text=(
                "29. (1) Any person aggrieved by an order or direction made by the Board under this Act may "
                "prefer an appeal before the Appellate Tribunal within sixty days from the date of decision."
            ),
            page_number=19,
            source_location="PDF p. 19",
        )
        db.add_all([rule3, rule4, rule10, rule12, sec29])
        db.flush()
        db.add_all(
            [
                Chunk(section_id=rule3.id, chunk_index=0, content=rule3.full_text, token_count=22),
                Chunk(section_id=rule4.id, chunk_index=0, content=rule4.full_text, token_count=46),
                Chunk(section_id=rule10.id, chunk_index=0, content=rule10.full_text, token_count=48),
                Chunk(section_id=rule12.id, chunk_index=0, content=rule12.full_text, token_count=26),
                Chunk(section_id=sec29.id, chunk_index=0, content=sec29.full_text, token_count=32),
            ]
        )
        db.flush()

    class _AppealChildEncoder:
        """Deterministic offline encoder reflecting real-corpus Rule 3A > Rule 4 > Rule 10 > Rule 12 separation."""

        def encode(
            self,
            sentences: list[str],
            batch_size: int = 32,
            show_progress_bar: bool = False,
            convert_to_numpy: bool = True,
            normalize_embeddings: bool = False,
        ) -> np.ndarray:
            rows: list[list[float]] = []
            for text in sentences:
                lower = text.lower()
                appeal_gac = (
                    sum(1 for k in ("appeal", "appellate", "committee", "grievance", "decision", "time", "limit", "process") if k in lower)
                    * 2.2
                )
                social_dd = sum(1 for k in ("social", "media", "intermediary", "user", "complaints", "redressal") if k in lower) * 0.4
                due_diligence = 1.1 if ("chief compliance officer" in lower or "observe due diligence" in lower) else 0.0
                additional_sig = sum(1 for k in ("additional", "significant") if k in lower) * 0.8
                child = sum(1 for k in ("child", "children", "verifiable", "parent", "tracking") if k in lower) * 2.5
                publisher = 3.5 if ("publisher" in lower and ("code of ethics" in lower or "self-regulating" in lower)) else 0.0
                if "self-regulating body" in lower and "furnishing" not in lower:
                    publisher += 3.0
                if "grievance appellate committee" in lower:
                    appeal_gac += 2.5
                board_tribunal = 3.5 if "before the appellate tribunal" in lower else 0.0
                rows.append([appeal_gac, social_dd, due_diligence, additional_sig, child, publisher, board_tribunal, 0.8])
            arr = np.asarray(rows, dtype=np.float32)
            return normalize_vectors(arr) if normalize_embeddings else arr

    kw_service = KeywordSearchService()
    sem_service = SemanticSearchService(
        index_path=tmp_path / "appeal.faiss",
        meta_path=tmp_path / "appeal_meta.json",
        encoder=_AppealChildEncoder(),
    )
    with get_session(factory) as db:
        kw_service.build_fts_index(db)
        sem_service.build_faiss_index(db)

    sec_service = SectionService(keyword_service=kw_service)
    service = AnswerService(
        section_service=sec_service,
        citation_service=CitationService(),
        retrieval_service=HybridRetrievalService(
            keyword_service=kw_service,
            semantic_service=sem_service,
            section_service=sec_service,
        ),
    )

    with get_session(factory) as db:
        # 1. Social media grievance appeal -> Rule 3A primary (#1), Rule 4 secondary, Rule 10 & Rule 12 excluded
        appeal_res = service.answer_question(db, "Where can a user appeal a social media grievance decision?")
        assert appeal_res.answered is True
        assert appeal_res.citations[0].section_number == "3A"
        assert "Appeal to Grievance Appellate Committee" in appeal_res.citations[0].heading
        cited_nums = [c.section_number for c in appeal_res.citations]
        assert "4" in cited_nums[1:]
        assert "10" not in cited_nums
        assert "12" not in cited_nums
        assert any("G.S.R. 148(E)" in w for w in appeal_res.warnings)

        # 1a. Time limit and process to appeal against a social media intermediary decision -> Rule 3A ranks #1
        appeal_time = service.answer_question(
            db,
            "What is the time limit and process to appeal against a social media intermediary decision?",
        )
        assert appeal_time.answered is True
        assert appeal_time.citations[0].section_number == "3A"

        # 1b. Generic intermediary appeal -> Rule 3A beats DPDP Act Section 29 (lacks intermediary context)
        intermediary_appeal = service.answer_question(
            db,
            "Where can someone file an appeal against an intermediary's decision?",
        )
        assert intermediary_appeal.answered is True
        assert intermediary_appeal.citations[0].section_number == "3A"

        # 1c. General intermediary due diligence -> Rule 4 ranks #1
        due_diligence_res = service.answer_question(
            db,
            "What additional due diligence must a significant social media intermediary observe?",
        )
        assert due_diligence_res.answered is True
        assert due_diligence_res.citations[0].section_number == "4"

        # 1d. Intermediary grievance handling -> intermediary Rules (4 or 3) lead, not publisher Rule 10
        grievance_res = service.answer_question(
            db,
            "How must an intermediary handle user complaints under its grievance redressal mechanism?",
        )
        assert grievance_res.answered is True
        assert grievance_res.citations[0].section_number in {"3", "4"}
        assert all(c.section_number != "10" for c in grievance_res.citations)

        # 1e. Explicit Part III publisher Code of Ethics appeal -> Rule 10 IS returned cleanly as #1
        pub_res = service.answer_question(db, "How does a complainant appeal a publisher's decision under the Code of Ethics?")
        assert pub_res.answered is True
        assert pub_res.citations[0].section_number == "10"

        # 2. Children's personal data -> Section 9 ranks primary (#1)
        child_res = service.answer_question(db, "How must companies handle and protect children's personal data?")
        assert child_res.answered is True
        assert child_res.citations[0].section_number == "9"
        assert "children" in child_res.citations[0].heading.lower()

        # 3. Unsupported query still refuses honestly
        unsupported = service.answer_question(db, "What is the aviation drone license fee under the IT Rules?")
        assert unsupported.answered is False
        assert unsupported.status == "insufficient_evidence"
        assert unsupported.citations == []
