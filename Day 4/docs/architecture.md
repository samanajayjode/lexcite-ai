# LexCite AI — Day 1 Architecture Decisions

## 1. Scope & Grounding Principles (Day 1)
LexCite AI is a cited legal research assistant scoped exclusively to four Indian statutory instruments:
1. **Information Technology Act, 2000** (`Act No. 21 of 2000`)
2. **Digital Personal Data Protection Act, 2023** (`Act No. 22 of 2023`)
3. **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021** (updated as on `10.02.2026`)
4. **Digital Personal Data Protection Rules, 2025** (`G.S.R. 846(E)`, notified `13 November 2025`)

Case law, judicial opinions, external legal advice, and statutes outside this scope are intentionally excluded. Day 1 operates completely locally with **zero external LLM API keys** and no vector database dependencies.

---

## 2. Corpus Provenance & Immutability
- Official PDFs are fetched exclusively from Government of India sources (`meity.gov.in`) via `scripts/import_corpus.py` and stored unmodified in `data/raw/`.
- Each imported file is verified via SHA-256 checksum (`Document.checksum`), which enforces idempotent ingestion and guarantees source integrity.
- **Document-specific provenance notes:**
  - `it_act_2000.pdf` (`itbill2000.pdf`) is the historical original 9 June 2000 enacted Gazette PDF from MeitY (commenced `17.10.2000` vide `G.S.R. 788(E)`), NOT current consolidated law. Post-2008 amendments (Section 43A, removal of INR 1 crore cap in Section 43) and Jan Vishwas Act, 2023 amendments are stored as separate amendment/commencement records rather than fabricating a consolidated Act. India Code's consolidated bitstream (`A2000-21.pdf`) failed TLS handshake (`TLSV1_UNRECOGNIZED_NAME` / `SEC_E_ILLEGAL_MESSAGE`) during automated retrieval, and MeitY's separate IT (Amendment) Act, 2008 PDF (`it_amendment_act_2008.pdf`) is an image-only scan without an embedded text layer (`processing_status="image_only_unparsed"`).
  - `it_rules_2021_consolidated.pdf` (10.02.2026) is preserved untouched in `data/raw/`. Corrigendum `G.S.R. 148(E)` (`26.02.2026`) is stored as a separate `Corrigendum` document (`it_rules_corrigendum_2026_02_26.pdf`), and MeitY's official updated consolidation incorporating `G.S.R. 148(E)` (`it_rules_2021_updated_2026_02_26.pdf`) is ingested for active IT Rules queries.
  - **Dependency note (`httpx2`):** `starlette 1.10.0` (required by `fastapi 0.168.0`) uses `httpx2` (`2.18.1`, with `httpcore2==2.18.1` and `truststore==0.10.5`) for `TestClient` and emits a `StarletteDeprecationWarning` if falling back to `httpx`. `httpx2` also leverages Windows `truststore` for Government of India (`egazette.gov.in`) TLS certificate validation.
  - `dpdp_rules_2025.pdf` preserves the staggered commencement schedule in Rule 1 (`on publication`, `1 year`, `18 months`).
  - `dpdp_act_2023.pdf` specifies commencement by Central Government notification under Section 1(2).

---

## 3. Document-Specific Legal Parsing (`app/parser.py`)
Indian statutory PDFs vary significantly in Gazette layout, so `LegalDocumentParser` selects a strategy per document (`it_act`, `dpdp_act`, `it_rules`, `dpdp_rules`, `generic_pdf`, `html`):
- **`dpdp_act`:** Gazette PDFs place section headings in alternating margin columns (left margin `x0 < 108` on even pages, right margin `x0 > 475` on odd pages). Using PyMuPDF's coordinate blocks (`get_text("blocks")`), marginal headings are matched vertically (`y0` proximity) to the corresponding section start while stripping Gazette running headers (`THE GAZETTE OF INDIA EXTRAORDINARY`, `[PART II—`, `SEC. 1]`) and statutory cross-reference citations (`45 of 1860`).
- **`dpdp_rules`:** The official Gazette PDF (`G.S.R. 846(E)`) is bilingual (Hindi on pages 1–23, English notification starting on page 24). The parser automatically locates the English notification start page, records a warning noting skipped Hindi pages, and splits Rules `1`–`23` plus `First Schedule` through `Seventh Schedule`.
- **`it_rules`:** Handles consolidated amendment bracket markers (e.g., `1[3A.`, `1[4A.`) and em-dash rule headings while preventing wrapped 4-digit years (e.g., `2013.`) from splitting active sections.
- **`it_act` & Schedules:** Transitions into dedicated Schedule/Appendix sections (`The First Schedule`, `First Schedule`, etc.) when schedule headings appear so numbered schedule items (`1.`, `2.`, `3.`) never collide with statutory sections `1`–`94` or Rules `1`–`23`.
- **HTML support:** BeautifulSoup4 extracts semantic `<section data-section="...">` blocks or heading/paragraph structures with HTML fragment source locations.

