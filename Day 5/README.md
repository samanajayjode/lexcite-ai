# LexCite AI — Release v1.0.0

**Cited Legal Research Assistant for Indian IT and Data Protection Law**

---

## 1. Project Overview

**LexCite AI** is an installable, local-first legal research web application designed for law-firm associates and compliance researchers working on Indian Information Technology and Personal Data Protection law. It answers statutory research questions strictly from an imported official statutory corpus stored in SQLite, retrieves candidate sections via hybrid **SQLite FTS5 BM25** keyword search and local **CPU Sentence Transformers + FAISS** vector similarity, validates every citation against database records, preserves original statutory wording, and honestly refuses out-of-scope or unsupported questions while displaying up to three closest stored sections strictly as reference.

---

## 2. Problem Statement

General-purpose AI tools frequently hallucinate Indian section numbers, confuse historical enactments with uncommenced or amended rules, cite non-existent statutory language, or fail to distinguish statutory duties from judicial commentary. Law-firm associates require a deterministic, verifiable workspace where:
- Every answer is anchored to exact stored statutory text and valid section links.
- Historical version limits and staggered Gazette commencement schedules are surfaced prominently.
- Unsupported queries, unparsed amendments, and external laws are refused transparently instead of filled from parametric memory.

---

## 3. Features

- **Grounded Statutory Research Console (`/`):** Extractive answers strictly separated from verbatim statutory quotes, per-claim passage attribution (`AnswerClaim`), and verified `#section-{id}` links.
- **Hybrid Legal Retrieval (`HybridRetrievalService`):** Weighted fusion (`0.4` SQLite FTS5 BM25 + `0.6` FAISS `IndexFlatIP` cosine similarity), multi-document routing, uncovered-clause retention for compound questions, regulated-entity consistency, and secondary citation pruning.
- **Citation Verification & Honest Refusal (`CitationService`):** Validates document existence, section existence, document-section pairing, non-empty text, and passage support; refuses out-of-scope/unimported/insufficient-evidence queries while returning up to 3 closest stored reference sections.
- **Interactive Legal Library Browser (`/library`):** Expandable/collapsible Act & Rule tree across all 13 imported instruments (`206` sections), section-number/keyword search, full original statutory text inspection, and metadata display.
- **Persistent Research Threads & Pinning (`/matters`, `/matters/{id}`):** Create client matters, save chronological Q&As with preserved warnings/citations, prevent duplicate Q&As via HTTP `303` PRG + submission tokens, pin/unpin sections with DB unique constraints (`409 Conflict` duplicate guard), delete via confirmation modal, and generate **Printable Research Notes** (`/matters/{id}/note`).
- **Live Evaluation Dashboard (`/evaluation`):** On-demand execution across the 40-question evaluation dataset (`POST /api/evaluation/run`, concurrency lock `409`), real-time progress polling, separate Citation Existence vs. Strict Citation Support metrics, filterable per-question inspection, and CSV/JSON export with spreadsheet formula neutralization.
- **Workspace Authentication & Security Hardening:** Salted `hashlib.scrypt` password hashing, HMAC-SHA256 signed `HttpOnly` `SameSite=Lax` sessions, session-bound CSRF tokens across HTML forms and JS APIs, admin-only PDF upload validation (`POST /api/documents/upload`), input bounds, and HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `CSP`, `Cache-Control: no-store`).

---

## 4. Supported Legal Corpus

Preloaded across **13 official documents**, **206 parsed sections/rules**, **364 text chunks**, **206 SQLite FTS5 entries**, and **364 FAISS vectors**:

