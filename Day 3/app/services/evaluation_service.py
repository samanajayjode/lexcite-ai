"""Evaluation dataset loader and corpus integrity validator."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Section


DEFAULT_EVALUATION_DATASET_PATH = settings.base_dir / "data" / "evaluation" / "evaluation_dataset.json"


@dataclass(frozen=True)
class EvaluationValidationReport:
    """Integrity validation summary for the bundled evaluation dataset."""

    total_questions: int
    supported_questions: int
    unsupported_questions: int
    valid_citations: int
    errors: list[str]

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


class EvaluationService:
    """Loads the 40-question evaluation benchmark and validates all expected corpus links."""

    def __init__(self, dataset_path: Path | None = None) -> None:
        self.dataset_path = dataset_path or DEFAULT_EVALUATION_DATASET_PATH

    def load_dataset(self) -> dict[str, object]:
        """Read the bundled JSON evaluation dataset from disk."""
        raw = self.dataset_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or "questions" not in data:
            raise ValueError("Evaluation dataset JSON must contain a top-level 'questions' list.")
        return data

    def validate_against_corpus(self, db: Session, expected_count: int = 40) -> EvaluationValidationReport:
        """Verify structural completeness and every expected section/document link against SQLite."""
        data = self.load_dataset()
        questions = data.get("questions", [])
        errors: list[str] = []

        if not isinstance(questions, list):
            return EvaluationValidationReport(0, 0, 0, 0, ["'questions' must be a list."])

        if len(questions) != expected_count:
            errors.append(f"Expected exactly {expected_count} evaluation questions, found {len(questions)}.")

        all_sections = list(
            db.scalars(select(Section).options(joinedload(Section.document))).all()
        )
        sec_by_id = {sec.id: sec for sec in all_sections}

        seen_ids: set[str] = set()
        supported_count = 0
        unsupported_count = 0
        valid_citations = 0

        required_fields = {
            "question_id",
            "category",
            "question",
            "support_status",
            "expected_document",
            "expected_document_id",
            "expected_section_ids",
            "expected_section_numbers",
            "relevance_explanation",
        }

        for idx, item in enumerate(questions, start=1):
            if not isinstance(item, dict):
                errors.append(f"Question entry #{idx} is not a JSON object.")
                continue

            missing = sorted(required_fields - set(item.keys()))
            if missing:
                errors.append(f"Entry #{idx} missing required keys: {', '.join(missing)}")
                continue

            qid = str(item["question_id"]).strip()
            if not qid:
                errors.append(f"Entry #{idx} has empty question_id.")
            elif qid in seen_ids:
                errors.append(f"Duplicate question_id '{qid}'.")
            seen_ids.add(qid)

            if not str(item["question"]).strip():
                errors.append(f"{qid}: question text cannot be empty.")
            if not str(item["relevance_explanation"]).strip():
                errors.append(f"{qid}: relevance_explanation cannot be empty.")

            status = item["support_status"]
            if status not in {"supported", "unsupported"}:
                errors.append(f"{qid}: invalid support_status '{status}'.")
                continue

            sec_ids = item["expected_section_ids"]
            sec_nums = item["expected_section_numbers"]
            if not isinstance(sec_ids, list) or not isinstance(sec_nums, list):
                errors.append(f"{qid}: expected_section_ids and expected_section_numbers must be lists.")
                continue

            if status == "unsupported":
                unsupported_count += 1
                if sec_ids or sec_nums or item["expected_document_id"] is not None:
                    errors.append(f"{qid}: unsupported questions must have empty expected sections and null expected_document_id.")
                continue

            supported_count += 1
            if not sec_ids or len(sec_ids) != len(sec_nums):
                errors.append(f"{qid}: supported question must provide matching non-empty expected_section_ids and expected_section_numbers.")
                continue

            expected_doc_id = item["expected_document_id"]
            expected_doc_title = item["expected_document"]
            for sid, snum in zip(sec_ids, sec_nums):
                sec = sec_by_id.get(sid)
                if sec is None or sec.document is None:
                    errors.append(f"{qid}: expected section_id={sid} does not exist in database.")
                    continue
                if expected_doc_id is not None and sec.document_id != expected_doc_id:
                    errors.append(
                        f"{qid}: section_id={sid} belongs to document_id={sec.document_id}, not {expected_doc_id}."
                    )
                    continue
                if expected_doc_title and sec.document.title != expected_doc_title:
                    errors.append(
                        f"{qid}: section_id={sid} belongs to '{sec.document.title}', not '{expected_doc_title}'."
                    )
                    continue
                if sec.section_number.lower() != str(snum).strip().lower():
                    errors.append(
                        f"{qid}: section_id={sid} has section_number '{sec.section_number}', not '{snum}'."
                    )
                    continue
                valid_citations += 1

        return EvaluationValidationReport(
            total_questions=len(questions),
            supported_questions=supported_count,
            unsupported_questions=unsupported_count,
            valid_citations=valid_citations,
            errors=errors,
        )
