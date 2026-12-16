"""CLI script to download, parse, and store the official LexCite AI legal corpus."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import get_session, init_db  # noqa: E402
from app.services.document_service import DocumentService  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService  # noqa: E402


def main() -> int:
    """Initialize SQLite database and ingest all four official legal documents."""
    parser = argparse.ArgumentParser(description="Import official Indian IT & Data Protection corpus into LexCite AI.")
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download official PDFs from source URLs even if cached in data/raw/.",
    )
    parser.add_argument(
        "--skip-semantic",
        action="store_true",
        help="Skip building the FAISS semantic vector index (builds SQLite + FTS5 only).",
    )
    args = parser.parse_args()

    init_db()
    service = DocumentService()
    keyword_service = KeywordSearchService()
    semantic_service = SemanticSearchService()

    with get_session() as db:
        report = service.import_official_corpus(db=db, force_download=args.force_download)
        fts_count = keyword_service.build_fts_index(db)
        faiss_count = 0 if args.skip_semantic else semantic_service.build_faiss_index(db)

    print("=== LexCite AI Corpus Import Summary ===")
    print(f"FTS5 Indexed Sections: {fts_count}")
    if not args.skip_semantic:
        print(f"FAISS Indexed Chunks: {faiss_count} -> {semantic_service.index_path}")
    for item in report["documents"]:
        title = item["title"]
        if item.get("status") == "download_failed":
            print(f"[FAILED] {title}: {item['error']} (URL: {item['source_url']})")
            continue
        summary = item["summary"]
        print(
            f"[{item['processing_status'].upper()}] {title} "
            f"(doc_id={item['document_id']}, strategy={summary['strategy_used']}, "
            f"pages={summary['total_pages']}, detected={summary['total_sections_detected']}, "
            f"parsed={summary['successfully_parsed_sections']}, "
            f"failed={len(summary['failed_or_unrecognized_sections'])}, "
            f"duplicates={len(summary['duplicate_sections'])})"
        )
        print(f"  SHA-256: {item['checksum']}")
        for warning in summary["warnings"]:
            print(f"  WARNING: {warning}")

    if report["errors"]:
        print("\nErrors:")
        for err in report["errors"]:
            print(f"  - {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
