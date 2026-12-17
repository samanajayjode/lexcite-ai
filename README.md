# LexCite AI — Cited Legal Research Assistant for Indian IT & Data Protection Law

**Release Version:** `v1.0.0`  
**Release Archive:** [`Day 5/LexCite-AI-v1.0.0.zip`](Day%205/LexCite-AI-v1.0.0.zip)  
**SHA-256 Checksum:** `0cb9697912f326a795db1304319655192fca4488ba884adaa27229df2ec6e83f` ([`.sha256`](Day%205/LexCite-AI-v1.0.0.zip.sha256))  
**Deployment Scope:** Local-first Docker Desktop / Docker Engine application (no public cloud deployment is configured or claimed).

---

## 1. Project Overview

**LexCite AI** is an installable, citation-grounded legal research workspace built for law-firm associates and compliance analysts working on **Indian Information Technology and Personal Data Protection law**. It runs locally in Docker using a pre-seeded SQLite + FTS5 + CPU Sentence Transformers (`all-MiniLM-L6-v2`) + FAISS retrieval stack, answers questions exclusively from imported statutory text, validates every citation against stored database records, surfaces historical-version and commencement warnings, and refuses unsupported or out-of-scope questions instead of inventing provisions.

---

## 2. Problem Statement & Purpose

General-purpose AI assistants frequently fabricate Indian statutory section numbers, mix historical enactments with uncommenced or amended provisions, or present unverified summaries without source provenance. LexCite AI addresses these risks for statutory legal research by enforcing:
1. **Strict Corpus Grounding:** Every answer is synthesized extractively from retrieved SQLite passages with verbatim statutory wording kept distinct from summaries.
2. **Verified Section Anchors:** Citations are checked against stored document and section records before rendering direct `/documents/{document_id}#section-{section_id}` links.
3. **Version & Commencement Transparency:** Historical original-enactment notices (IT Act, 2000) and staggered Gazette commencement schedules (`G.S.R. 843(E)`, DPDP Rules `Rule 1`) are surfaced alongside answers.
4. **Honest Refusal Behaviour:** Missing provisions (e.g., 2008 IT Act amendments absent from the unparsed scanned PDF), case law, external statutes (`SEBI`, `GDPR`, `Digital India Act`), and unsupported queries are refused with zero fabricated citations and up to three closest stored reference sections.

---

## 3. Core Features

- **Grounded Research Console (`/`):** Extractive answers paired with per-claim source attribution, verbatim statutory quotes, clickable section links, and historical/commencement warnings.
- **Hybrid Legal Retrieval (`0.4` BM25 + `0.6` Cosine Similarity):** Combines SQLite FTS5 (`porter unicode61`) keyword ranking with local CPU `sentence-transformers/all-MiniLM-L6-v2` embeddings indexed in `FAISS IndexFlatIP`, plus multi-document routing, uncovered-clause retention, regulated-entity scoping, and secondary citation filtering.
- **Interactive Legal Library Browser (`/library`):** Expandable tree across all `13` official instruments (`206` parsed sections), search by section number or legal keywords, full stored text inspection, PDF page references, and administrator-only validated PDF upload (`POST /api/documents/upload`).
- **Persistent Research Matters & Pinning (`/matters`, `/matters/{id}`):** Matter-organized Q&A history preserved across restarts (`HTTP 303` Post/Redirect/Get duplicate guard), duplicate-safe section pinning (`409 Conflict` guard), delete confirmation modals, and **Printable Research Notes** (`/matters/{id}/note`).
- **Live Evaluation Dashboard (`/evaluation`):** On-demand execution of the 40-question evaluation benchmark (`POST /api/evaluation/run`), live progress polling, Citation Existence vs. Strict Support breakdown, per-question inspection, and formula-safe CSV/JSON export.
- **Workspace Authentication & Security:** Salted `hashlib.scrypt` password hashing, HMAC-SHA256 signed `HttpOnly` `SameSite=Lax` cookies, CSRF validation across HTML forms and API headers, and security headers (`CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`).

---

## 4. Technology Stack

