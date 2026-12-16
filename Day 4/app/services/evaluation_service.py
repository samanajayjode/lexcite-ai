"""Evaluation dataset loader, corpus integrity validator, and live benchmark runner."""

from __future__ import annotations

import csv
import io
import json
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from app.config import settings
from app.database import SessionLocal, get_session
from app.models import EvaluationResult, EvaluationRun, Section
from app.services.answer_service import AnswerService


DEFAULT_EVALUATION_DATASET_PATH = settings.base_dir / "data" / "evaluation" / "evaluation_dataset.json"

_RUN_LOCK = threading.Lock()
_ACTIVE_RUN_ID: int | None = None


class EvaluationAlreadyRunningError(RuntimeError):
    """Raised when a benchmark execution is requested while another run is active."""

    def __init__(self, active_run_id: int | None) -> None:
        self.active_run_id = active_run_id
        super().__init__(
            f"An evaluation run is already in progress (run_id={active_run_id})."
            if active_run_id is not None
            else "An evaluation run is already in progress."
        )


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


def _norm_ws(text: str) -> str:
    return " ".join(text.split())


def _safe_pct(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return round((numerator / denominator) * 100.0, 2)


def _format_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class EvaluationService:
    """Loads, validates, executes, persists, and exports the LexCite AI evaluation benchmark."""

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
                    errors.append(
                        f"{qid}: unsupported questions must have empty expected sections and null expected_document_id."
                    )
                continue

            supported_count += 1
            if not sec_ids or len(sec_ids) != len(sec_nums):
                errors.append(
                    f"{qid}: supported question must provide matching non-empty expected_section_ids and expected_section_numbers."
                )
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

    @staticmethod
    def mark_stale_runs_interrupted(db: Session) -> int:
        """Mark any orphaned 'running' rows from prior crashed processes as failed on startup."""
        with _RUN_LOCK:
            if _ACTIVE_RUN_ID is not None:
                return 0
            stale = list(db.scalars(select(EvaluationRun).where(EvaluationRun.status == "running")).all())
            for run in stale:
                run.status = "failed"
                run.completed_at = datetime.now(timezone.utc)
                run.error_message = "Evaluation interrupted before completion (server restarted)."
            if stale:
                db.flush()
            return len(stale)

    @staticmethod
    def get_active_run_id(db: Session | None = None) -> int | None:
        """Return currently executing run ID if an evaluation is in progress."""
        if _ACTIVE_RUN_ID is not None:
            return _ACTIVE_RUN_ID
        if db is not None:
            running = db.scalar(
                select(EvaluationRun.id)
                .where(EvaluationRun.status == "running")
                .order_by(desc(EvaluationRun.id))
                .limit(1)
            )
            return running
        return None

    def _evaluate_single_question(
        self,
        db: Session,
        answer_service: AnswerService,
        item: dict[str, Any],
        sec_by_id: dict[int, Section],
    ) -> dict[str, Any]:
        """Execute AnswerService on one dataset entry and audit citations against SQLite."""
        question_text = str(item["question"])
        expected_ids = [int(x) for x in item.get("expected_section_ids", [])]
        expected_nums = [str(x) for x in item.get("expected_section_numbers", [])]
        expected_id_set = set(expected_ids)
        support_status = str(item["support_status"])

        expected_sections_meta: list[dict[str, Any]] = []
        for idx, sid in enumerate(expected_ids):
            sec = sec_by_id.get(sid)
            num_label = expected_nums[idx] if idx < len(expected_nums) else (sec.section_number if sec else str(sid))
            expected_sections_meta.append(
                {
                    "section_id": sid,
                    "document_id": sec.document_id if sec else item.get("expected_document_id"),
                    "document_title": (
                        sec.document.title if sec and sec.document else str(item.get("expected_document") or "")
                    ),
                    "document_type": sec.document.document_type if sec and sec.document else "",
                    "section_number": sec.section_number if sec else num_label,
                    "heading": sec.heading if sec else "",
                    "viewer_url": f"/documents/{sec.document_id}#section-{sec.id}" if sec else "",
                }
            )

        t0 = time.perf_counter()
        response = answer_service.answer_question(
            db,
            question=question_text,
            thread_id=None,
            persist=False,
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        claims_by_sec = {claim.section_id: claim for claim in response.claims}

        actual_citations_meta: list[dict[str, Any]] = []
        incorrect_citations: list[dict[str, Any]] = []
        exists_count = 0
        supported_cite_count = 0
        matched_expected_ids: set[int] = set()

        for cit in response.citations:
            db_sec = sec_by_id.get(cit.section_id)
            exists_in_corpus = bool(
                db_sec is not None
                and db_sec.document is not None
                and db_sec.document_id == cit.document_id
                and db_sec.section_number.strip().lower() == str(cit.section_number).strip().lower()
                and bool(db_sec.full_text.strip())
            )
            if exists_in_corpus:
                exists_count += 1

            claim = claims_by_sec.get(cit.section_id)
            passage_grounded = True
            if claim is not None and exists_in_corpus and db_sec is not None:
                snippet = claim.supporting_passage.rstrip(".").strip()
                passage_grounded = bool(snippet) and (_norm_ws(snippet) in _norm_ws(db_sec.full_text))

            matches_expected = (cit.section_id in expected_id_set) if support_status == "supported" else False
            supports_expected = bool(exists_in_corpus and passage_grounded and matches_expected)
            if supports_expected:
                supported_cite_count += 1
                matched_expected_ids.add(cit.section_id)

            cit_entry = {
                "section_id": cit.section_id,
                "document_id": cit.document_id,
                "document_title": cit.document_title,
                "document_type": cit.document_type,
                "section_number": cit.section_number,
                "heading": cit.heading,
                "source_location": cit.source_location,
                "viewer_url": cit.viewer_url,
                "supporting_passage": claim.supporting_passage if claim else cit.excerpt,
                "exists_in_corpus": exists_in_corpus,
                "passage_grounded": passage_grounded,
                "supports_expected": supports_expected,
            }
            actual_citations_meta.append(cit_entry)

            if not supports_expected:
                reason = (
                    "Section or document-section pair does not exist in SQLite corpus"
                    if not exists_in_corpus
                    else (
                        "Claim supporting passage could not be verified in stored section text"
                        if not passage_grounded
                        else (
                            "Unsupported question must not emit verified citations"
                            if support_status == "unsupported"
                            else "Cited section is not among expected supporting sections"
                        )
                    )
                )
                incorrect_citations.append(
                    {
                        "section_id": cit.section_id,
                        "document_title": cit.document_title,
                        "section_number": cit.section_number,
                        "heading": cit.heading,
                        "reason": reason,
                    }
                )

        missing_expected = [
            meta for meta in expected_sections_meta if int(meta["section_id"]) not in matched_expected_ids
        ]

        total_cits = len(actual_citations_meta)
        if support_status == "supported":
            exp_recall = round(len(matched_expected_ids) / len(expected_id_set), 4) if expected_id_set else 0.0
            exp_precision = round(supported_cite_count / total_cits, 4) if total_cits > 0 else 0.0
            all_cites_exist = exists_count == total_cits
            passed = bool(
                response.answered
                and total_cits > 0
                and all_cites_exist
                and len(matched_expected_ids) >= 1
            )
            has_citation_error = bool((not all_cites_exist) or len(incorrect_citations) > 0 or len(missing_expected) > 0)
        else:
            exp_recall = 1.0 if (not response.answered and total_cits == 0) else 0.0
            exp_precision = 1.0 if total_cits == 0 else 0.0
            passed = bool((not response.answered) and total_cits == 0)
            has_citation_error = total_cits > 0

        return {
            "question_id": str(item["question_id"]),
            "category": str(item["category"]),
            "support_status": support_status,
            "question_text": question_text,
            "expected_document": str(item.get("expected_document") or "Unsupported / Out of Scope"),
            "expected_section_ids": expected_ids,
            "expected_section_numbers": expected_nums,
            "expected_sections": expected_sections_meta,
            "actual_answered": bool(response.answered),
            "actual_status": str(response.status),
            "actual_summary": str(response.summary_text),
            "actual_citations": actual_citations_meta,
            "missing_expected": missing_expected,
            "incorrect_citations": incorrect_citations,
            "citation_exists_count": exists_count,
            "citation_total_count": total_cits,
            "citation_supported_count": supported_cite_count,
            "expected_section_recall": exp_recall,
            "expected_section_precision": exp_precision,
            "has_citation_error": has_citation_error,
            "passed": passed,
            "latency_ms": latency_ms,
            "relevance_explanation": str(item.get("relevance_explanation") or ""),
        }

    @staticmethod
    def compute_run_metrics(result_rows: list[dict[str, Any]]) -> dict[str, Any]:
        """Compute aggregate benchmark, citation, recall/precision, and latency metrics."""
        total = len(result_rows)
        supported_rows = [r for r in result_rows if r["support_status"] == "supported"]
        unsupported_rows = [r for r in result_rows if r["support_status"] == "unsupported"]

        correct_supported = sum(1 for r in supported_rows if r["passed"])
        incorrect_supported = len(supported_rows) - correct_supported
        correct_refusals = sum(1 for r in unsupported_rows if r["passed"])
        incorrect_refusals = len(unsupported_rows) - correct_refusals

        total_citations = sum(int(r["citation_total_count"]) for r in result_rows)
        existing_citations = sum(int(r["citation_exists_count"]) for r in result_rows)
        supported_citations = sum(int(r["citation_supported_count"]) for r in result_rows)

        total_expected_sections = sum(len(r["expected_section_ids"]) for r in supported_rows)
        matched_expected_sections = sum(
            round(float(r["expected_section_recall"]) * len(r["expected_section_ids"]))
            for r in supported_rows
        )

        avg_latency = round(sum(float(r["latency_ms"]) for r in result_rows) / total, 2) if total else 0.0
        citation_error_questions = sum(1 for r in result_rows if r["has_citation_error"])
        strict_all_expected_hits = sum(
            1 for r in supported_rows if r["passed"] and len(r["missing_expected"]) == 0
        )

        return {
            "total_questions": total,
            "supported_questions": len(supported_rows),
            "unsupported_questions": len(unsupported_rows),
            "correct_supported": correct_supported,
            "incorrect_supported": incorrect_supported,
            "correct_refusals": correct_refusals,
            "incorrect_refusals": incorrect_refusals,
            "strict_all_expected_hits": strict_all_expected_hits,
            "total_citations": total_citations,
            "existing_citations": existing_citations,
            "supported_citations": supported_citations,
            "total_expected_sections": total_expected_sections,
            "matched_expected_sections": matched_expected_sections,
            "citation_error_questions": citation_error_questions,
            "citation_existence_accuracy": _safe_pct(existing_citations, total_citations) if total_citations else 100.0,
            "strict_citation_support": _safe_pct(supported_citations, total_citations),
            "expected_section_recall": _safe_pct(matched_expected_sections, total_expected_sections),
            "expected_section_precision": _safe_pct(supported_citations, total_citations),
            "supported_answer_accuracy": _safe_pct(correct_supported, len(supported_rows)),
            "refusal_rate": _safe_pct(correct_refusals, len(unsupported_rows)),
            "overall_accuracy": _safe_pct(correct_supported + correct_refusals, total),
            "average_latency_ms": avg_latency,
        }

    def run_benchmark(
        self,
        db: Session,
        answer_service: AnswerService | None = None,
        run_record: EvaluationRun | None = None,
    ) -> dict[str, Any]:
        """Run every question in the dataset synchronously, persist EvaluationRun/EvaluationResult, and return summary."""
        data = self.load_dataset()
        questions = list(data.get("questions", []))
        dataset_name = str(data.get("dataset_name") or "LexCite AI Evaluation Dataset")
        dataset_version = str(data.get("version") or "1.0.0")
        resolved_answer_svc = answer_service or AnswerService()

        all_sections = list(db.scalars(select(Section).options(joinedload(Section.document))).all())
        sec_by_id = {sec.id: sec for sec in all_sections}

        if run_record is None:
            run_record = EvaluationRun(
                dataset_name=dataset_name,
                dataset_version=dataset_version,
                status="running",
                total_questions=len(questions),
                completed_questions=0,
            )
            db.add(run_record)
            db.flush()

        evaluated_rows: list[dict[str, Any]] = []
        try:
            for idx, item in enumerate(questions, start=1):
                row_data = self._evaluate_single_question(db, resolved_answer_svc, item, sec_by_id)
                evaluated_rows.append(row_data)
                db.add(
                    EvaluationResult(
                        run_id=run_record.id,
                        question_id=row_data["question_id"],
                        category=row_data["category"],
                        support_status=row_data["support_status"],
                        question_text=row_data["question_text"],
                        expected_document=row_data["expected_document"],
                        expected_section_ids_json=json.dumps(row_data["expected_section_ids"]),
                        expected_section_numbers_json=json.dumps(row_data["expected_section_numbers"]),
                        expected_sections_json=json.dumps(row_data["expected_sections"]),
                        actual_answered=row_data["actual_answered"],
                        actual_status=row_data["actual_status"],
                        actual_summary=row_data["actual_summary"],
                        actual_citations_json=json.dumps(row_data["actual_citations"]),
                        missing_expected_json=json.dumps(row_data["missing_expected"]),
                        incorrect_citations_json=json.dumps(row_data["incorrect_citations"]),
                        citation_exists_count=row_data["citation_exists_count"],
                        citation_total_count=row_data["citation_total_count"],
                        citation_supported_count=row_data["citation_supported_count"],
                        expected_section_recall=row_data["expected_section_recall"],
                        expected_section_precision=row_data["expected_section_precision"],
                        has_citation_error=row_data["has_citation_error"],
                        passed=row_data["passed"],
                        latency_ms=row_data["latency_ms"],
                        relevance_explanation=row_data["relevance_explanation"],
                    )
                )
                run_record.completed_questions = idx
                db.commit()

            metrics = self.compute_run_metrics(evaluated_rows)
            run_record.status = "completed"
            run_record.completed_questions = len(evaluated_rows)
            run_record.supported_questions = metrics["supported_questions"]
            run_record.unsupported_questions = metrics["unsupported_questions"]
            run_record.correct_supported = metrics["correct_supported"]
            run_record.incorrect_supported = metrics["incorrect_supported"]
            run_record.correct_refusals = metrics["correct_refusals"]
            run_record.incorrect_refusals = metrics["incorrect_refusals"]
            run_record.metrics_json = json.dumps(metrics)
            run_record.completed_at = datetime.now(timezone.utc)
            db.commit()
        except Exception as exc:
            db.rollback()
            run_obj = db.get(EvaluationRun, run_record.id)
            if run_obj is not None:
                run_obj.status = "failed"
                run_obj.error_message = str(exc)
                run_obj.completed_at = datetime.now(timezone.utc)
                db.commit()
            raise

        return self.get_run_detail(db, run_record.id) or {}

    def start_background_run(
        self,
        session_factory: sessionmaker[Session] | None = None,
        answer_service: AnswerService | None = None,
    ) -> dict[str, Any]:
        """Launch a background evaluation run while guarding against simultaneous executions."""
        global _ACTIVE_RUN_ID
        factory = session_factory or SessionLocal
        data = self.load_dataset()
        questions = list(data.get("questions", []))
        dataset_name = str(data.get("dataset_name") or "LexCite AI Evaluation Dataset")
        dataset_version = str(data.get("version") or "1.0.0")

        with _RUN_LOCK:
            if _ACTIVE_RUN_ID is not None:
                raise EvaluationAlreadyRunningError(_ACTIVE_RUN_ID)

            with get_session(factory) as db:
                db_running = db.scalar(
                    select(EvaluationRun.id)
                    .where(EvaluationRun.status == "running")
                    .order_by(desc(EvaluationRun.id))
                    .limit(1)
                )
                if db_running is not None:
                    raise EvaluationAlreadyRunningError(db_running)

                run_record = EvaluationRun(
                    dataset_name=dataset_name,
                    dataset_version=dataset_version,
                    status="running",
                    total_questions=len(questions),
                    completed_questions=0,
                )
                db.add(run_record)
                db.flush()
                run_id = run_record.id
                started_iso = _format_iso(run_record.started_at)

            _ACTIVE_RUN_ID = run_id

        def _worker() -> None:
            global _ACTIVE_RUN_ID
            try:
                with get_session(factory) as worker_db:
                    run_obj = worker_db.get(EvaluationRun, run_id)
                    if run_obj is not None:
                        self.run_benchmark(worker_db, answer_service=answer_service, run_record=run_obj)
            except Exception:
                pass
            finally:
                with _RUN_LOCK:
                    if _ACTIVE_RUN_ID == run_id:
                        _ACTIVE_RUN_ID = None

        thread = threading.Thread(target=_worker, name=f"lexcite-eval-{run_id}", daemon=True)
        thread.start()
        return {
            "run_id": run_id,
            "status": "running",
            "total_questions": len(questions),
            "completed_questions": 0,
            "started_at": started_iso,
        }

    @staticmethod
    def _serialize_run_summary(run: EvaluationRun) -> dict[str, Any]:
        try:
            metrics = json.loads(run.metrics_json) if run.metrics_json else {}
        except json.JSONDecodeError:
            metrics = {}
        return {
            "run_id": run.id,
            "dataset_name": run.dataset_name,
            "dataset_version": run.dataset_version,
            "status": run.status,
            "total_questions": run.total_questions,
            "completed_questions": run.completed_questions,
            "supported_questions": run.supported_questions,
            "unsupported_questions": run.unsupported_questions,
            "correct_supported": run.correct_supported,
            "incorrect_supported": run.incorrect_supported,
            "correct_refusals": run.correct_refusals,
            "incorrect_refusals": run.incorrect_refusals,
            "metrics": metrics,
            "error_message": run.error_message,
            "started_at": _format_iso(run.started_at),
            "completed_at": _format_iso(run.completed_at),
        }

    @staticmethod
    def _serialize_result_row(row: EvaluationResult) -> dict[str, Any]:
        return {
            "id": row.id,
            "question_id": row.question_id,
            "category": row.category,
            "support_status": row.support_status,
            "question_text": row.question_text,
            "expected_document": row.expected_document,
            "expected_section_ids": json.loads(row.expected_section_ids_json or "[]"),
            "expected_section_numbers": json.loads(row.expected_section_numbers_json or "[]"),
            "expected_sections": json.loads(row.expected_sections_json or "[]"),
            "actual_answered": row.actual_answered,
            "actual_status": row.actual_status,
            "actual_summary": row.actual_summary,
            "actual_citations": json.loads(row.actual_citations_json or "[]"),
            "missing_expected": json.loads(row.missing_expected_json or "[]"),
            "incorrect_citations": json.loads(row.incorrect_citations_json or "[]"),
            "citation_exists_count": row.citation_exists_count,
            "citation_total_count": row.citation_total_count,
            "citation_supported_count": row.citation_supported_count,
            "expected_section_recall": row.expected_section_recall,
            "expected_section_precision": row.expected_section_precision,
            "has_citation_error": row.has_citation_error,
            "passed": row.passed,
            "latency_ms": row.latency_ms,
            "relevance_explanation": row.relevance_explanation,
        }

    def list_runs(self, db: Session, limit: int = 20) -> list[dict[str, Any]]:
        """List stored evaluation runs ordered newest first."""
        runs = list(db.scalars(select(EvaluationRun).order_by(desc(EvaluationRun.id)).limit(limit)).all())
        return [self._serialize_run_summary(r) for r in runs]

    def get_run_detail(self, db: Session, run_id: int) -> dict[str, Any] | None:
        """Return run metadata, aggregated metrics, and all individual question records."""
        stmt = (
            select(EvaluationRun)
            .options(joinedload(EvaluationRun.results))
            .where(EvaluationRun.id == run_id)
        )
        run = db.scalars(stmt).unique().first()
        if run is None:
            return None
        payload = self._serialize_run_summary(run)
        payload["results"] = [self._serialize_result_row(row) for row in run.results]
        return payload

    def get_latest_run(self, db: Session) -> dict[str, Any] | None:
        """Fetch the most recent completed or active evaluation run with full results."""
        latest_id = db.scalar(select(EvaluationRun.id).order_by(desc(EvaluationRun.id)).limit(1))
        if latest_id is None:
            return None
        return self.get_run_detail(db, latest_id)

    def get_status_payload(self, db: Session, run_id: int | None = None) -> dict[str, Any]:
        """Return live execution state, dataset overview, and recent run summaries."""
        data = self.load_dataset()
        dataset_meta = {
            "dataset_name": str(data.get("dataset_name") or "LexCite AI Evaluation Dataset"),
            "dataset_version": str(data.get("version") or "1.0.0"),
            "total_questions": len(data.get("questions", [])),
        }
        active_id = self.get_active_run_id(db)
        target_id = run_id or active_id or db.scalar(select(EvaluationRun.id).order_by(desc(EvaluationRun.id)).limit(1))
        target_run = self.get_run_detail(db, target_id) if target_id is not None else None

        return {
            "is_running": active_id is not None,
            "active_run_id": active_id,
            "dataset": dataset_meta,
            "current_run": target_run,
            "runs": self.list_runs(db),
        }

    def export_run_json(self, db: Session, run_id: int) -> str | None:
        """Serialize a persisted EvaluationRun with metrics and results as JSON."""
        detail = self.get_run_detail(db, run_id)
        if detail is None:
            return None
        return json.dumps(detail, indent=2, ensure_ascii=False)

    def export_run_csv(self, db: Session, run_id: int) -> str | None:
        """Serialize a persisted EvaluationRun with summary metrics header rows and question rows as CSV."""
        detail = self.get_run_detail(db, run_id)
        if detail is None:
            return None

        def _csv_safe(val: Any) -> Any:
            if isinstance(val, str) and val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
                return f"'{val}"
            return val

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["LexCite AI Evaluation Report"])
        writer.writerow(["run_id", detail["run_id"]])
        writer.writerow(["dataset_name", detail["dataset_name"]])
        writer.writerow(["dataset_version", detail["dataset_version"]])
        writer.writerow(["status", detail["status"]])
        writer.writerow(["started_at", detail["started_at"] or ""])
        writer.writerow(["completed_at", detail["completed_at"] or ""])
        for k, v in detail.get("metrics", {}).items():
            writer.writerow([f"metric.{k}", v])
        writer.writerow([])

        writer.writerow(
            [
                "question_id",
                "category",
                "support_status",
                "question_text",
                "expected_document",
                "expected_section_numbers",
                "actual_answered",
                "actual_status",
                "actual_cited_sections",
                "citation_exists_count",
                "citation_total_count",
                "citation_supported_count",
                "expected_section_recall",
                "expected_section_precision",
                "has_citation_error",
                "passed",
                "latency_ms",
                "missing_expected",
                "incorrect_citations",
            ]
        )
        for row in detail.get("results", []):
            actual_cites_str = "; ".join(
                f"{c.get('document_type', '')} {c.get('section_number', '')} ({c.get('document_title', '')})"
                for c in row["actual_citations"]
            )
            missing_str = "; ".join(
                f"{m.get('section_number', '')} ({m.get('document_title', '')})" for m in row["missing_expected"]
            )
            incorrect_str = "; ".join(
                f"{ic.get('section_number', '')}: {ic.get('reason', '')}" for ic in row["incorrect_citations"]
            )
            writer.writerow(
                [
                    _csv_safe(row["question_id"]),
                    _csv_safe(row["category"]),
                    _csv_safe(row["support_status"]),
                    _csv_safe(row["question_text"]),
                    _csv_safe(row["expected_document"]),
                    _csv_safe(", ".join(row["expected_section_numbers"])),
                    row["actual_answered"],
                    _csv_safe(row["actual_status"]),
                    _csv_safe(actual_cites_str),
                    row["citation_exists_count"],
                    row["citation_total_count"],
                    row["citation_supported_count"],
                    row["expected_section_recall"],
                    row["expected_section_precision"],
                    row["has_citation_error"],
                    row["passed"],
                    row["latency_ms"],
                    _csv_safe(missing_str),
                    _csv_safe(incorrect_str),
                ]
            )
        return output.getvalue()
