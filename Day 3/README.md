# LexCite AI

**Cited Legal Research Assistant for Indian IT and Data Protection Law (Day 3 — Legal Library Browser, Research Threads, Section Pinning, Printable Research Notes & 40-Question Evaluation Dataset)**

LexCite AI is a local-first legal research web application built for law-firm associates. Building directly on the Day 1 statutory ingestion/parser/SQLite corpus (`13` official documents, `206` stored sections) and Day 2 hybrid retrieval (`SQLite FTS5` BM25 + local `all-MiniLM-L6-v2` / `FAISS IndexFlatIP`) and citation-verified extractive QA pipeline, **Day 3** adds an interactive Legal Library Browser, persistent Research Threads (client matters), duplicate-safe Section Pinning, print-ready Research Notes, and a corpus-verified 40-question evaluation benchmark—with zero external LLM API keys required.

---

## Day 3 Features Implemented

1. **Interactive Legal Library Browser (`/library`, `/api/library`, `app/services/library_service.py`)**
   - Displays all imported Acts, Rules, Amendments, Notifications, Corrigenda, and Orders from SQLite with authority, publication date, version, and SHA-256 provenance metadata.
   - Renders an expandable and collapsible document-to-section tree showing exact section/rule numbers and headings.
   - Supports searching by section/rule number (e.g., `43`, `3A`), heading keywords, or full-text FTS5 legal terms, plus per-document filtering and **Expand All / Collapse All** controls.
   - Selecting any section loads its complete original statutory text directly from SQLite (`GET /api/sections/{section_id}`), alongside parent document provenance and direct Pin-to-Matter controls.
   - Provides explicit loading, empty, and error states.

2. **Persistent Research Threads / Client Matters (`/matters`, `/matters/{thread_id}`, `/api/threads`, `app/services/thread_service.py`)**
   - Create matters with a required matter name and optional description.
   - List and reopen saved matters from SQLite across server and database restarts.
   - Ask legal questions directly inside a matter (or attach queries from the Research Console via `thread_id`), routing through the existing `AnswerService` + `CitationService`.
   - Displays chronological Q&A history while preserving verified citations, supporting passage quotes (`AnswerClaim`), verbatim clauses, commencement/version warnings, and honest refusals (`closest_sections`).
   - Confirmation-gated matter deletion (`DELETE /api/threads/{thread_id}` / `POST /matters/{thread_id}/delete`).

3. **Duplicate-Safe Section Pinning (`PinnedSection`, `/api/threads/{thread_id}/pins`)**
   - Pin sections directly from the Legal Library Browser, Research Console verified citations, or chronological matter history.
   - Unpin sections cleanly (`DELETE /api/threads/{thread_id}/pins/{section_id}`).
   - Displays section number, heading, Act/Rules title, source location, and direct links to both the Document Viewer and Legal Library.
   - Prevents duplicate pins of the same section in the same matter at both the service layer (`409 Conflict` via `DuplicatePinError`) and SQLite constraint layer (`uq_thread_pinned_section`).

4. **Printable Research Notes (`/matters/{thread_id}/note`, `/api/threads/{thread_id}/note`)**
   - Generates a print-ready HTML legal memo containing: LexCite AI header, research date, matter name & description, pinned legal sections with verbatim statutory text, chronological questions & grounded answers with commencement warnings, quoted statutory support passages, exact section citations, and official source document metadata.
   - Includes a **Print / Save as PDF** control (`window.print()`) backed by `@media print` CSS rules that hide navigation bars and prevent citation blocks from breaking awkwardly across printed pages.

5. **40-Question Evaluation Dataset (`data/evaluation/evaluation_dataset.json`, `app/services/evaluation_service.py`, `scripts/validate_evaluation_dataset.py`)**
   - Contains `40` structured legal research questions (`EVAL-01`–`EVAL-40`) covering IT Act offences, penalties & compensation, intermediary obligations, confidentiality & privacy, consent, notice, personal data processing, Data Fiduciary obligations, Data Principal rights, personal data breaches, relevant IT/DPDP rules, and `3` explicit unsupported/corpus-gap questions (`Section 43A` post-2008 gap, cryptocurrency licensing, and *Shreya Singhal* case law).
   - Every supported entry is validated directly against `lexcite.db` (`expected_document_id`, `expected_section_ids`, `expected_section_numbers`).

---

## Project Structure (`Day 3/`)

