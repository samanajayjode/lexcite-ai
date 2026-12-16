# LexCite AI

**Cited Legal Research Assistant for Indian IT and Data Protection Law (Day 4 — Packaging, Evaluation, Authentication, Security & Tests)**

LexCite AI is a local-first legal research web application built for law-firm associates. It answers questions strictly from its imported statutory corpus (**Information Technology Act, 2000**, **Digital Personal Data Protection Act, 2023**, **IT Rules, 2021**, **DPDP Rules, 2025**, and related Gazette notifications/amendments) using hybrid retrieval (**SQLite FTS5 BM25** + local CPU **`all-MiniLM-L6-v2` / `FAISS IndexFlatIP`**), verified SQLite citations, honest closest-section refusals, an interactive Legal Library Browser, persistent Research Threads (client matters), duplicate-safe Section Pinning, and print-ready Research Notes—with zero external LLM API keys required.

---

## Corpus Details

Pre-seeded from the official PDFs stored in `data/raw/` (`15` PDFs, **`13`** catalogued corpus instruments):
- **`13` legal documents**
- **`206` parsed sections / rules**
- **`364` text chunks**
- **`206` SQLite FTS5 entries** (`porter unicode61`)
- **`364` FAISS vectors** (`IndexFlatIP`, normalized `all-MiniLM-L6-v2` embeddings)

### Corpus Scope & Limitations
1. **Unsearchable Scanned Amendment (`document_id=7`):** The official MeitY *Information Technology (Amendment) Act, 2008* PDF is an image-only scan (`0` parsed sections; OCR is excluded). Sections added/substituted by the 2008 Act (such as `Section 43A`) are excluded rather than fabricated.
2. **Historical Enactment Warnings:** `Information Technology Act, 2000` (`document_id=1`) reflects the original 9 June 2000 enactment and displays `Historical Version Warning` notices; DPDP Act/Rules provisions display phased commencement notices (`G.S.R. 843(E)` and `Rule 1`).
3. **Authentication & Role Model:** Workspace routes and APIs (except `/health`, `/login`, and `/static/*`) require an authenticated session. No default administrator password is ever shipped or hardcoded; provision user accounts using `scripts/create_user.py` or non-empty `LEXCITE_ADMIN_USERNAME` and `LEXCITE_ADMIN_PASSWORD` environment variables during startup.

---

## System Requirements

### Option A — Docker One-Command Installation (Recommended)
- **OS:** Windows 10/11 (with Docker Desktop + WSL 2), macOS, or Linux (`x86_64` / `amd64`)
- **Docker:** Docker Engine `24+` and Docker Compose v2/v5 (`docker compose`) — verified on Docker `29.10.1` + Docker Compose `v5.8.1`
- **RAM & Disk:** At least `4 GB` RAM (recommended `6 GB+` for Docker Desktop) and ~`3.5 GB` free disk space for the Python + PyTorch CPU + FAISS image and persistent volumes
- **Network:** Required only once during `docker compose build` to install packages and cache `sentence-transformers/all-MiniLM-L6-v2`; container restarts and runtime operate cleanly from the cached volume

### Option B — Local Python Virtual Environment
- **Python:** `3.11+` (verified on Python `3.13.5`)
- **Dependencies:** Installed from `requirements.txt` (includes `--extra-index-url https://download.pytorch.org/whl/cpu`)

---

## Docker Installation & One-Command Startup

From inside the `Day 4/` folder:

1. **(Optional) Review configuration:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` only if you want to customize `PORT`, thresholds, or optional settings. Real credentials must **never** be committed to Git.

2. **One-command build & startup:**
   ```powershell
   docker compose up --build -d
   ```
   What happens automatically on startup (`docker-entrypoint.sh`):
   - Creates/attaches persistent named Docker volumes (`lexcite_processed`, `lexcite_raw`, `lexcite_models`).
   - On a fresh volume, initializes `/app/data/processed/lexcite.db` (`13` docs, `206` sections, `364` chunks, `206` FTS5 rows), `chunks.faiss` (`364` vectors), `chunks_meta.json`, `/app/data/raw/`, and the cached `all-MiniLM-L6-v2` model in `/app/models/`.
   - On container restarts or rebuilds with existing volumes, **preserves** the existing SQLite database, user research threads, and pinned sections without overwriting, verifying schema and FAISS consistency idempotently.

3. **Provision an initial workspace user (first-time setup):**
   LexCite AI **never creates default public credentials**. Before signing in for the first time on a fresh database volume, create an administrator or associate account inside the running container:
   ```powershell
   docker compose exec lexcite-ai python scripts/create_user.py --username law_admin --role admin
   ```
   Or supply `LEXCITE_ADMIN_USERNAME` and `LEXCITE_ADMIN_PASSWORD` in your local `.env` (untracked by Git) before running `docker compose up --build -d`.

4. **Verify container health & access in browser:**
   ```powershell
   docker compose ps
   ```
   Wait until status shows `healthy`, then open:
   - **Sign In:** http://localhost:8000/login
   - **Research Console:** http://localhost:8000/
   - **Legal Library Browser:** http://localhost:8000/library
   - **Research Matters:** http://localhost:8000/matters
   - **Evaluation Dashboard:** http://localhost:8000/evaluation
   - **Health Check JSON:** http://localhost:8000/health

---

## Container Operations, Backup & Shutdown

All commands below assume you are inside `Day 4/`:

| Action | Command | Notes |
| :--- | :--- | :--- |
| **Validate Compose config** | `docker compose config --quiet` | Exit code `0` confirms syntax |
| **Build image** | `docker compose build` | Builds `lexcite-ai:day4` cleanly |
| **One-command start** | `docker compose up --build -d` | Starts detached container at port `8000` |
| **Check container status** | `docker compose ps` | Shows `(healthy)` status & port binding |
| **View live logs** | `docker compose logs -f` (`--tail=50`) | Inspect startup entrypoint & HTTP logs |
| **Restart without data loss** | `docker compose restart` | Named volumes preserve DB, threads & pins |
| **Stop container cleanly** | `docker compose stop` | Stops container; keeps volumes & user data |
| **Stop & remove container only** | `docker compose down` | Removes container/network; preserves volumes |
| **Back up SQLite database** | `docker compose cp lexcite-ai:/app/data/processed/lexcite.db ./lexcite_backup.db` | Safe live copy from the running container |
| **Full uninstall (DESTRUCTIVE)** | `docker compose down -v` | Deletes container **and** persistent volumes |

> **Warning:** Only run `docker compose down -v` when you intentionally want to wipe all persistent research matters, pinned sections, and cached models. Normal stop (`docker compose stop` / `docker compose down`) preserves every volume.

---

## Environment & Model Configuration (`.env.example`)

| Variable | Default in Docker | Purpose |
| :--- | :--- | :--- |
| `APP_NAME` | `LexCite AI` | Display title in UI & Research Notes |
| `APP_ENV` | `production` | Disables `/docs`, `/redoc`, `/openapi.json` when `production` and `DEBUG=false` |
| `DEBUG` | `false` | Keeps stack traces hidden in production |
| `SECRET_KEY` | *(empty)* | HMAC signing key for session cookies and CSRF tokens (auto-generates random runtime key in `/app/data/processed/.session_secret` if unset) |
| `SESSION_COOKIE_SECURE` | `auto` | Sets `Secure` cookie attribute when `true` or HTTPS detected (`false` allows local `http://localhost:8000`) |
| `SESSION_MAX_AGE_SECONDS` | `28800` | Signed session lifetime in seconds (default 8 hours) |
| `LEXCITE_ADMIN_USERNAME` / `LEXCITE_ADMIN_PASSWORD` | *(empty)* | Optional one-time initial admin bootstrap env vars (only when `users` table is empty) |
| `MAX_UPLOAD_SIZE_MB` | `25` | Maximum permitted PDF upload size in megabytes |
| `DATABASE_URL` | `sqlite:////app/data/processed/lexcite.db` | Persistent SQLite database path |
| `RAW_DATA_DIR` | `/app/data/raw` | Persistent directory for official & uploaded legal PDFs |
| `PROCESSED_DATA_DIR` | `/app/data/processed` | Persistent directory for SQLite DB and FAISS files |
| `EMBEDDING_MODEL_NAME` | `sentence-transformers/all-MiniLM-L6-v2` | Local CPU SentenceTransformer model |
| `HF_HOME` / `SENTENCE_TRANSFORMERS_HOME` | `/app/models` | Persistent local embedding model cache directory |
| `FAISS_INDEX_PATH` | `/app/data/processed/chunks.faiss` | Persisted FAISS `IndexFlatIP` vector file |
| `FAISS_META_PATH` | `/app/data/processed/chunks_meta.json` | Chunk-to-section metadata mapping JSON |
| `LLM_API_ENDPOINT` / `LLM_API_KEY` | *(empty)* | Optional future external LLM configuration (not used in deterministic mode) |
| `HYBRID_KEYWORD_WEIGHT` / `HYBRID_SEMANTIC_WEIGHT` | `0.4` / `0.6` | Hybrid BM25 + cosine fusion weights |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Server bind address & exposed host port |