1. **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)** — `98` sections (`it_act_2000.pdf`; historical enactment notice displayed).
2. **Digital Personal Data Protection Act, 2023 (Act No. 22 of 2023)** — `45` sections + `The Schedule` (`dpdp_act_2023.pdf`; phased `G.S.R. 843(E)` notices displayed).
3. **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021** — `25` rules/appendices/schedule (`it_rules_2021_updated_2026_02_26.pdf`, consolidated as on `10.02.2026` incorporating Corrigendum `G.S.R. 148(E)`).
4. **Digital Personal Data Protection Rules, 2025 (`G.S.R. 846(E)`)** — `30` English rules + `First Schedule` through `Seventh Schedule` (`dpdp_rules_2025.pdf`; Rule 1 staggered commencement notices displayed).
5. **Gazette Amendments, Corrigenda, Notifications & Orders (Separate Instruments):**
   - `G.S.R. 148(E)` IT Rules Amendment 2026 Corrigendum (`26.02.2026`)
   - `G.S.R. 788(E)` IT Act Commencement Notification (`17.10.2000`)
   - `Act No. 10 of 2009` IT (Amendment) Act, 2008 (`image_only_unparsed`, `0` parsed sections)
   - `S.O. 4720(E)` IT Act First Schedule Amendment (`26.09.2022`)
   - `Act No. 18 of 2023` Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (`Serial 32`, eff. `30.11.2023`)
   - `S.O. 4745(E)` Jan Vishwas IT Act Commencement Notification (`31.10.2023`)
   - `G.S.R. 843(E)` DPDP Act Commencement Notification (`13.11.2025`)
   - `G.S.R. 892(E)` DPDP Rules Corrigendum (`10.12.2025`)
   - `S.O. 5458(E)` DPDP (Removal of Difficulties) Order, 2026 (`05.10.2026`)

---

## 5. Technology Stack

- **Backend & Web Framework:** Python `3.13`, FastAPI (`0.168.0`), Starlette (`1.10.0`), Uvicorn (`0.56.0`), Jinja2 (`3.1.6`), Pydantic
- **Persistence & Keyword Search:** SQLAlchemy `2.1.10` + SQLite (`PRAGMA foreign_keys=ON`) + SQLite FTS5 (`porter unicode61`, BM25)
- **Semantic Retrieval:** `sentence-transformers==6.3.0` (`sentence-transformers/all-MiniLM-L6-v2`), PyTorch CPU (`torch==2.15.0+cpu`), `faiss-cpu==1.16.1` (`IndexFlatIP`)
- **Document Parsing & HTTP Client:** PyMuPDF (`pymupdf`), BeautifulSoup4 (`beautifulsoup4`), `httpx2` + `truststore`
- **Frontend:** Server-rendered Jinja2 templates + Bootstrap `5.3.3` + custom law-firm CSS (`app/static/style.css`)
- **Security:** Python stdlib `hashlib.scrypt`, HMAC-SHA256 signed cookies/CSRF tokens, MIME/magic-byte upload validation
- **Testing & Packaging:** `pytest==9.2.0`, Docker (`python:3.13-slim` + `libgomp1`), Docker Compose

---

## 6. System Architecture

```text
app/
├── main.py                        # FastAPI app, security headers middleware, auth/CSRF-protected HTML & JSON routes
├── config.py                      # Environment-driven Settings dataclass (paths, retrieval weights, auth/upload limits)
├── database.py                    # SQLAlchemy engine, FTS5 DDL, idempotent Day 3/4 schema extensions, session helpers
├── models.py                      # Document, Section, Chunk, Thread, Answer, PinnedSection, EvaluationRun/Result, User
├── parser.py                      # Strategy-based PDF & HTML statutory parser (IT Act, DPDP Act/Rules, IT Rules, Gazette)
├── services/
│   ├── auth_service.py            # scrypt password hashing, HMAC session cookies, CSRF tokens, open-redirect & auth guards
│   ├── upload_security.py         # Admin PDF upload filename sanitization, traversal blocks, %PDF- magic & size validation
│   ├── document_service.py        # SHA-256 idempotent ingestion, chunking, official corpus importer
│   ├── keyword_search_service.py  # SQLite FTS5 indexing & BM25 score normalization
│   ├── semantic_search_service.py # Lazy-loaded all-MiniLM-L6-v2 embeddings & FAISS IndexFlatIP persistence
│   ├── retrieval_service.py       # Hybrid fusion (0.4 keyword + 0.6 semantic), document filtering, section deduplication
│   ├── section_service.py         # Exact section lookup, Schedule aliases, multi-document & absent-statute detection
│   ├── citation_service.py        # Strict SQLite verification & canonical /documents/{id}#section-{id} links
│   ├── answer_service.py          # Extractive grounded QA, clause alignment, Schedule cross-refs, honest refusals
│   ├── library_service.py         # Hierarchical library tree, filtered search, verbatim section provenance retrieval
│   ├── thread_service.py          # Persistent matters, chronological Q&A, duplicate-safe pins, printable research notes
│   └── evaluation_service.py      # 40-question benchmark runner, metrics computation, CSV formula-safe export
├── templates/                     # login.html, index.html, library.html, matters.html, matter_detail.html,
│                                  # document_view.html, research_note.html, evaluation.html, base.html
└── static/style.css               # Responsive print-safe Navy & White UI styles + modal opacity styling
```