```text
Day 3/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py                  # SQLite engine + FTS5 + Day 3 idempotent column migrations
│   ├── main.py                      # FastAPI web & JSON routes (Day 1–3)
│   ├── models.py                    # Document, Section, Chunk, Thread, Answer, PinnedSection
│   ├── parser.py                    # LegalDocumentParser (PyMuPDF & BeautifulSoup4)
│   ├── services/
│   │   ├── answer_service.py        # Grounded QA + Day 3 structured Answer persistence
│   │   ├── citation_service.py      # SQLite citation verification
│   │   ├── document_service.py      # Official corpus ingestion & SHA-256 verification
│   │   ├── evaluation_service.py    # 40-question dataset loader & DB integrity validator
│   │   ├── keyword_search_service.py# SQLite FTS5 BM25 keyword retrieval
│   │   ├── library_service.py       # Legal library tree browser & section detail retrieval
│   │   ├── retrieval_service.py     # Hybrid keyword + semantic fusion & reranking
│   │   ├── section_service.py       # Section lookup & document alias detection
│   │   ├── semantic_search_service.py # Local all-MiniLM-L6-v2 + FAISS IndexFlatIP
│   │   └── thread_service.py        # Matters, Q&A history, section pinning & research notes
│   ├── static/
│   │   └── style.css                # Navy/white UI theme + @media print stylesheet
│   └── templates/
│       ├── base.html                # Shared header nav (Console, Library, Matters, Corpus)
│       ├── document_view.html       # Full stored document & highlighted section anchor view
│       ├── index.html               # Research Console with Matter attachment & pinning
│       ├── library.html             # Expandable document/section tree browser
│       ├── matter_detail.html       # Matter workspace, Q&A history & pinned sections
│       ├── matters.html             # Matter list, creation form & delete modal
│       └── research_note.html       # Printable Matter Research Note (Print / Save as PDF)
├── data/
│   ├── evaluation/
│   │   └── evaluation_dataset.json  # 40-question evaluation benchmark
│   ├── processed/
│   │   └── import_report.json       # Generated DB/FAISS stored locally (gitignored)
│   └── raw/                         # Unmodified official MeitY / Gazette PDFs
├── docs/
│   └── architecture.md              # Architecture decisions (Day 1–Day 3)
├── scripts/
│   ├── import_corpus.py             # CLI corpus importer, FTS5 & FAISS builder
│   └── validate_evaluation_dataset.py # Dataset DB validation & optional live QA benchmark
├── tests/
│   ├── test_answer.py
│   ├── test_citations.py
│   ├── test_database.py
│   ├── test_evaluation_dataset.py   # Day 3: 40-question dataset validation
│   ├── test_grounded_answers.py
│   ├── test_keyword_search.py
│   ├── test_library_and_matters.py  # Day 3: Library, matters, pins, notes & restart persistence
│   ├── test_parser.py
│   ├── test_retrieval.py
│   └── test_semantic_search.py
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── README.md
└── requirements.txt
```

---

## Database Schema Changes (Day 3)

SQLAlchemy models (`app/models.py`) and idempotent SQLite migrations (`app/database.py` `_ensure_day3_sqlite_columns`) extend the Day 2 schema while keeping all 206 `sections`, `chunks`, and `sections_fts` records untouched:

- **`threads` table (extended):**
  - Added `description` (`TEXT`, nullable) for optional matter context.
  - Added `updated_at` (`DATETIME`) updated automatically when questions are answered or sections are pinned/unpinned.
  - `Thread.answers` and `Thread.pinned_sections` cascade deletes cleanly when a matter is deleted.
- **`answers` table (extended):**
  - Updated `thread_id` FK (`ON DELETE CASCADE`) and added `answered` (`BOOLEAN`), `status` (`VARCHAR(64)`), `warnings_json` (`TEXT`), `claims_json` (`TEXT`), `key_points_json` (`TEXT`), `closest_sections_json` (`TEXT`), and `evidence_note` (`TEXT`) so reopened matters preserve complete citation, passage quotation, warning, and refusal context across restarts.
- **`pinned_sections` table (new):**
  - `id` (`INTEGER PK`), `thread_id` (`FK -> threads.id ON DELETE CASCADE`), `section_id` (`FK -> sections.id ON DELETE CASCADE`), `note` (`TEXT`, nullable), `created_at` (`DATETIME`).
  - Enforces `UniqueConstraint("thread_id", "section_id", name="uq_thread_pinned_section")` to guarantee duplicate pin prevention.

---

