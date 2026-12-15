# Changelog

All notable changes to **LexCite AI** are documented in this file.

## [0.2.0] - 2026-12-14 (Day 2: Hybrid Retrieval, Grounded Answers & Honest Refusal)

### Added
- SQLite FTS5 keyword search service (`app/services/keyword_search_service.py`) with `porter unicode61` tokenization, column-weighted BM25 ranking, normalized scores, and filler-word filtering.
- Local semantic search service (`app/services/semantic_search_service.py`) using CPU `sentence-transformers/all-MiniLM-L6-v2` and persisted FAISS `IndexFlatIP` (`data/processed/chunks.faiss`, `data/processed/chunks_meta.json`).
- Hybrid retrieval and weighted fusion service (`app/services/retrieval_service.py`) deduplicating sections and retaining highest-scoring supporting chunks (`0.4` keyword + `0.6` semantic by default).
- Multi-signal evidence sufficiency gate, per-claim passage attribution (`AnswerClaim`), stricter `CitationService` document/evidence verification, and honest closest-section refusal (`closest_sections`, up to 3 reference sections) in `AnswerService`, `/api/ask`, and `index.html`.
- Automated Day 2 test suites: `tests/test_keyword_search.py`, `tests/test_semantic_search.py`, `tests/test_retrieval.py`, and `tests/test_grounded_answers.py`.
- CPU-only PyTorch, Sentence Transformers, and FAISS dependencies pinned in `requirements.txt` and documented in `.env.example` and `README.md`.

## [0.1.0] - 2026-12-14 (Day 1: Corpus, Thin Slice & Quality Audit)

### Added
- Project structure under `lexcite-ai/` with modular `app/`, `services/`, `templates/`, `static/`, `scripts/`, `tests/`, and `docs/`.
- Configuration and SQLAlchemy 2.0 + SQLite persistence layer (`Document`, `Section`, `Chunk`, `Thread`, `Answer`) with foreign-key enforcement, indexes, and uniqueness constraints.
- Reusable `LegalDocumentParser` supporting PyMuPDF PDF extraction and BeautifulSoup4 HTML extraction with document-specific strategies (`it_act`, `dpdp_act`, `it_rules`, `dpdp_rules`, `generic_pdf`, `html`), multi-page section merging, duplicate detection, alternating left/right Gazette marginal heading extraction, wrapped multi-line rule headings, First–Seventh Schedule splitting, and `ParsingSummary` diagnostics.
- Official corpus downloader and idempotent CLI importer (`scripts/import_corpus.py`) importing four official MeitY PDFs (IT Act 2000 original enactment, DPDP Act 2023, IT Rules 2021 consolidated as on 10.02.2026, DPDP Rules 2025 `G.S.R. 846(E)`).
- `SectionService`, `CitationService` (with section-number normalization), and extractive `AnswerService` grounding every answer in verified database sections and refusing missing/out-of-scope queries.
- Navy-and-white FastAPI + Jinja2 + Bootstrap 5 web interface (`/` Research Console and `/documents/{id}` Document Viewer) plus JSON endpoints (`/api/ask`, `/api/sections/{id}`, `/health`).
- Automated `pytest` suite (`test_parser.py`, `test_database.py`, `test_citations.py`, `test_answer.py`) and `httpx2` dependency eliminating `StarletteDeprecationWarning`.
- Architecture documentation (`docs/architecture.md`) and `README.md`.