---

## 7. System Requirements

- **Docker Deployment (Recommended):**
  - Windows 10/11 (Docker Desktop with WSL 2), macOS, or Linux (`x86_64` / `amd64`)
  - Docker Engine `24+` with Docker Compose v2+ (`docker compose`)
  - At least `4 GB` RAM (`6 GB+` recommended for Docker Desktop) and ~`3.5 GB` free disk space
  - Internet connectivity during `docker compose build` to install Python dependencies and download/cache `sentence-transformers/all-MiniLM-L6-v2` into the image seed cache (subsequent restarts run offline from persistent volumes).
- **Local Python Virtual Environment (Alternative):**
  - Python `3.11+` (verified on Python `3.13.5`), packages from `requirements.txt`

---

## 8. Docker Installation

From inside the project/release root directory (containing `Dockerfile` and `docker-compose.yml`):

1. **(Optional) Create local `.env` from `.env.example`:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to set a strong `SECRET_KEY` (or supply `LEXCITE_ADMIN_USERNAME` / `LEXCITE_ADMIN_PASSWORD` for initial bootstrap). Never commit `.env` or real passwords to Git.

2. **Validate the Compose configuration:**
   ```powershell
   docker compose config --quiet
   ```

---

## 9. One-Command Startup

Build and start LexCite AI in detached mode:

```powershell
docker compose up --build -d
```

Check container status until it shows `healthy`:

```powershell
docker compose ps
docker compose logs -f --tail=50
```

On first startup (`docker-entrypoint.sh`):
- Initializes named persistent volumes `lexcite_processed`, `lexcite_raw`, and `lexcite_models`.
- Copies the pre-seeded SQLite corpus (`13` documents, `206` sections, `364` chunks, `206` FTS5 entries), FAISS index (`364` vectors), and cached `all-MiniLM-L6-v2` model into persistent volumes without re-downloading on restarts.
- On container restarts, verifies SQLite schema and FAISS alignment idempotently without overwriting user accounts, threads, pins, or evaluation runs.

---

## 10. Browser Access

Once `docker compose ps` shows `healthy`:
- **Sign In:** http://localhost:8000/login
- **Research Console:** http://localhost:8000/
- **Legal Library Browser:** http://localhost:8000/library
- **Research Matters:** http://localhost:8000/matters
- **Evaluation Dashboard:** http://localhost:8000/evaluation
- **Public Health Endpoint:** http://localhost:8000/health

*(Swagger `/docs`, `/redoc`, and `/openapi.json` are disabled `404` when `APP_ENV=production` and `DEBUG=false`.)*

---

## 11. Login and Account Configuration

LexCite AI ships **zero default passwords or pre-seeded administrator accounts**. Provision accounts before signing in:

- **Option A — Interactive CLI inside the running container (Recommended):**
  ```powershell
  docker compose exec lexcite-ai python scripts/create_user.py --username <your_username> --role admin
  ```
  Prompts securely for a password (`8`–`128` chars) and stores only a salted `scrypt` hash (`N=16384, r=8, p=1`). Supports `--role associate` or `--role admin` and `--update-password`.
- **Option B — One-time environment variable bootstrap:**
  Set `LEXCITE_ADMIN_USERNAME` and `LEXCITE_ADMIN_PASSWORD` in `.env` before `docker compose up --build -d`. When the `users` table is empty, startup creates that single `admin` account and ignores the variables once users exist.

---

## 12. Environment Variables