- **Backend:** Python `3.13`, FastAPI (`0.168.0`), Starlette (`1.10.0`), Uvicorn (`0.56.0`), Jinja2 (`3.1.6`)
- **Database & Full-Text Search:** SQLite + SQLAlchemy (`2.1.10`) + SQLite FTS5 (`porter unicode61` BM25)
- **Embeddings & Vector Index:** `sentence-transformers==6.3.0` (`sentence-transformers/all-MiniLM-L6-v2`), PyTorch CPU (`torch==2.15.0+cpu`), `faiss-cpu==1.16.1` (`IndexFlatIP`)
- **PDF / HTML Parsing & HTTP:** PyMuPDF (`pymupdf`), BeautifulSoup4 (`beautifulsoup4`), `httpx2` + `truststore`
- **Frontend & Testing:** Server-rendered Jinja2 templates, Bootstrap `5.3.3`, custom CSS, `pytest==9.2.0`
- **Container Runtime:** Docker (`python:3.13-slim` + `libgomp1`), Docker Compose

---

## 5. Imported Legal Corpus Statistics

Preloaded across **`13` official documents**, **`206` parsed sections/rules**, **`364` chunks**, **`206` FTS5 entries**, and **`364` FAISS vectors**:

- **Primary Statutes & Rules:**
  - *Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)* — `98` sections (with Historical Version Warning)
  - *Digital Personal Data Protection Act, 2023 (Act No. 22 of 2023)* — `45` sections + `The Schedule`
  - *Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021* (consolidated as on 10.02.2026 incorporating `G.S.R. 148(E)`) — `25` rules/appendices/schedule
  - *Digital Personal Data Protection Rules, 2025 (`G.S.R. 846(E)`)* — `30` English rules + `First Schedule` through `Seventh Schedule`
- **Separate Gazette Notifications, Amendments, Corrigenda & Orders:**
  - `G.S.R. 148(E)` IT Rules Amendment Corrigendum (`26.02.2026`)
  - `G.S.R. 788(E)` IT Act Commencement Notification (`17.10.2000`)
  - `Act No. 10 of 2009` IT (Amendment) Act, 2008 (`image_only_unparsed`, `0` parsed sections)
  - `S.O. 4720(E)` IT Act First Schedule Amendment (`26.09.2022`)
  - `Act No. 18 of 2023` Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (`Serial 32`)
  - `S.O. 4745(E)` Jan Vishwas IT Act Commencement Notification (`31.10.2023`)
  - `G.S.R. 843(E)` DPDP Act Commencement Notification (`13.11.2025`)
  - `G.S.R. 892(E)` DPDP Rules Corrigendum (`10.12.2025`)
  - `S.O. 5458(E)` DPDP (Removal of Difficulties) Order, 2026 (`05.10.2026`)

---

## 6. Repository Structure

Each internship milestone is preserved in its own milestone directory on `main`:

```text
lexcite-ai/
├── README.md                              # Root project guide & quickstart (this file)
├── Day 1/                                 # Corpus ingestion, parser, SQLite schema & thin-slice prototype
├── Day 2/                                 # Hybrid FTS5 + FAISS retrieval, citation verification & refusal handling
├── Day 3/                                 # Legal Library browser, Research Matters, pinning, notes & 40-Q dataset
├── Day 4/                                 # Docker deployment, Evaluation Dashboard, auth, security & full test suite
└── Day 5/                                 # Final v1.0.0 release deliverables, audit reports & demo/submission docs
    ├── README.md                          # Complete v1.0.0 technical reference manual
    ├── CHANGELOG.md                       # Version history (0.1.0 through 1.0.0)
    ├── LexCite-AI-v1.0.0.zip              # Verified standalone v1.0.0 release archive (86 files)
    ├── LexCite-AI-v1.0.0.zip.sha256       # SHA-256 checksum for integrity verification
    ├── data/                              # 40-Q dataset, 44-Q QA audit dataset & Day 5 benchmark JSON/CSV
    └── docs/                              # Legal audits, final verification, clean-install report & demo docs
```

---

## 7. Quickstart: Clone, Verify, Extract, and Run Locally with Docker

### System Requirements
- Windows 10/11 (with **Docker Desktop** + WSL 2 backend), macOS, or Linux (`x86_64` / `amd64`)
- Docker Engine `24+` with Docker Compose v2+ (`docker compose`)
- At least `4 GB` RAM (`6 GB+` recommended for Docker Desktop) and ~`3.5 GB` free disk space
- Internet access during the initial `docker compose build` to install Python packages and cache `sentence-transformers/all-MiniLM-L6-v2` into the Docker image (subsequent container restarts run offline using persistent volumes)