---

## Local Development Run (Without Docker)

```powershell
cd "lexcite-ai/Day 4"
..\.venv\Scripts\Activate.ps1
python scripts/import_corpus.py
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run tests and evaluation dataset verification:
```powershell
python -m pytest tests -v
python scripts/validate_evaluation_dataset.py --run-qa
```

---

## Key Features & Routes

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Public service status, document count (`13`), section count (`206`) |
| `GET` / `POST` | `/login`, `/logout`, `/api/auth/me` | Salted `scrypt` login, session cookie sign-out, authenticated profile |
| `POST` | `/api/documents/upload` | Admin-only CSRF-protected PDF upload & ingestion (`.pdf`, `%PDF-` signature, size cap, path traversal guard) |
| `GET` / `POST` | `/` and `/ask` | Research Console UI (supports optional `thread_id` attachment) |
| `POST` | `/api/ask` | Grounded QA JSON API (`{"question": "...", "thread_id": optional}`) |
| `GET` | `/library` | Interactive Legal Library Browser UI |
| `GET` | `/api/library` | Expandable/filtered document & section tree (`?q=&document_id=`) |
| `GET` | `/documents/{document_id}` | Full Document Viewer with `#section-{id}` highlight anchors |
| `GET` | `/api/sections/{section_id}` | Complete verbatim section text & parent document provenance |
| `GET` / `POST` | `/matters` | Research Matters list & creation UI |
| `GET` | `/matters/{thread_id}` | Research Matter workspace UI (Q&A history + pinned sections) |
| `POST` | `/matters/{thread_id}/ask` | PRG (`303 See Other`) grounded Q&A submission inside a matter |
| `POST` | `/matters/{thread_id}/delete` | Delete a matter via modal confirmation |
| `GET` | `/matters/{thread_id}/note` | Printable Research Note UI (**Print / Save as PDF**) |
| `GET` / `POST` / `DELETE` | `/api/threads*` | JSON API for matters, thread Q&A, duplicate-safe pins (`409`), and notes |
| `GET` | `/evaluation` | Live Evaluation Dashboard UI (does not auto-run on load) |
| `POST` | `/api/evaluation/run` | Start persisted 40-question benchmark run (`202`, or `409` if active) |
| `GET` | `/api/evaluation/status` | Live execution progress, active run state, and stored run history |
| `GET` | `/api/evaluation/runs` / `/runs/{id}` | List stored benchmark runs or retrieve full per-question results |
| `GET` | `/api/evaluation/runs/{id}/export` | Download benchmark report (`?format=json` or `?format=csv`) |

---

## Evaluation Dashboard

### Opening & Running the Benchmark
1. Open **http://localhost:8000/evaluation** (or click **Evaluation** in the top navigation bar). Opening the page loads persisted past runs from SQLite without auto-triggering a benchmark.
2. Click **Run Evaluation** (`POST /api/evaluation/run`) to evaluate all **40 questions** in `data/evaluation/evaluation_dataset.json` (`37` supported, `3` unsupported) through the live `AnswerService` + SQLite corpus without modifying any research threads (`persist=False`).
3. Watch live progress (`completed / 40`), status (`Running` / `Completed` / `Failed`), and completion timestamp; simultaneous clicks or API calls while a run is active are blocked cleanly (`409 Conflict`).
4. Alternatively run from CLI:
   ```powershell
   python scripts/validate_evaluation_dataset.py --run-qa
   # Or also save the run into SQLite:
   python scripts/validate_evaluation_dataset.py --run-qa --persist
   ```

