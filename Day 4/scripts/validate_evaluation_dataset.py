"""CLI script to validate the 40-question evaluation dataset against the SQLite corpus."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import get_session, init_db  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from app.services.evaluation_service import EvaluationService  # noqa: E402


def main() -> int:
    """Validate dataset schema & DB citation links, optionally benchmarking live QA."""
    parser = argparse.ArgumentParser(description="Validate and optionally run the 40-question evaluation benchmark.")
    parser.add_argument(
        "--run-qa",
        action="store_true",
        help="Also run AnswerService against all 40 questions and report citation, recall, precision & latency metrics.",
    )
    parser.add_argument(
        "--persist",
        action="store_true",
        help="When combined with --run-qa, persist the EvaluationRun record into SQLite.",
    )
    args = parser.parse_args()

    init_db()
    eval_service = EvaluationService()
    with get_session() as db:
        report = eval_service.validate_against_corpus(db)
        print("=== Evaluation Dataset Corpus Integrity ===")
        print(f"Total questions:       {report.total_questions}")
        print(f"Supported questions:   {report.supported_questions}")
        print(f"Unsupported questions: {report.unsupported_questions}")
        print(f"Verified citations:    {report.valid_citations}")
        if not report.is_valid:
            print("Errors:")
            for err in report.errors:
                print(f"  - {err}")
            return 1
        print("Status: VALID (all expected document IDs, section IDs, and section numbers verified in SQLite)")

        if args.run_qa:
            if args.persist:
                detail = eval_service.run_benchmark(db, answer_service=AnswerService())
                metrics = detail["metrics"]
                rows = detail["results"]
            else:
                from sqlalchemy import select
                from sqlalchemy.orm import joinedload
                from app.models import Section

                data = eval_service.load_dataset()
                answer_service = AnswerService()
                sec_by_id = {
                    s.id: s
                    for s in db.scalars(select(Section).options(joinedload(Section.document))).all()
                }
                rows = [
                    eval_service._evaluate_single_question(db, answer_service, item, sec_by_id)
                    for item in data["questions"]
                ]
                metrics = eval_service.compute_run_metrics(rows)

            print("\n=== Live AnswerService Benchmark ===")
            print(f"Supported hits:            {metrics['correct_supported']}/{metrics['supported_questions']} ({metrics['supported_answer_accuracy']}%)")
            print(f"Unsupported refusals:      {metrics['correct_refusals']}/{metrics['unsupported_questions']} ({metrics['refusal_rate']}%)")
            print(f"Overall accuracy:          {metrics['overall_accuracy']}%")
            print(f"Citation existence:        {metrics['existing_citations']}/{metrics['total_citations']} ({metrics['citation_existence_accuracy']}%)")
            print(f"Strict citation support:   {metrics['supported_citations']}/{metrics['total_citations']} ({metrics['strict_citation_support']}%)")
            print(f"Expected section recall:   {metrics['matched_expected_sections']}/{metrics['total_expected_sections']} ({metrics['expected_section_recall']}%)")
            print(f"Expected section prec.:    {metrics['expected_section_precision']}%")
            print(f"Average latency:           {metrics['average_latency_ms']} ms")
            misses = [r for r in rows if not r["passed"]]
            if misses:
                print("Notes / Misses:")
                for m in misses:
                    print(f"  - {m['question_id']}: status={m['actual_status']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