---

## 4. Relational Schema (`app/models.py`)
SQLAlchemy 2.0 + SQLite (`PRAGMA foreign_keys=ON`):
- `documents`: Official metadata, source URL, authority, publication date, version/commencement notes, file path, unique SHA-256 `checksum`, processing status.
- `sections`: Foreign-key linked to `documents.id` (`ON DELETE CASCADE`), unique `(document_id, section_number)`, indexed `(document_id, section_number)`, storing `heading`, `full_text`, `page_number`, and `source_location`.
- `chunks`: Paragraph-aware section chunks (`section_id`, `chunk_index`, `content`, `token_count`) preparing the schema for future hybrid retrieval without altering Day 1 behavior.
- `threads` & `answers`: Audit trail storing submitted research questions, extractive answers, and JSON-serialized verified citations.

---

## 5. Grounded QA & Citation Validation (`app/services/`)
1. **Intent & Scope Check (`AnswerService`):** Rejects empty input and out-of-scope queries (case law, foreign statutes, non-IT Indian codes).
2. **Retrieval (`SectionService`):** Matches target document aliases and exact section/rule numbers (e.g., `Section 43`), or ranks stored sections by deterministic lexical overlap when no section number is specified.
3. **Citation Validation (`CitationService`):** Every retrieved `Section` is verified against SQLite for existence, document match, section number match, and non-empty text before building `/documents/{document_id}#section-{section_id}` links.
4. **Extractive Answering:** Composes the summary strictly from stored `full_text` and extracted clauses, accompanied by a verbatim Source Text Viewer and explicit refusal states when a document or section is absent.

---

## 6. Day 3 Extensions (Library Browser, Research Threads, Section Pinning, Research Notes & Evaluation Dataset)
- **Database Schema Extensions (`app/models.py`, `app/database.py`):**
  - Extended `threads` with optional `description` and `updated_at` timestamps and changed `answers.thread_id` / `Thread.answers` to cascade on matter deletion.
  - Extended `answers` with structured state (`answered`, `status`, `warnings_json`, `claims_json`, `key_points_json`, `closest_sections_json`, `evidence_note`) so reopened research threads preserve exact citations, quoted passages, commencement warnings, and refusal diagnostics across restarts.
  - Added `pinned_sections` (`id`, `thread_id`, `section_id`, `note`, `created_at`) with `UniqueConstraint("thread_id", "section_id", name="uq_thread_pinned_section")` to enforce duplicate pin prevention at the SQLite layer as well as in `ThreadService`.
  - Added idempotent `ALTER TABLE` column checks in `init_db()` (`_ensure_day3_sqlite_columns`) so pre-existing Day 2 SQLite databases upgrade cleanly without data loss.
- **Services (`app/services/`):**
  - `LibraryService` (`library_service.py`): Builds expandable document-to-section trees directly from SQLite, combines exact section-number/heading matching with `KeywordSearchService` (FTS5 BM25), and retrieves full verbatim statutory text + provenance metadata.
  - `ThreadService` (`thread_service.py`): Manages matter CRUD, thread-scoped Q&A via the existing `AnswerService`, chronological history serialization, duplicate-safe section pinning (`DuplicatePinError`), unpinning, and print-ready `build_research_note()` payloads.
  - `EvaluationService` (`evaluation_service.py`): Loads the 40-question evaluation benchmark (`data/evaluation/evaluation_dataset.json`) and validates every expected `document_id`, `section_id`, `section_number`, and unsupported corpus-gap claim against SQLite.
