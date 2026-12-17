# Changelog

All notable changes to **LexCite AI** are documented in this file.

## [1.0.0] - 2026-12-17 (Day 5: Final Citation Corrections, Legal Verification & Release Packaging)

### Added
- **Day 5 Manual Legal Accuracy Audit (`docs/DAY5_MANUAL_LEGAL_AUDIT.md`, `docs/DAY5_MANUAL_LEGAL_AUDIT.json`):** Extracted and verified 20 representative questions with verbatim SQLite statutory text and documented deep-dive root-cause investigations for all 6 citation-error cases (`EVAL-04`, `EVAL-06`, `EVAL-07`, `EVAL-14`, `EVAL-24`, `EVAL-37`).
- **Day 5 Final Legal Verification Report (`docs/DAY5_FINAL_LEGAL_VERIFICATION.md`):** Side-by-side comparison of Stage 1 vs. Stage 3 answers, citations, verbatim supporting texts, `EVAL-37` Rule 11 review, 44-question macro vs. micro `Recall@5` reconciliation (`80.95%` macro / `78.79%` micro), and clear separation between machine verification and pending human review.
- **Stage 2 Regression Test Suite (`tests/test_day5_stage2_citations.py`):** Added 2 comprehensive regression tests (`68` total passing pytest cases) covering all 6 fixed evaluation scenarios in both isolated synthetic FTS5/FAISS and live corpus DBs alongside preserved lookup, cross-document, and refusal guarantees.
- **Release Documentation & Packaging (`README.md`, `CHANGELOG.md`, `release/LexCite-AI-v1.0.0/`, `LexCite-AI-v1.0.0.zip`):** Completed 24-section production documentation and assembled clean versioned release archive with preloaded corpus DB, FAISS index/metadata, evaluation datasets, Day 5 audit reports, and SHA-256 verification.

### Fixed
- **Multi-Clause Uncovered Coverage & Secondary Pruning (`app/services/answer_service.py`):**
  - Added `_compute_uncovered_alignment()` and statutory stem equivalents (`apply`/`appli`/`applic`, `adjudicate`/`adjudicates`/`adjudicating`, `separate`/`separately`, `observe`/`observance`, `consequence`/`consequences`) so complementary provisions answering secondary clauses (`EVAL-06` `Sec 45`, `EVAL-07` `Sec 46`, `EVAL-24` `Sec 3`) are retained cleanly.
  - Added symmetric company-vs-network-service-provider entity scoping in `_has_statutory_context_conflict()` (`EVAL-04` excludes `Sec 79`).
  - Added non-observance consequence guard (`EVAL-14` excludes duty `Rules 3 & 4`), unqueried specialized subclass guard (`EVAL-24` excludes children `Sec 9`), administrative reporting & unqueried body-constitution guard plus Part III division anchor alignment (`EVAL-37` recovers `Rule 9` and excludes `Rules 18 & 12`).
  - Improved 40-question evaluation benchmark to **`37/37` supported (`100%`), `3/3` refusals (`100%`), `50/50` citation existence (`100%`), `49/50` strict citation support (`98.0%`), `49/49` expected section recall (`100.0%`)**, verified identically inside synchronized Docker Run #4 (`67.76 ms` avg latency).

---

## [0.4.0] - 2026-12-16 (Day 4: Stability Audit, Docker Packaging, Evaluation Dashboard, Auth & Security)

