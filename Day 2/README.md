# LexCite AI

**Cited Legal Research Assistant for Indian IT and Data Protection Law (Day 2 — Hybrid Retrieval, Grounded Answers & Honest Refusal)**

LexCite AI is a local-first legal research web application built for law-firm associates. It combines exact statutory lookup, SQLite FTS5 BM25 keyword retrieval, and local FAISS semantic search (`sentence-transformers/all-MiniLM-L6-v2`) to answer questions strictly from its imported official Government of India corpus, verify every citation against SQLite, distinguish grounded explanations from verbatim statutory text, and refuse unsupported questions with up to three verified closest sections—without requiring an external LLM API key.

---

## Day 2 Features Implemented
- **Day 1 Preserved (`app/parser.py`, `app/database.py`, `scripts/import_corpus.py`):**
  - Imports and SHA-256 verifies official Government of India PDFs into `data/raw/`, preserving original files, amendment notes, corrigenda (`G.S.R. 148(E)`, `G.S.R. 892(E)`), Removal of Difficulties Order (`S.O. 5458(E)`), and phased commencement warnings (`G.S.R. 788(E)`, `G.S.R. 843(E)`, Rule 1).
- **SQLite FTS5 Keyword Retrieval (`app/services/keyword_search_service.py`):**
  - Parameterized full-text search across `sections_fts` (`porter unicode61` tokenizer) with column-weighted BM25 ranking (`section_number` 8.0, `heading` 5.0, `full_text` 1.0), monotonic BM25 score normalization, and conversational filler filtering.
- **Local Semantic Retrieval (`app/services/semantic_search_service.py`):**
  - Lazy-loaded CPU `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")` embeddings normalized and indexed in FAISS `IndexFlatIP`, persisted to `data/processed/chunks.faiss` and `data/processed/chunks_meta.json`, reusing unchanged chunk vectors across rebuilds.
- **Hybrid Retrieval & Ranking (`app/services/retrieval_service.py`):**
  - Combines FTS5 keyword scores and FAISS cosine similarity scores at the section level (`hybrid_score = 0.4 * keyword_score + 0.6 * semantic_score`, configurable), retaining the highest-scoring chunk as supporting passage evidence and deduplicating multi-chunk sections.
- **Grounded Answer Generation & Evidence Sufficiency (`app/services/answer_service.py`):**
  - Preserves exact section/rule lookup (including conversational phrasing such as *"What does Section 43 of the Information Technology Act cover?"*) and routes topical queries through hybrid retrieval.
  - Enforces multi-signal evidence sufficiency (hybrid/keyword/semantic score gates, non-empty text, citation validity, and substantive topic/semantic relevance) rather than trusting retrieval scores alone.
  - Explicitly distinguishes grounded explanations and per-claim passage attributions (`AnswerClaim`) from verbatim statutory clauses (`key_points`) and full stored text (`#source-text-viewer`).
  - Refuses unsupported queries honestly (`answered=False`, `citations=[]`) and displays up to three verified closest relevant sections as reference only (`closest_sections`).
- **Strict Citation Verification (`app/services/citation_service.py`):**
  - Verifies that the target document exists, section exists, document and section match, stored text is non-empty, and (for retrieved answers) the citation belongs to retrieved evidence, returning `/documents/{document_id}#section-{section_id}` deep links.

---

## Technology Stack
- **Language:** Python 3.11+ (verified on Python 3.13.5)
- **Web Framework & Server:** FastAPI, Uvicorn, Jinja2, python-multipart
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Database & Full-Text Search:** SQLAlchemy 2.1, SQLite, SQLite FTS5 (BM25)
- **Local Embeddings & Vector Index:** Sentence Transformers (`all-MiniLM-L6-v2`), PyTorch (CPU-only `torch==2.15.0+cpu`), FAISS (`faiss-cpu==1.16.1`), NumPy
- **Document Parsing:** PyMuPDF (`pymupdf`), BeautifulSoup4 (`beautifulsoup4`)
- **HTTP & Testing:** `httpx`, `httpx2`, `requests`, `pytest`

---

## Prerequisites
- **Python 3.11 or higher**
- **Git** (optional for local execution; required for version control)

---

## Installation Steps

1. Navigate to the `Day 2` project directory:
   ```powershell
   cd "lexcite-ai/Day 2"
   ```