### Step 1 — Clone the Repository
```powershell
git clone https://github.com/samanajayjode/lexcite-ai.git
Set-Location lexcite-ai
```

### Step 2 — Verify the Release ZIP Checksum
```powershell
Get-FileHash -Algorithm SHA256 ".\Day 5\LexCite-AI-v1.0.0.zip"
Get-Content ".\Day 5\LexCite-AI-v1.0.0.zip.sha256"
```
Expected SHA-256 hash:
```text
0cb9697912f326a795db1304319655192fca4488ba884adaa27229df2ec6e83f
```
*(Linux/macOS equivalent: `sha256sum -c "Day 5/LexCite-AI-v1.0.0.zip.sha256"`)*

### Step 3 — Extract the Release Archive
**Windows PowerShell:**
```powershell
New-Item -ItemType Directory -Force -Path ".\release" | Out-Null
tar -xf ".\Day 5\LexCite-AI-v1.0.0.zip" -C ".\release"
Set-Location ".\release\LexCite-AI-v1.0.0"
```
*(Alternative PowerShell command: `$ProgressPreference = 'SilentlyContinue'; Expand-Archive -Path ".\Day 5\LexCite-AI-v1.0.0.zip" -DestinationPath ".\release" -Force`)*

**macOS / Linux:**
```bash
mkdir -p ./release
unzip "Day 5/LexCite-AI-v1.0.0.zip" -d ./release
cd ./release/LexCite-AI-v1.0.0
```

Verify you are inside `release/LexCite-AI-v1.0.0/` (containing `Dockerfile`, `docker-compose.yml`, `.env.example`, `scripts/create_user.py`).

### Step 4 — Build and Start with Docker Compose
Optional configuration step (creates `.env` for custom `SECRET_KEY` or `PORT`):
```powershell
Copy-Item .env.example .env
```

Validate configuration, build the image, and start the container on default port `8000`:
```powershell
docker compose config --quiet
docker compose up --build -d
```

Monitor startup until `STATUS` shows `healthy`:
```powershell
docker compose ps
docker compose logs -f --tail=50
```

### Step 5 — Verify Health Endpoint
```powershell
Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:8000/health" | Select-Object -ExpandProperty Content
```
*(Or `curl http://localhost:8000/health` on macOS/Linux/Git Bash.)*

Expected JSON output:
```json
{"status":"ok","app":"LexCite AI","documents":13,"sections":206}
```

### Step 6 — Create an Administrator Account
LexCite AI ships **zero default passwords or pre-seeded user accounts**. Provision an admin user before signing in:

```powershell
docker compose exec lexcite-ai python scripts/create_user.py --username admin --role admin
```
When prompted, enter a password (`8`–`128` characters) and confirm it. Only a salted `hashlib.scrypt` digest is stored in SQLite.

*(Alternative headless bootstrap before first container start: set `LEXCITE_ADMIN_USERNAME` and `LEXCITE_ADMIN_PASSWORD` in `.env` prior to running `docker compose up --build -d`; this is evaluated only when the `users` table is empty.)*

### Step 7 — Log In & Use the Application
Open in your browser:
- **Login Page:** http://localhost:8000/login
- **Research Console:** http://localhost:8000/
- **Legal Library Browser:** http://localhost:8000/library
- **Research Matters:** http://localhost:8000/matters
- **Evaluation Dashboard:** http://localhost:8000/evaluation

*(Swagger `/docs`, `/redoc`, and `/openapi.json` return `404` by default in production configuration.)*

### Step 8 — Stop, Restart, and Clean Up
Stop without deleting persistent data (database, users, research matters, pins, cached model):
```powershell
docker compose stop
```
Stop and remove container/network while preserving persistent volumes (`lexcite_processed`, `lexcite_raw`, `lexcite_models`):
```powershell
docker compose down
```
Restart later with preserved data:
```powershell
docker compose up -d
```
Permanent uninstall (deletes all named volumes and image):
```powershell
docker compose down -v
docker rmi lexcite-ai:day4
```

---

## 8. Verified Evaluation & Test Results (`v1.0.0`)