## API Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status, document count (`13`), section count (`206`) |
| `GET` / `POST` | `/` and `/ask` | Research Console UI (supports optional `thread_id` attachment) |
| `POST` | `/api/ask` | Grounded QA JSON API (`{"question": "...", "thread_id": optional}`) |
| `GET` | `/library` | Interactive Legal Library Browser UI |
| `GET` | `/api/library` | Document metadata & expandable/filtered section tree (`?q=&document_id=`) |
| `GET` | `/documents/{document_id}` | Full Document Viewer with `#section-{id}` highlight anchors |
| `GET` | `/api/sections/{section_id}` | Complete verbatim section text & parent document provenance |
| `GET` / `POST` | `/matters` | Research Matters list & creation UI |
| `GET` | `/matters/{thread_id}` | Research Matter workspace UI (Q&A history + pinned sections) |
| `POST` | `/matters/{thread_id}/ask` | Submit & persist a question inside a matter (HTML UI) |
| `POST` | `/matters/{thread_id}/delete` | Delete a matter (HTML UI confirmation) |
| `GET` | `/matters/{thread_id}/note` | Printable Research Note UI (**Print / Save as PDF**) |
| `GET` / `POST` | `/api/threads` | List saved matters / create a new matter (`201`) |
| `GET` / `DELETE` | `/api/threads/{thread_id}` | Reopen matter with history & pins / delete matter |
| `POST` | `/api/threads/{thread_id}/ask` | Run grounded QA & save inside matter (`200`) |
| `POST` | `/api/threads/{thread_id}/pins` | Pin a corpus section (`201`, or `409` if duplicate) |
| `DELETE` | `/api/threads/{thread_id}/pins/{section_id}` | Unpin a section from a matter |
| `GET` | `/api/threads/{thread_id}/note` | JSON payload for printable research notes |

---

## Setup & Running the Application

1. Navigate to `Day 3`:
   ```powershell
   cd "lexcite-ai/Day 3"
   ```

2. Activate the virtual environment and install dependencies (if setting up fresh):
   ```powershell
   ..\.venv\Scripts\Activate.ps1
   # or create a fresh venv: python -m venv .venv && pip install -r requirements.txt
   ```

3. Build the SQLite database, FTS5 index, and FAISS vector index from official PDFs in `data/raw/`:
   ```powershell
   python scripts/import_corpus.py
   ```