### Metric Definitions (Computed Dynamically — Never Hardcoded)
- **Citation Existence Accuracy (%):** Emitted citations pointing to real `(document_id, section_id, section_number)` records with non-empty text in SQLite divided by total emitted citations.
- **Strict Citation Support (%):** Emitted citations that BOTH exist/ground in SQLite text **and** match the question's `expected_section_ids` (unsupported questions emitting any citation count as `0` supported) divided by total emitted citations.
- **Expected Section Recall (%):** Matched expected sections divided by total expected sections across supported questions.
- **Expected Section Precision (%):** Strictly supported citations divided by total emitted citations.
- **Supported Answer Accuracy (%):** Supported questions answered (`answered=True`) with valid corpus citations including at least one expected section.
- **Refusal Rate (%):** Unsupported questions properly refused (`answered=False` and `0` emitted citations).
- **Overall Accuracy (%):** `(correct_supported + correct_refusals) / total_questions`.
- **Average Response Latency (ms):** Mean per-question execution time across all 40 benchmark items.

### Inspecting Failed Questions & Exporting Results
- Use the table filter pills (**All**, **Supported**, **Unsupported**, **Passed**, **Failed**, **Citation Errors**) or the **Failed Questions** quick button and text search bar to isolate misses or non-expected secondary citations.
- Click **Inspect** on any row to expand the generated summary, expected sections, actual citations (with DB-existence & expected-support badges), quoted passages, **Missing Expected Sections**, and **Incorrect / Non-Supporting Citations**.
- Click **Export JSON** or **Export CSV** (`/api/evaluation/runs/{run_id}/export?format=json|csv`) to download metrics and all 40 per-question records.

---

## Troubleshooting

- **Port `8000` is already in use:** Set `PORT=8001` in `.env` (or `PORT=8001 docker compose up -d`) and visit `http://localhost:8001`.
- **Docker build fails on Windows path/permission:** Ensure Docker Desktop is running with WSL 2 enabled (`docker run hello-world` works) and run commands from inside `lexcite-ai/Day 4/`.
- **Swagger `/docs` returns `404` inside Docker:** Expected in production (`APP_ENV=production`, `DEBUG=false`). Set `APP_ENV=development` and `DEBUG=true` locally only if inspecting OpenAPI specs during development.
- **Line-ending error in `docker-entrypoint.sh`:** `Dockerfile` runs `sed -i 's/\r$//' /app/docker-entrypoint.sh` automatically during build so Windows CRLF checkouts still execute cleanly on Linux containers.

---

## Verified Test Results (Day 4 Stage 1–4)

- **Automated `pytest` suite (`python -m pytest tests -v`):** **`66 passed, 0 failed, 0 skipped`** (`0` warnings), covering password hashing (`scrypt`), login/logout lifecycle, CSRF enforcement, tamper/expiry detection, upload/path/input security, security headers, parser, SQLite FTS5, FAISS semantic search, hybrid retrieval, citation verification, honest refusals, Schedule cross-references, Research Matters/Pinning, and the Evaluation Dashboard.
- **40-Question Evaluation Benchmark (`python scripts/validate_evaluation_dataset.py --run-qa`):** **`40/40` integrity valid**, **`37/37` supported (`100.0%`)**, **`3/3` refusals (`100.0%`)**, **`50/50` citation existence (`100.0%`)**, **`45/50` strict citation support (`90.0%`)**, **`45/49` expected section recall (`91.84%`)**, **`90.0%` expected section precision**.
- **44-Question Independent QA Audit (`docs/day4_stage1_audit_results.json`):** `28/28 (100.00%)` strict answer accuracy, `44/44 (100.00%)` citation DB existence integrity, `16/16 (100.00%)` unsupported refusal rate, `Recall@5 = 80.95%` (`94.44%` across 24 topical queries).
- **Docker Build & Runtime Verification (Tested 2026-12-16):**
  - `docker compose config --quiet` -> exit `0`
  - `docker compose build` -> built `lexcite-ai:day4` (`python:3.13-slim`), seeded `(13 docs, 206 sections, 364 chunks, 206 FTS5 entries, 364 FAISS vectors)`
  - `docker compose up -d` & `docker compose ps` -> `healthy` on `0.0.0.0:8000->8000/tcp`; `GET /health` -> `200 OK`; `GET /docs` -> `404` (production mode); Chromium UI verified (`0` console errors, `0` failed requests); `docker compose restart` verified persistent matters, pins, corpus, and live FAISS search; `docker compose cp` backup verified `PRAGMA integrity_check = ok`.