| Variable | Default (`docker-compose.yml` / `.env.example`) | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `LexCite AI` | Display title across UI and printable Research Notes |
| `APP_ENV` | `production` | Disables `/docs`, `/redoc`, `/openapi.json` when `production` and `DEBUG=false` |
| `DEBUG` | `false` | Suppresses debug tracebacks in production |
| `SECRET_KEY` | *(empty)* | HMAC key for cookies & CSRF tokens (auto-generates random runtime key in `data/processed/.session_secret` if blank) |
| `SESSION_COOKIE_SECURE` | `auto` | Adds `Secure` cookie flag when `true` or HTTPS/`X-Forwarded-Proto: https` detected (`false` for HTTP localhost) |
| `SESSION_MAX_AGE_SECONDS` | `28800` | Signed session duration in seconds (`8` hours) |
| `LEXCITE_ADMIN_USERNAME` / `LEXCITE_ADMIN_PASSWORD` / `LEXCITE_ADMIN_FULL_NAME` | *(empty)* | Optional first-time admin account bootstrap when `users` is empty |
| `DATABASE_URL` | `sqlite:////app/data/processed/lexcite.db` | SQLite database path |
| `RAW_DATA_DIR` / `PROCESSED_DATA_DIR` | `/app/data/raw` / `/app/data/processed` | Persistent directories for PDFs, SQLite DB, and FAISS index |
| `FAISS_INDEX_PATH` / `FAISS_META_PATH` | `/app/data/processed/chunks.faiss` / `chunks_meta.json` | Persisted FAISS vector index and chunk mapping metadata |
| `EMBEDDING_MODEL_NAME` | `sentence-transformers/all-MiniLM-L6-v2` | Local SentenceTransformer model identifier |
| `HF_HOME` / `SENTENCE_TRANSFORMERS_HOME` | `/app/models` | Local HuggingFace / SentenceTransformer cache directory |
| `LLM_API_ENDPOINT` / `LLM_API_KEY` | *(empty)* | Optional future external LLM endpoint fields (unused in deterministic extractive mode) |
| `HYBRID_KEYWORD_WEIGHT` / `HYBRID_SEMANTIC_WEIGHT` | `0.4` / `0.6` | Hybrid FTS5 BM25 + semantic cosine weights |
| `RETRIEVAL_TOP_K` / `RETRIEVAL_CANDIDATE_K` | `5` / `15` | Final retrieval depth and candidate pool size |
| `EVIDENCE_MIN_HYBRID_SCORE` / `MIN_KEYWORD_SCORE` / `MIN_SEMANTIC_SCORE` / `MIN_QUERY_TERM_OVERLAP` | `0.28` / `0.15` / `0.42` / `0.25` | Multi-signal evidence sufficiency gates |
| `MAX_UPLOAD_SIZE_MB` / `MAX_QUESTION_LENGTH` / `MAX_SEARCH_QUERY_LENGTH` | `25` / `2000` / `300` | Admin PDF upload ceiling and API input bounds |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Container bind address and published host port |

---

## 13. LLM Endpoint Configuration

LexCite AI runs **100% deterministically without an external LLM API key**. All answers are extratively synthesized from retrieved database passages (`AnswerService`). `LLM_API_ENDPOINT` and `LLM_API_KEY` exist in `.env.example` solely as optional placeholders for future external integration and should remain blank in standard offline/local deployments.

---

## 14. Embedding Model Configuration

- Uses CPU-only `sentence-transformers/all-MiniLM-L6-v2` (`384`-dimensional normalized embeddings indexed in `FAISS IndexFlatIP`).
- During `docker compose build`, the model weights are cached into `/app/seed/models` and copied into the `lexcite_models` volume on first start.
- For **local host runs** (`uvicorn app.main:app`) from an unzipped release without an existing `models/` cache, the first semantic query or `import_corpus.py` run requires internet access once to download `sentence-transformers/all-MiniLM-L6-v2` into `HF_HOME` (`./models`). Subsequent runs load purely from local cache.

---

## 15. Legal Document Library Usage

- Navigate to **Legal Library** (`/library`) to browse all `13` acts, rules, amendments, corrigenda, notifications, and orders in an expandable tree (`Expand All` / `Collapse All`).
- Filter by document dropdown or search by section number (e.g., `43`, `3A`), heading keywords, or FTS5 terms (`safeguards`, `breach`).
- Click any section node to load its complete verbatim SQLite text, source page reference (`PDF pp. ...`), parent document metadata, and direct document-viewer anchor link (`/documents/{doc_id}#section-{section_id}`).
- Administrators (`role="admin"`) can upload additional single-extension `.pdf` statutory instruments via `POST /api/documents/upload` (validated by `%PDF-` signature, extension, path containment, and size ceiling).

---

## 16. Research Threads and Pinning