4. Start the FastAPI + Jinja2 server:
   ```powershell
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

5. Open in your browser:
   - **Research Console:** http://127.0.0.1:8000/
   - **Legal Library Browser:** http://127.0.0.1:8000/library
   - **Research Matters:** http://127.0.0.1:8000/matters
   - **Swagger API Docs:** http://127.0.0.1:8000/docs

---

## User Workflows

### Using the Legal Library Browser
1. Open **Legal Library** (`/library`).
2. Use the search bar to filter by section/rule number (e.g. `43`, `3A`), statutory heading (`safeguards`), or keywords, or choose a specific Act/Rule from the document filter dropdown.
3. Click any document card header to expand or collapse its section tree (or use **Expand All / Collapse All**).
4. Click any section or rule to load its complete stored statutory text, parent document metadata, source URL, and **Open Full Document** link.

### Creating & Managing Research Matters (Threads)
1. Open **Research Matters** (`/matters`), enter a **Matter Name** and optional **Description**, and click **Create Matter**.
2. Inside the matter workspace (`/matters/{id}`), submit legal questions via **Ask & Save**, or select the matter in the **Save Q&A to Research Matter** dropdown on `/` (**Research Console**).
3. Each question, grounded answer, commencement warning, quoted support passage, and verified citation is stored chronologically in SQLite and reloads automatically after restarts.
4. Click **Delete Matter** and confirm in the modal to permanently remove a matter and its thread-scoped history/pins.

### Pinning & Unpinning Sections
1. Pin any section from:
   - the **Pin Section to Research Matter** control in `/library`,
   - the **Verified Citations** panel on `/` (**Research Console**), or
   - any **Preserved Citations** card inside `/matters/{id}`.
2. Duplicate pins of the same section in the same matter are blocked cleanly (`409 Conflict` / inline warning).
3. View all pinned sections in the right sidebar of `/matters/{id}` or click **Unpin** to remove one.

### Exporting Printable Research Notes
1. Open any matter (`/matters/{id}`) and click **Printable Research Note** (or open `/matters/{id}/note`).
2. Review the formatted memo (LexCite AI header, research date, matter details, pinned statutory text, chronological Q&As, quoted passages, verified citations, and official source document table).
3. Click **Print / Save as PDF** (which uses browser print dialog and `@media print` styling to produce clean pages without navigation chrome).

---

## Evaluation Dataset Structure (`data/evaluation/evaluation_dataset.json`)

The dataset contains **40 questions** (`EVAL-01` to `EVAL-40`):
- **37 Supported Questions** across IT Act offences, penalties & compensation, intermediary obligations, confidentiality & privacy, consent, notice, personal data processing, Data Fiduciary obligations, Data Principal rights, personal data breach provisions, and related rules.
- **3 Unsupported / Corpus-Gap Questions** (`EVAL-38` Section 43A missing from image-only 2008 Amendment PDF, `EVAL-39` cryptocurrency mining licensing, `EVAL-40` *Shreya Singhal* case law).

Each entry contains:
- `question_id`, `category`, `question`, `support_status` (`supported` | `unsupported`)
- `expected_document_id`, `expected_document`
- `expected_section_ids`, `expected_section_numbers`, `expected_headings`
- `relevance_explanation`

Run dataset corpus validation (and optional live `AnswerService` benchmark):
```powershell
python scripts/validate_evaluation_dataset.py
python scripts/validate_evaluation_dataset.py --run-qa
```

---

## Automated Tests & Verification Results

Run the full test suite from inside `Day 3/`:
```powershell
python -m pytest tests -v
```

### Observed Verification Results (Executed 2026-12-15)
- **Full `pytest` suite (`python -m pytest tests -v`):** **`55 passed, 0 failed, 0 skipped`**, covering all preserved Day 1/Day 2 tests, Day 3 library/matters/dataset tests, and regression tests for PRG/no-duplicate Q&A (`BUG-01`), cross-document plural/topical citations & DPDP breach-duty Act-vs-Rules comparison (`BUG-02`/`QA-26`), external-regulator/absent-statute refusal (`BUG-03`), operative summaries (`BUG-05`), British spelling (`BUG-06`), and hyphenated rule headings (`BUG-07`).
- **Corpus Integrity (`python scripts/import_corpus.py`):** `13` official documents imported, `206` sections indexed in SQLite FTS5 (`Rules 7, 11, 12, 14` untruncated headings verified), `364` chunks indexed in `data/processed/chunks.faiss`.
- **Evaluation Dataset Validation (`python scripts/validate_evaluation_dataset.py --run-qa`):**
  - Database link integrity: **`40/40` questions valid** (`37` supported, `3` unsupported, `49/49` verified section citations with `0` integrity errors).
  - Live `AnswerService` benchmark: **`37/37` supported citation hits** and **`3/3` unsupported refusals** (`40/40`).
- **Independent 44-Question QA & Browser Audit ([DAY3_QA_AND_ACCURACY_REPORT.md](docs/DAY3_QA_AND_ACCURACY_REPORT.md)):**
  - Supported answer rate improved from `26/28 (92.86%)` to **`28/28 (100.00%)`**; strict answer accuracy improved from `23/28 (82.14%)` to **`28/28 (100.00%)`**; unsupported refusal rate improved from `14/16 (87.50%)` to **`16/16 (100.00%)`**; citation database integrity **`45/45 (100.00%)`**.
- **Live Server & Chromium Verification:** Tested `/health`, `/`, `/library`, `/api/library`, `/api/sections/43`, `/matters`, `POST /matters/{id}/ask` (`303 See Other` PRG redirect), `/api/threads/{id}/pins` (`201` + `409` duplicate rejection + DOM updates without reload), opaque Delete Confirmation modal, single-chevron `<select>` controls (`31px`/`38px`), server restart persistence check, and `/matters/{id}/note` + `/api/threads/{id}/note` generation.

---

## Known Limitations
1. **Inherited Corpus Gaps:** The official MeitY IT (Amendment) Act, 2008 PDF (`document_id=7`) is an image-only scan with `0` parsed sections (no OCR), and IT Act `2000` (`document_id=1`) reflects the historical original enactment rather than a post-2008 consolidation. Historical version warnings and DPDP phased commencement notices remain displayed.
2. **No LLM API Dependency:** Answers remain strictly deterministic and extractive from retrieved SQLite text.
3. **Evaluation Dataset Scope:** The 40-question benchmark measures citation hit and refusal precision against this imported statutory corpus; multi-hop cross-document synthesis remains outside the single-answer extractive pipeline.