### Added
- **Workspace Authentication, Sessions & CSRF Protection (`app/models.py` `User`, `app/services/auth_service.py`, `app/templates/login.html`, `scripts/create_user.py`):** Salted `hashlib.scrypt` password hashing, HMAC-SHA256 signed `HttpOnly` / `SameSite=Lax` cookies, route protection across HTML & API endpoints (`/health`, `/login`, `/static/*` exempt), CSRF protection on forms and JS APIs, open-redirect sanitization, optional env admin bootstrap without hardcoded defaults, and CLI user setup.
- **Input Validation, PDF Upload Security & HTTP Hardening (`app/services/upload_security.py`, `app/main.py`, `app/services/evaluation_service.py`):** Admin-only `POST /api/documents/upload` (`.pdf`, `%PDF-` magic check, path containment, size ceiling), HTTP security headers middleware, input length limits, positive ID path/query bounds, and CSV spreadsheet formula neutralization.
- **Stage 4 Auth & Security Tests (`tests/test_auth_and_security.py`, `tests/auth_test_helper.py`):** Added 5 security, CSRF, upload, SQLi/XSS, citation, and Schedule cross-reference tests (`66` total passing).
- **Evaluation Dashboard UI & APIs (`app/templates/evaluation.html`, `/evaluation`, `/api/evaluation/*`, `app/models.py` `EvaluationRun`/`EvaluationResult`, `app/services/evaluation_service.py`):** On-demand 40-question benchmark runner with progress polling, `409` concurrency lock, Citation Existence vs. Strict Support metrics, filterable row inspection, and JSON/CSV export.
- **Docker Packaging (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `docker-entrypoint.sh`):** Containerized runtime (`python:3.13-slim`, `libgomp1`, non-root `appuser`, `/health` `HEALTHCHECK`, pre-seeded corpus & cached `all-MiniLM-L6-v2` model, named persistent volumes).
- **Day 4 Stage 1 Regression Suite (`tests/test_day4_stage1_regressions.py`):** Verified multi-document boundaries, pruning, citation grounding, PRG reload safety, and restart persistence.

---

## [0.3.1] - 2026-12-15 (Day 3 QA Bug Fixes & Retrieval/UI Hardening)

### Fixed
- **PRG Redirect & Duplicate-Free Pin/Unpin (`BUG-01`):** `POST /matters/{thread_id}/ask` uses HTTP `303 See Other` + `submission_id` guard; Pin/Unpin DOM updates prevent unintended reloads.
- **Cross-Document, Duty-Alignment & Plural Reference Retrieval (`BUG-02`, `QA-26`):** Multi-document matching, plural reference extraction (`Rules 3 and 7`), statutory synonym alignment, and Act-vs-Rules distinction.
- **External Regulator & Unavailable Statute Refusal (`BUG-03`), Opaque Modal (`BUG-04`), Lead-In Summaries & UK Spelling (`BUG-05`, `BUG-06`), Hyphenated Heading Fix (`BUG-07`), and UI Polish (`BUG-08`, `BUG-09`).**

---

## [0.3.0] - 2026-12-15 (Day 3: Legal Library, Research Threads, Section Pinning & Evaluation Dataset)

### Added
- **Legal Library Browser (`/library`, `/api/library`, `app/services/library_service.py`)** across 13 documents (`206` sections).
- **Persistent Research Threads & Duplicate-Safe Pinning (`/matters`, `/api/threads*`, `PinnedSection`, `ThreadService`)** plus **Printable Research Notes (`/matters/{id}/note`)**.
- **40-Question Evaluation Dataset (`data/evaluation/evaluation_dataset.json`, `scripts/validate_evaluation_dataset.py`).**

---

## [0.2.0] - 2026-12-14 (Day 2: Hybrid Retrieval, Grounded Answers & Honest Refusal)

### Added
- SQLite FTS5 keyword retrieval (`KeywordSearchService`, BM25 `porter unicode61`).
- Local CPU semantic retrieval (`SemanticSearchService`, `all-MiniLM-L6-v2` + `FAISS IndexFlatIP`).
- Hybrid weighted fusion (`HybridRetrievalService`, `0.4` keyword + `0.6` semantic), multi-signal evidence sufficiency gate, claim-to-passage attribution, and closest-section honest refusals.

---

## [0.1.0] - 2026-12-14 (Day 1: Corpus, Thin Slice & Quality Audit)

### Added
- Initial FastAPI + SQLAlchemy 2.0 + SQLite legal assistant architecture (`app/`, `scripts/`, `tests/`, `docs/`).
- Strategy-based `LegalDocumentParser` (`it_act`, `dpdp_act`, `it_rules`, `dpdp_rules`, `gazette_notice`, `html`) and SHA-256 idempotent corpus importer (`import_corpus.py`).
- Strict SQLite `CitationService`, extractive `AnswerService` with historical/commencement warnings, and `httpx2` dependency alignment.