- Open **Research Matters** (`/matters`) to create a client matter (`POST /matters` or `/api/threads`).
- Submit questions inside a matter (`Ask & Save` uses HTTP `303` Post/Redirect/Get + `submission_id` deduplication) to record chronological Q&A history together with verified citations, quoted supporting passages, and commencement/historical warnings.
- Pin key provisions from the Research Console, Legal Library, or Matter workspace (`POST /api/threads/{id}/pins`; duplicate pins return `409 Conflict` enforced at both API and SQLite constraint layers) and unpin cleanly (`DELETE /api/threads/{id}/pins/{section_id}`).
- Click **Printable Note** (`/matters/{id}/note`) to open a print-formatted research memo supporting browser **Print / Save as PDF**.

---

## 17. Citation and Refusal Behaviour

- **Citation Verification:** Every cited section passes `CitationService.validate_section()` verifying database existence, document ownership, section-number match, allowed candidate membership, and non-empty text before rendering `/documents/{document_id}#section-{section_id}` links.
- **Historical & Phased Commencement Warnings:** Queries matching the original IT Act 2000 surface `Historical Version Warning`; DPDP Act/Rules queries surface `G.S.R. 843(E)` / `Rule 1` phased commencement warnings (and `S.O. 5458(E)` / `G.S.R. 892(E)` cross-references where relevant).
- **Honest Refusals:** Case law (`Shreya Singhal`, Supreme/High Court), external regulators (`SEBI`, `GDPR`, `IPC`, `BNS`), unimported statutes (`Digital India Act`), missing amendments (`Section 43A`), or unrelated topics (`cryptocurrency mining`) return `answered=false` with status `out_of_scope`, `not_found`, or `insufficient_evidence`, `0` citations, and up to `3` closest stored provisions labeled strictly as **reference only**.

---

## 18. Evaluation Benchmark

Verified latest test and benchmark metrics across the final Day 5 Stage 2/3 codebase:

