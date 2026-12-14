# LexCite AI

**Cited Legal Research Assistant for Indian IT and Data Protection Law (Day 1 — Corpus & Thin Slice)**

LexCite AI is a local-first legal research web application built for law-firm associates. It answers statutory research questions strictly from its imported official Government of India corpus, displays verbatim source text, and validates every citation against stored SQLite records—without external LLM API keys or fabricated legal provisions.

---

## Day 1 Features Implemented
- **Official Legal Corpus Acquisition (`scripts/import_corpus.py`):**
  - Imports and SHA-256 verifies official PDFs from MeitY and e-Gazette (`data/raw/`), preserving original files and distinguishing historical text, amended text, corrigenda, and phased commencement notifications:
    1. *Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)* (`98` parsed entries; historical original 9 June 2000 text, commenced `17.10.2000` vide `G.S.R. 788(E)`)
    2. *Digital Personal Data Protection Act, 2023* (`45` parsed entries; phased commencement per `G.S.R. 843(E)` on `13.11.2025`, `13.11.2026`, and `13.05.2027`)
    3. *Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021* (`25` parsed entries; consolidated `10.02.2026` `G.S.R. 120(E)` incorporating Corrigendum `G.S.R. 148(E)` dated `26.02.2026`, with original `10.02.2026` PDF preserved and `G.S.R. 148(E)` stored separately)
    4. *Digital Personal Data Protection Rules, 2025* (`G.S.R. 846(E)`, `30` parsed entries: Rules 1–23 + First through Seventh Schedules; staggered commencement)
    5. Separate amendment, corrigendum, order, and commencement records:
       - `G.S.R. 148(E)` IT Rules Corrigendum (`26.02.2026`)
       - `G.S.R. 788(E)` IT Act commencement (`17.10.2000`)
       - *IT (Amendment) Act, 2008* (scanned image-only PDF — **not searchable**, `0` parsed sections, unparsed)
       - `S.O. 4720(E)` First Schedule amendment (`26.09.2022`)
       - *Jan Vishwas (Amendment of Provisions) Act, 2023* IT Act provisions (Serial 32) + `S.O. 4745(E)` (`30.11.2023`)
       - `G.S.R. 843(E)` DPDP Act phased commencement (`13.11.2025`, `13.11.2026`, `13.05.2027`)
       - `G.S.R. 892(E)` DPDP Rules, 2025 Corrigendum (`10.12.2025`)
       - `S.O. 5458(E)` DPDP (Removal of Difficulties) Order, 2026 (`05.10.2026`)
- **Reusable PDF & HTML Section Parser (`app/parser.py`):**
  - Extracts section/rule numbers, headings, full statutory text, subsections/clauses, PDF page ranges, and source locations.
  - Handles multi-page sections (e.g., IT Act Section 43 across PDF pp. 15–16), marginal headings, bilingual Gazette PDFs, duplicate detection, and per-document `ParsingSummary` diagnostics.
- **Relational Legal Database (`app/database.py`, `app/models.py`):**
  - SQLite + SQLAlchemy 2.0 schema with `documents`, `sections`, `chunks`, `threads`, and `answers` tables, foreign keys, uniqueness constraints, and indexes.
- **Extractive QA & Citation Verification (`app/services/`):**
  - Deterministic question answering grounded strictly in retrieved SQLite sections.
  - `CitationService` validates every citation's existence, document match, section number, heading, and deep link (`/documents/{id}#section-{id}`).
  - Explicit refusal when a document, section, or scope is unsupported.
- **Navy & White Legal Research UI (`app/main.py`, `app/templates/`, `app/static/style.css`):**
  - FastAPI + Jinja2 + Bootstrap 5 dashboard with research query form, loading state, empty state, error/refusal state, answer summary panel, verified citation panel, and full Document Viewer.

---

## Technology Stack
- **Language:** Python 3.11+ (verified on Python 3.13.5)
- **Web Framework & Server:** FastAPI, Uvicorn, Jinja2, python-multipart
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Database & ORM:** SQLAlchemy 2.1, SQLite
- **Document Parsing:** PyMuPDF (`pymupdf`), BeautifulSoup4 (`beautifulsoup4`)
- **HTTP & Testing:** `httpx`, `httpx2`, `requests`, `pytest`

---

## Prerequisites
- **Python 3.11 or higher**
- **Git** (optional for local execution; required for version control)

---

## Installation Steps

1. Navigate to the Day 1 project root:
   ```powershell
   cd "lexcite-ai/Day 1"
   ```

2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install pinned dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## Environment Configuration

Copy `.env.example` to `.env` if you want to override defaults (no API keys are required for Day 1):
```powershell
Copy-Item .env.example .env
```

Default configuration values (`app/config.py`):
- `DATABASE_URL=sqlite:///./data/processed/lexcite.db`
- `RAW_DATA_DIR=data/raw`
- `PROCESSED_DATA_DIR=data/processed`
- `HOST=127.0.0.1`
- `PORT=8000`

---

## Database Setup & Importing Legal Documents

Run the corpus importer to initialize SQLite tables, verify/download official documents into `data/raw/`, parse sections, and store chunks in `data/processed/lexcite.db`:

```powershell
python scripts/import_corpus.py
```

To force re-downloading the official PDFs from MeitY:
```powershell
python scripts/import_corpus.py --force-download
```

Import diagnostics are also written to `data/processed/import_report.json`.

---

## Running the Application

Start the FastAPI server with Uvicorn:
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open in your browser:
- **Research Console:** http://127.0.0.1:8000/
- **Health Check:** http://127.0.0.1:8000/health

Test query to verify the Day 1 thin slice:
> *What does Section 43 of the Information Technology Act, 2000 address?*

---

## Running Automated Tests

Execute the `pytest` suite from inside `lexcite-ai/`:
```powershell
pytest tests -v
```

---

## Known Limitations (Day 1)
1. **IT Act, 2000 Original Enacted Text:** `data/raw/it_act_2000.pdf` is the official enacted Act No. 21 of 2000 (`9 June 2000`) from MeitY (`itbill2000.pdf`). India Code's consolidated PDF (`https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf`) failed TLS handshake (`TLSV1_UNRECOGNIZED_NAME` / `SEC_E_ILLEGAL_MESSAGE`) during automated retrieval, and MeitY's separate 2008 Amendment Act PDF is an image-only scan without an embedded text layer. Therefore, post-2008 amendments (such as Section 43A and removal of the INR 1 crore compensation cap in Section 43) are not present in the imported IT Act text.
2. **Staggered Commencement:** Appearance of a provision in the DPDP Act, 2023 or DPDP Rules, 2025 does not automatically mean every provision has commenced; consult the preserved Section 1 / Rule 1 commencement provisions and official Gazette notifications.
3. **Extractive QA Scope:** Day 1 uses deterministic section lookup and lexical matching rather than semantic embeddings or LLM synthesis (planned for later stages).
4. **No OCR:** Image-only scanned PDFs without a text layer cannot be parsed on Day 1.