2. Create and activate a virtual environment (or activate the repository root `.venv` if already set up):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install all tested Day 2 dependencies (CPU-only PyTorch index is configured in `requirements.txt`):
   ```powershell
   pip install -r requirements.txt
   ```

---

## Environment Configuration

Copy `.env.example` to `.env` if you want to customize settings (no LLM API keys are required):
```powershell
Copy-Item .env.example .env
```

Configurable variables in `.env.example` / `app/config.py`:
- `APP_NAME`, `APP_ENV`, `DEBUG`
- `DATABASE_URL=sqlite:///./data/processed/lexcite.db`
- `RAW_DATA_DIR=data/raw`
- `PROCESSED_DATA_DIR=data/processed`
- `EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2`
- `FAISS_INDEX_PATH=data/processed/chunks.faiss`
- `FAISS_META_PATH=data/processed/chunks_meta.json`
- `HYBRID_KEYWORD_WEIGHT=0.4`
- `HYBRID_SEMANTIC_WEIGHT=0.6`
- `RETRIEVAL_TOP_K=5`
- `RETRIEVAL_CANDIDATE_K=15`
- `EVIDENCE_MIN_HYBRID_SCORE=0.28`
- `EVIDENCE_MIN_KEYWORD_SCORE=0.15`
- `EVIDENCE_MIN_SEMANTIC_SCORE=0.42`
- `EVIDENCE_MIN_QUERY_TERM_OVERLAP=0.25`
- `HOST=127.0.0.1`
- `PORT=8000`

---

## Database Setup & Building Retrieval Indexes

Run the corpus importer from inside `lexcite-ai/Day 2` to initialize SQLite tables, import official documents from `data/raw/`, parse sections/chunks, build the SQLite FTS5 index (`sections_fts`), and generate the FAISS vector index (`data/processed/chunks.faiss` and `data/processed/chunks_meta.json`):

```powershell
python scripts/import_corpus.py
```

Note: The first run downloads `sentence-transformers/all-MiniLM-L6-v2` into your local Hugging Face cache if not already cached. Import diagnostics are saved to `data/processed/import_report.json`.

---

## Running the Application

Start the FastAPI server with Uvicorn from inside `lexcite-ai/Day 2`:
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open in your browser:
- **Research Console:** http://127.0.0.1:8000/
- **Health Check:** http://127.0.0.1:8000/health
- **JSON QA API:** `POST http://127.0.0.1:8000/api/ask` (`{"question": "..."}`)

Sample verification queries:
- *What does Section 43 of the Information Technology Act cover?*
- *What safeguards are required to prevent a personal data breach?*
- *How must companies protect children personal data?*
- *Where can a user appeal a social media grievance decision?*

---

## Running Automated Tests

Execute the full `pytest` suite from inside `lexcite-ai/Day 2`:
```powershell
python -m pytest tests -v
```

---

## Known Limitations (Day 2)
1. **IT (Amendment) Act, 2008 is a Scanned Image-Only PDF (`0` Parsed Sections):** MeitY's downloaded 2008 Amendment Act PDF has no embedded text layer and no OCR is performed. Post-2008 amendments (such as Section 43A or removal of the INR 1 crore compensation cap in Section 43) are therefore not searchable in `data/raw/it_act_2000.pdf`, and queries about absent provisions like Section 43A are refused rather than guessed.
2. **IT Act, 2000 Original Enacted Text vs. India Code Consolidated PDF:** India Code's consolidated PDF (`https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf`) failed TLS handshake during automated retrieval (`TLSV1_UNRECOGNIZED_NAME` / `SEC_E_ILLEGAL_MESSAGE`). Every IT Act answer displays an explicit historical version warning disclosing that the 9 June 2000 original enactment is not current consolidated law.
3. **No LLM-Generated Answers Implemented Yet:** Answers are deterministic, extractive, and template-grounded strictly from retrieved statutory text and chunk passages. LexCite AI does not yet synthesize conversational explanations using an LLM.
4. **Staggered Commencement & Corrigenda:** Inclusion of a section in the DPDP Act, 2023 or DPDP Rules, 2025 does not guarantee it has commenced; applicable commencement dates (`G.S.R. 843(E)`, Rule 1) and separate Gazette orders/corrigenda (`S.O. 5458(E)`, `G.S.R. 892(E)`, `G.S.R. 148(E)`) are surfaced as notices alongside answers.
