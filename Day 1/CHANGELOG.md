# Changelog

All notable changes to **LexCite AI** are documented in this file.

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
