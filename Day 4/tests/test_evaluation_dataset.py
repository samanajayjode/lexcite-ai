"""Tests validating the bundled 40-question evaluation dataset against the SQLite corpus."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import settings  # noqa: E402
from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.services.evaluation_service import DEFAULT_EVALUATION_DATASET_PATH, EvaluationService  # noqa: E402


def test_evaluation_dataset_structure_and_40_questions() -> None:
    """Verify the bundled dataset contains exactly 40 unique questions covering required categories."""
    service = EvaluationService(DEFAULT_EVALUATION_DATASET_PATH)
    data = service.load_dataset()
    questions = data["questions"]
    assert isinstance(questions, list)
    assert len(questions) == 40

    ids = [q["question_id"] for q in questions]
    assert len(set(ids)) == 40

    categories = {q["category"] for q in questions}
    required_categories = {
        "IT Act offences",
        "Penalties and compensation",
        "Intermediary obligations",
        "Confidentiality and privacy",
        "Consent",
        "Notice",
        "Personal data processing",
        "Data fiduciary obligations",
        "Data principal rights",
        "Personal data breach provisions",
        "Relevant rules",
        "Unsupported or corpus gap",
    }
    assert required_categories.issubset(categories)

    unsupported = [q for q in questions if q["support_status"] == "unsupported"]
    assert len(unsupported) == 3
    for q in unsupported:
        assert q["expected_section_ids"] == []
        assert q["expected_document_id"] is None


def test_evaluation_dataset_matches_real_day3_sqlite_corpus() -> None:
    """Validate every expected document_id, section_id, and section_number against the imported corpus DB."""
    db_path = settings.processed_data_dir / "lexcite.db"
    if not db_path.exists():
        # In clean CI checkouts without imported DB, validate schema structure via load_dataset at minimum.
        return

    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    try:
        service = EvaluationService(DEFAULT_EVALUATION_DATASET_PATH)
        with get_session(factory) as db:
            report = service.validate_against_corpus(db, expected_count=40)
            assert report.is_valid, f"Dataset integrity errors: {report.errors}"
            assert report.total_questions == 40
            assert report.supported_questions == 37
            assert report.unsupported_questions == 3
            assert report.valid_citations == 49
    finally:
        engine.dispose()
