"""CLI script to validate the 40-question evaluation dataset against the SQLite corpus."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import get_session  # noqa: E402
from app.services.answer_service import AnswerService  # noqa: E402
from app.services.evaluation_service import EvaluationService  # noqa: E402


def main() -> int:
    """Validate dataset schema & DB citation links, optionally benchmarking live QA."""
    parser = argparse.ArgumentParser(description="Validate the Day 3 40-question evaluation dataset.")
    parser.add_argument(
        "--run-qa",
        action="store_true",
        help="Also run AnswerService against all 40 questions and report citation hit / refusal metrics.",
    )
    args = parser.parse_args()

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
            data = eval_service.load_dataset()
            answer_service = AnswerService()
            supported_hits = 0
            unsupported_refusals = 0
            misses: list[str] = []

            for item in data["questions"]:
                resp = answer_service.answer_question(db, question=item["question"], persist=False)
                expected_ids = set(item["expected_section_ids"])
                actual_ids = {c.section_id for c in resp.citations}

                if item["support_status"] == "supported":
                    if resp.answered and (actual_ids & expected_ids):
                        supported_hits += 1
                    else:
                        misses.append(
                            f"{item['question_id']} ({item['question'][:60]}...): "
                            f"status={resp.status}, actual={sorted(actual_ids)}, expected={sorted(expected_ids)}"
                        )
                else:
                    if not resp.answered and not resp.citations:
                        unsupported_refusals += 1
                    else:
                        misses.append(
                            f"{item['question_id']} (expected refusal): status={resp.status}, citations={sorted(actual_ids)}"
                        )

            print("\n=== Live AnswerService Benchmark ===")
            print(f"Supported hits:        {supported_hits}/{report.supported_questions}")
            print(f"Unsupported refusals:  {unsupported_refusals}/{report.unsupported_questions}")
            if misses:
                print("Notes / Misses:")
                for m in misses:
                    print(f"  - {m}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