- **Automated Test Suite (`python -m pytest tests -v`):** **`68 passed, 0 failed, 0 skipped`**
- **40-Question Evaluation Dataset (`scripts/validate_evaluation_dataset.py --run-qa` & Docker Run #4):**
  - Dataset integrity: **`40/40` valid** (`37` supported, `3` unsupported, `49` expected citations)
  - Supported answer accuracy: **`37/37` (`100.0%`)**
  - Unsupported refusal rate: **`3/3` (`100.0%`)**
  - Citation existence accuracy: **`50/50` (`100.0%`)**
  - Strict citation support / precision: **`49/50` (`98.0%`)**
  - Expected section recall: **`49/49` (`100.0%`)**
  - Retrieval@5: **`80.95%` macro** / **`93.88%`** (`46/49`) on 40-Q top-5 retrieval; **`18.57%`** Precision@5 on 44-Q QA / **`25.41%`** (`46/181`) on 40-Q
  - Average live Docker evaluation latency: **`67.76 ms`**
- **44-Question Independent QA Audit (`data/evaluation/qa_audit_dataset.json`):**
  - Supported answers: **`28/28` (`100.0%`)** (`18/28` strict exact set matches)
  - Unsupported refusals: **`16/16` (`100.0%`)**
  - Citation existence accuracy: **`47/47` (`100.0%`)**
  - Strict citation support: **`33/47` (`70.21%`)**
  - Retrieval@5: **`80.95%` macro** (`78.79%` micro, `26/33`), **`18.57%` Precision@5** (`26/140`)
- **Corpus & Index Counts:** **`13` documents**, **`206` sections**, **`364` chunks**, **`206` FTS5 entries**, **`364` FAISS vectors** (`PRAGMA integrity_check = ok`).
- **Day 5 Audit Reports (`docs/`):** [DAY5_MANUAL_LEGAL_AUDIT.md](docs/DAY5_MANUAL_LEGAL_AUDIT.md), [DAY5_MANUAL_LEGAL_AUDIT.json](docs/DAY5_MANUAL_LEGAL_AUDIT.json), [DAY5_FINAL_LEGAL_VERIFICATION.md](docs/DAY5_FINAL_LEGAL_VERIFICATION.md).

---

## 19. Database Backup

Back up the live SQLite database cleanly from the running container without stopping it:

```powershell
docker compose cp lexcite-ai:/app/data/processed/lexcite.db ./lexcite_backup.db
```

Verify backup integrity locally:

```powershell
python -c "import sqlite3; c=sqlite3.connect('lexcite_backup.db'); print(c.execute('PRAGMA integrity_check').fetchone()[0])"
```

---

## 20. Troubleshooting

- **Cannot sign in on first boot ("No user accounts provisioned yet"):** Run `docker compose exec lexcite-ai python scripts/create_user.py --username <name> --role admin`.
- **Port `8000` already in use:** Set `PORT=8001` in `.env` and restart with `docker compose up -d`, then visit `http://localhost:8001`.
- **Swagger `/docs` returns `404`:** Expected when `APP_ENV=production` and `DEBUG=false`.
- **Docker build transient HuggingFace DNS error (`Name or service not known`):** Verify Docker Desktop WSL 2 internet connectivity and retry `docker compose up --build -d`.
- **Windows CRLF line endings on `docker-entrypoint.sh`:** Handled automatically during image build via `sed -i 's/\r$//'`.

---

## 21. Shutdown

Stop the container gracefully while preserving all persistent Docker volumes (`lexcite_processed`, `lexcite_raw`, `lexcite_models`):

```powershell
docker compose stop
```

Or stop and remove the container/network while **preserving persistent data volumes**:

```powershell
docker compose down
```

Restart later without losing matters, pins, accounts, or evaluation runs:

```powershell
docker compose up -d
```

---

## 22. Uninstallation

To stop the container AND permanently delete all persistent volumes (database, user accounts, research matters, cached models):

```powershell
docker compose down -v
docker rmi lexcite-ai:day4
```

---

## 23. Known Limitations

1. **Image-Only Scanned IT (Amendment) Act, 2008 (`doc_id=7`):** Official MeitY PDF lacks an embedded text layer (`0` parsed sections; OCR is excluded). Sections added in 2008 (such as `Section 43A`) are not fabricated and trigger honest refusals; `it_act_2000.pdf` remains the Historical Original Enactment with warnings.
2. **Non-Redlined Separate Amendment Instruments:** `Jan Vishwas Act, 2023 Serial 32` (`doc_id=9`) and `S.O. 5458(E)` Removal of Difficulties Order (`doc_id=13`) are stored as separate documents with cross-warnings rather than inline redlines.
3. **Minor PDF Layout Tail Bleeds:** Stored SQLite text for IT Act `Section 47`, IT Rules `Rule 7`, and IT Rules `Rule 10` preserves adjacent chapter/part header lines at section ends; `Jan Vishwas Serial 32` retains preceding `Serial 31` tail lines at the top of page 60.
4. **`EVAL-37` & Multi-Citation Precision:** `EVAL-37` includes genuinely cross-referenced Level I `Rule 11` alongside expected `Rule 9` & `Rule 10` (`49/50 = 98%` strict support); 44-Q QA audit strict precision is `70.21%` (`33/47`) due to companion Schedules/adjacent clauses.
5. **No External LLM Synthesis:** Answers are deterministic and extractive; complex multi-statute synthesis beyond retrieved clauses must be reviewed directly by a practitioner.
6. **Human Legal Sign-Off Pending:** Machine citation verification (`DAY5_FINAL_LEGAL_VERIFICATION.md`) is complete, while formal human practitioner sign-off remains pending.
7. **Clean-Machine Installation Verification Pending:** Packaged release ZIP (`LexCite-AI-v1.0.0.zip`) awaits standalone clean-machine installation testing (Stage 5).

---

## 24. Security Considerations

- **No Default Credentials or Hardcoded Secrets:** Never commit `.env`, `.session_secret`, `*.key`, `*.pem`, or live databases containing `users` rows. Always configure a strong `SECRET_KEY` and `SESSION_COOKIE_SECURE=true` when deploying behind an HTTPS reverse proxy or VPN.
- **CSRF & Cookie Protections:** Session cookies use `HttpOnly`, `SameSite=Lax`, and HMAC-SHA256 verification; all mutating forms and JS endpoints require valid CSRF tokens.
- **Upload & Export Controls:** `POST /api/documents/upload` requires `admin` role, `.pdf` extension, `%PDF-` signature, size limit, and canonical directory containment; CSV exports neutralize spreadsheet formula prefixes.
- **Confidentiality:** Restrict network access beyond `localhost` using TLS termination and firm firewall/VPN controls when storing privileged client research matters.