- **Automated Test Suite (`pytest tests -v`):** **`68 passed, 0 failed, 0 skipped`**
- **40-Question Evaluation Dataset (`37` supported, `3` unsupported):**
  - Dataset integrity: **`40/40` valid**
  - Supported answer accuracy: **`37/37` (`100.0%`)**
  - Unsupported refusal rate: **`3/3` (`100.0%`)**
  - Citation existence accuracy: **`50/50` (`100.0%`)**
  - Strict citation support: **`49/50` (`98.0%`)**
  - Expected section recall: **`49/49` (`100.0%`)**
  - Average live Docker latency: **`67.76 ms`** (Stage 3 live Docker Run #4) / **`77.06 ms`** (Stage 5 clean-install Run #2)
- **44-Question Independent QA Audit:**
  - Supported answers: **`28/28` (`100.0%`)** (`18/28` strict exact citation-set matches)
  - Unsupported refusals: **`16/16` (`100.0%`)**
  - Citation existence accuracy: **`47/47` (`100.0%`)**
  - Strict citation support: **`33/47` (`70.21%`)**
  - Retrieval@5: **`80.95%` macro** / **`78.79%` micro**, **`18.57%` Precision@5**
- **Stage 5 Clean-Installation Verification:** **`16/16` functional & container-restart persistence checks PASS**, SQLite `PRAGMA integrity_check = ok`, `0` leaked private threads or default user accounts in the release database, and FAISS `364` vectors verified.

---

## 9. Known Limitations & Legal Disclaimer

1. **Formal Human Legal Practitioner Review Pending:** All accuracy, citation-support, and benchmark results reflect automated machine verification against the stored statutory database. Formal review and sign-off by a qualified Indian legal practitioner remain pending.
2. **Research Aid — Not Legal Advice:** Outputs are deterministic, extractive citations intended solely for internal statutory lookup. Case law, court judgments, and external regulatory regimes are excluded.
3. **Scanned IT (Amendment) Act, 2008 (`doc_id=7`):** The official MeitY 2008 Amendment PDF is an image-only scan without an embedded text layer (`0` parsed sections; OCR is excluded). Sections added in 2008 (such as `Section 43A`) trigger honest refusals, while `it_act_2000.pdf` carries a **Historical Original Enactment Only** warning.
4. **Separate Amendment & Order Instruments:** `Jan Vishwas Act, 2023 Serial 32` (`doc_id=9`) and `S.O. 5458(E)` Removal of Difficulties Order (`doc_id=13`) are stored as separate instruments with cross-warnings rather than inline redlines.
5. **Multi-Instance Docker Hosting:** `docker-compose.yml` defines a fixed `container_name: lexcite-ai` and `image: lexcite-ai:day4` for standard single-instance local use; running multiple concurrent containers on the same Docker host requires an external Compose override file.

---

## 10. Key Reports & Documentation Links

- **Release Manual (`v1.0.0`):** [`Day 5/README.md`](Day%205/README.md)
- **Changelog (`0.1.0` – `1.0.0`):** [`Day 5/CHANGELOG.md`](Day%205/CHANGELOG.md)
- **Manual Legal Accuracy Audit (Stage 1):** [`Day 5/docs/DAY5_MANUAL_LEGAL_AUDIT.md`](Day%205/docs/DAY5_MANUAL_LEGAL_AUDIT.md)
- **Final Machine Legal Verification (Stage 3):** [`Day 5/docs/DAY5_FINAL_LEGAL_VERIFICATION.md`](Day%205/docs/DAY5_FINAL_LEGAL_VERIFICATION.md)
- **Clean-Installation Test Report (Stage 5):** [`Day 5/docs/DAY5_STAGE5_CLEAN_INSTALL_REPORT.md`](Day%205/docs/DAY5_STAGE5_CLEAN_INSTALL_REPORT.md)
- **5–8 Minute Live Demo Script:** [`Day 5/docs/FINAL_DEMO_SCRIPT.md`](Day%205/docs/FINAL_DEMO_SCRIPT.md)
- **Final Submission Checklist:** [`Day 5/docs/FINAL_SUBMISSION_CHECKLIST.md`](Day%205/docs/FINAL_SUBMISSION_CHECKLIST.md)
- **Evaluated Benchmark Outputs:** [`Day 5/data/day5_evaluation_results.json`](Day%205/data/day5_evaluation_results.json) | [`Day 5/data/day5_evaluation_results.csv`](Day%205/data/day5_evaluation_results.csv)
