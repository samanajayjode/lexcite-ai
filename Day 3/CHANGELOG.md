# Changelog

All notable changes to **LexCite AI** are documented in this file.

## [0.3.1] - 2026-12-15 (Day 3 QA Bug Fixes & Retrieval/UI Hardening)

### Fixed
- **PRG Redirect & Duplicate-Free Pin/Unpin (`BUG-01`):** `POST /matters/{thread_id}/ask` now redirects via HTTP `303 See Other` with `submission_id` idempotency guard (`app/main.py`); Pin/Unpin buttons in `templates/matter_detail.html` update `#pinned-sections-list` directly via DOM manipulation without reloading the page.
- **Cross-Document, Duty-Alignment & Plural Reference Retrieval (`BUG-02`, `QA-26`):** Added `SectionService.match_documents_from_query()` (`app/services/section_service.py`) plus multi-document pairing, plural section/rule list extraction (`_extract_section_references()`, e.g., `"Rules 3 and 7"`, `"Sections 43 and 66"`), statutory synonym alignment (`duties`/`obligations`, `reporting`/`intimation`), substantive-duty prioritization over derivative penalty schedules/authority powers, clause-level multi-chunk passage selection, and Act-vs-Rules summary distinction in `app/services/answer_service.py`.
- **External Regulator & Unavailable Legislation Refusal (`BUG-03`):** Added `_NAMED_STATUTE_RE` unavailable-statute detection (with balanced parentheses handling for known instruments such as `Jan Vishwas (Amendment of Provisions) Act, 2023`) and expanded `_OUT_OF_SCOPE_PATTERNS` (`SEBI`, `mutual fund`, `capital adequacy`, `RBI KYC`, etc.).
- **Opaque Delete Confirmation Modal (`BUG-04`):** Styled `.modal`, `.modal-backdrop.show`, and solid `#ffffff` `.modal-content` in `app/static/style.css` so underlying page controls are dimmed and occluded.
- **Complete Lead-In Summaries & UK Spelling (`BUG-05`, `BUG-06`):** Updated `_extract_operative_summary()` to retain opening `(a)`/`(b)` clauses following em-dash/colon lead-ins; added `_UK_US_SPELLING_MAP` normalization, conversational noise stopwords (`app/services/keyword_search_service.py`), and explicit-document sufficiency support.
- **Hyphenated IT Rules Heading Parsing (`BUG-07`):** Updated `_split_heading_and_body()` in `app/parser.py` so intra-word hyphens no longer truncate headings (`Rules 7, 11, 12, 14`) and refreshed stored SQLite/FTS5/FAISS entries cleanly.
- **Select Control Styling & UI Copy (`BUG-08`, `BUG-09`):** Suppressed duplicate native/Chromium `::picker-icon` chevrons with explicit `31px`/`38px` single-line heights in `app/static/style.css` and corrected `"entry"/"entries"` and `"document"/"documents"` pluralization in `matter_detail.html` and `library.html`.

## [0.3.0] - 2026-12-15 (Day 3: Legal Library, Research Threads, Section Pinning & Evaluation Dataset)

### Added
- **Legal Library Browser (`app/services/library_service.py`, `templates/library.html`, `/library`, `/api/library`):** Interactive expandable/collapsible document-and-section tree across all 13 imported corpus documents (`206` sections), search by section number, heading, or FTS5 legal keywords, complete original stored text viewer, and loading/empty/error states.
- **Persistent Research Threads / Client Matters (`app/services/thread_service.py`, `templates/matters.html`, `templates/matter_detail.html`, `/matters`, `/api/threads`):** Matter creation with name and optional description, matter listing, matter reopening, thread-scoped Q&A powered by the existing `AnswerService` & `CitationService`, chronological Q&A history preserving verified citations, quoted passages, and commencement warnings, plus confirmation-gated matter deletion.
- **Section Pinning (`PinnedSection` ORM model, `/api/threads/{id}/pins`):** Pin statutory sections from the Legal Library, Research Console citations, or Matter history; view pinned sections inside a matter with Act/Rule metadata and direct links to stored text; unpin cleanly; enforce duplicate pin prevention (`409 Conflict` + SQLite `uq_thread_pinned_section`).
- **Printable Research Notes (`templates/research_note.html`, `/matters/{id}/note`, `/api/threads/{id}/note`):** Print-ready legal memo displaying LexCite AI branding, matter name/description, research date, chronological Q&As, exact citations, quoted legal text, source document provenance, pinned sections, and browser **Print / Save as PDF** (`@media print` rules).
- **40-Question Evaluation Dataset (`data/evaluation/evaluation_dataset.json`, `app/services/evaluation_service.py`, `scripts/validate_evaluation_dataset.py`):** Structured 40-question Indian IT & Data Protection benchmark (`37` supported multi/single-section questions + `3` explicit unsupported/corpus-gap questions) verified against live SQLite section and document IDs.
- **Day 3 Schema & Test Suites:** Idempotent SQLite column migrations in `app/database.py`, `PinnedSection` model in `app/models.py`, `tests/test_library_and_matters.py`, and `tests/test_evaluation_dataset.py`.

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
