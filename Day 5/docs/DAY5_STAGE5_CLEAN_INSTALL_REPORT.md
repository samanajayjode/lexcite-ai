# LexCite AI — Day 5, Stage 5: Clean Installation Testing Report

**Release Under Test:** `Day 4/LexCite-AI-v1.0.0.zip`  
**Test Date:** 2026-12-17  
**Status:** **PASSED (All 16 Functional Checks + Integrity & Isolation Checks Verified)**  
**Human Legal Review / Formal Sign-Off:** Pending / Not Performed in Stage 5

---

## 1. Test Environment & Isolation Setup

- **Host OS:** Windows 11
- **Docker Engine:** `Docker version 29.10.1, build c48360f`
- **Docker Compose:** `Docker Compose version v5.8.1`
- **Container Base Image:** `python:3.13-slim` + `libgomp1`
- **Isolated Extraction Directory:** `Day 4/clean_install_test/LexCite-AI-v1.0.0/` *(removed after test completion; original `Day 1/`, `Day 2/`, `Day 3/`, and `Day 4/` files left untouched)*
- **Isolated Compose Project & Container:**
  - Compose Project Name: `lexcite_clean_test`
  - Image Tag: `lexcite-ai:clean-install-test`
  - Container Name: `lexcite-ai-clean-test`
  - Host Port: `8001` (`0.0.0.0:8001->8000/tcp`)
  - Isolated Volumes: `lexcite_clean_test_lexcite_models`, `lexcite_clean_test_lexcite_processed`, `lexcite_clean_test_lexcite_raw`
  - Side-by-Side Override File (`Day 4/clean_install_test/docker-compose.test-override.yml`, outside the extracted release): used strictly so `lexcite-ai-clean-test` could run concurrently without stopping, modifying, or colliding with the existing production container `lexcite-ai` (`lexcite-ai:day4`) on port `8000`.

---

## 2. Phase 1 — Checksum Verification & Extraction

| Check | Result | Recorded Evidence |
| :--- | :---: | :--- |
| SHA-256 Checksum Match | **PASS** | `Get-FileHash -Algorithm SHA256 LexCite-AI-v1.0.0.zip` matched `LexCite-AI-v1.0.0.zip.sha256`: `0cb9697912f326a795db1304319655192fca4488ba884adaa27229df2ec6e83f` |
| Archive Extraction (`LexCite-AI-v1.0.0.zip`) | **PASS** | Extracted `86` files under `clean_install_test/LexCite-AI-v1.0.0/` (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`, `.gitignore`, `docker-entrypoint.sh`, `requirements.txt`, `README.md`, `CHANGELOG.md`, `app/`, `scripts/`, `tests/`, `docs/`, `data/raw/`, `data/evaluation/`, `data/processed/`) |

---

## 3. Phase 2 — Independent Zero-Cache Docker Build & Startup

| Check | Result | Recorded Evidence |
| :--- | :---: | :--- |
| Clean Image Build (`docker compose build --no-cache`) | **PASS** | Built from extracted `LexCite-AI-v1.0.0/` in `5m 51s` (`exit code 0`). Image build installed `libgomp1`, `requirements.txt`, downloaded `sentence-transformers/all-MiniLM-L6-v2` into `/app/seed/models`, ran `scripts/import_corpus.py`, and asserted `Verified build seed corpus: 13 206 364 206 364` |
| Container Startup & Health (`docker compose up -d`) | **PASS** | `lexcite-ai-clean-test` reached `Up 17 seconds (healthy)` on `0.0.0.0:8001->8000/tcp`. Entrypoint seeded cached embedding model and clean SQLite/FAISS files into fresh `lexcite_clean_test_*` volumes |
| Live Container Non-Interference | **PASS** | Existing `lexcite-ai` (`lexcite-ai:day4`, port `8000`, `day4_lexcite_*` volumes) remained `Up About an hour (healthy)` throughout and returned HTTP `200` on `http://localhost:8000/health` |

---

## 4. Phase 3 — Functional & Browser Verification Results

All 16 checklist items were executed against the running isolated container at `http://localhost:8001`:

| # | Functional Test Case | Status | Actual Observed Output |
| :-: | :--- | :---: | :--- |
| 1 | Docker image build from extracted release | **PASS** | Zero-cache build completed cleanly (`exit 0`, seed verification `13 206 364 206 364`) |
| 2 | Container starts & becomes healthy | **PASS** | `lexcite-ai-clean-test` status `Up 17 seconds (healthy)` |
| 3 | `GET /health` responds successfully | **PASS** | HTTP `200`: `{"status":"ok","app":"LexCite AI","documents":13,"sections":206}` |
| 4 | Login page loads & protects root routes | **PASS** | Anonymous `GET /` returned `303 -> /login`; `GET /login` returned `200` with `Workspace Sign In` form, `No user accounts provisioned yet` notice, `/static/style.css` (`200`), and zero browser console/asset errors (verified visually via Playwright at `1280x800` and `450x818`; `/login` screenshot withheld by browser harness sensitive-page policy) |
| 5 | Admin provisioning via README CLI (`scripts/create_user.py`) | **PASS** | `docker exec lexcite-ai-clean-test python scripts/create_user.py --username qa_clean_admin --role admin ...` exited `0` (`Created user 'qa_clean_admin' (id=1, role=admin).`) |
| 6 | Login & Logout workflow | **PASS** | CSRF-protected `POST /login` returned `303 -> /`, `GET /api/auth/me` returned `200` (`qa_clean_admin`), `POST /logout` returned `303 -> /login?logged_out=1`, and subsequent `GET /api/auth/me` returned `401` |
| 7 | Supported IT Act question (`Section 43`) | **PASS** | Query `"What does Section 43 of the Information Technology Act, 2000 deal with?"` -> `answered=true`, `status="answered"`, citation `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` `Section 43` (`/documents/1#section-43`), `Document` anchor `id="section-43"` verified (`200`), and `Historical Version Warning` preserved |
| 8 | Supported DPDP Act question (`Section 6`) | **PASS** | Query `"What is consent under Section 6 of the DPDP Act?"` -> `answered=true`, `status="answered"`, citation `Digital Personal Data Protection Act, 2023` `Section 6` (`/documents/2#section-104`), and `Phased Commencement Warning (G.S.R. 843(E))` surfaced |
| 9 | Supported DPDP Rules question (`Rule 6` / safeguards) | **PASS** | Query `"What safeguards are required to protect personal data and prevent a personal data breach?"` -> `answered=true`, `Rule 6` (`/documents/4#section-174`) ranked first alongside `Rule 7` (`/documents/4#section-175`) and `DPDP Act` `Section 8` (`/documents/2#section-106`), with `Rule 1(4)` & `G.S.R. 843(E)` commencement warnings |
| 10 | Unsupported question refused cleanly | **PASS** | Query `"Are cryptocurrency mining licences and proof-of-work tax incentives regulated under these Acts?"` -> `answered=false`, `status="insufficient_evidence"`, `0` citations |
| 11 | Closest relevant sections shown on refusal | **PASS** | Returned `3` reference-only sections: `IT Act 2000 Sec 28`, `DPDP Rules 2025 Rule 5`, `IT Act 2000 Sec 21` |
| 12 | Research matter creation & saved Q&A | **PASS** | `POST /api/threads` (`201`, `thread_id=2`), `POST /api/threads/2/ask` (`200`, `saved_answer_id=10`, DPDP Rules `Rule 7` cited) |
| 13 | Persistence across container restart | **PASS** | Ran `docker compose ... restart`; post-restart `/health` returned `200`, re-authenticated `/matters/2`, `/api/threads/2/note`, and `/api/evaluation/runs/2` retained `1` saved matter Q&A, `1` pinned section, and `evaluation_run_id=2` |
| 14 | Section pinning & duplicate prevention | **PASS** | `POST /api/threads/2/pins` (`section_id=175`) returned `201`; duplicate pin returned `409 Conflict` |
| 15 | Printable Research Note & Library access | **PASS** | `GET /matters/2/note` returned `200` containing matter title and saved Q&A; `GET /api/library?q=safeguards` returned `200` with matching sections |
| 16 | Evaluation Dashboard & 40-question run | **PASS** | `GET /evaluation` returned `200`; `POST /api/evaluation/run` returned `202` and completed Run `#2` cleanly (`40` total, `37/37` supported, `3/3` refusals, `50/50` citation existence, `49/50 = 98.0%` strict citation support, `49/49 = 100.0%` expected section recall, `77.06 ms` avg latency); CSV export returned `200` |

---

## 5. Phase 4 — Database & FAISS Data Integrity

### Pre-Test Clean State (Immediately After Initial Startup, Before User Provisioning)
- `PRAGMA integrity_check`: `ok`
- Row counts in `/app/data/processed/lexcite.db`:
  - `documents`: `13`
  - `sections`: `206`
  - `chunks`: `364`
  - `sections_fts`: `206`
  - `users`: `0` *(zero leaked/default accounts)*
  - `threads`: `0` *(zero leaked research threads)*
  - `answers`: `0` *(zero leaked Q&A records)*
  - `pinned_sections`: `0`
  - `evaluation_runs`: `0`
  - `evaluation_results`: `0`
- FTS5 Match Query (`SELECT COUNT(*) FROM sections_fts WHERE sections_fts MATCH 'breach'`): `12` hits
- FAISS Index (`/app/data/processed/chunks.faiss` + `chunks_meta.json`): `ntotal = 364`, `dimension = 384`, `meta_items = 364`

### Post-Restart Integrity State (After Functional Tests + `docker compose restart`)
- `PRAGMA integrity_check`: `ok`
- `documents`: `13`, `sections`: `206`, `chunks`: `364`, `sections_fts`: `206`, `fts_hits_breach`: `12`
- `faiss`: `ntotal = 364`, `dimension = 384`, `meta_items = 364`
- Persisted test state verified after restart: `users=1`, `threads=2`, `answers=10`, `pinned_sections=2`, `evaluation_runs=2`, `evaluation_results=80`.

---

## 6. Post-Test Cleanup & Host Preservation

- Executed `docker compose -p lexcite_clean_test -f LexCite-AI-v1.0.0/docker-compose.yml -f docker-compose.test-override.yml down -v` and removed temporary image `lexcite-ai:clean-install-test` and temporary directory `Day 4/clean_install_test/`.
- Confirmed `docker ps` shows only the original `lexcite-ai` container (`lexcite-ai:day4`, `Up About an hour (healthy)`, port `8000`) and `docker volume ls` shows only `day4_lexcite_models`, `day4_lexcite_processed`, and `day4_lexcite_raw`.
- Original `Day 1/`, `Day 2/`, `Day 3/`, and `Day 4/` application files and host SQLite database remain untouched.

---

## 7. Observations & Remaining Limitations

1. **Side-by-Side Container Naming:** `docker-compose.yml` pins `image: lexcite-ai:day4` and `container_name: lexcite-ai`. On a standalone clean machine with no prior `lexcite-ai` container, `docker compose up --build -d` works directly without changes; running a second concurrent copy on the same host requires an external override file for `container_name`, `image`, and `PORT`.
2. **Environment-Variable Bootstrap Path (`LEXCITE_ADMIN_*`):** Stage 5 validated admin creation via `scripts/create_user.py` (README Option A); Option B (`LEXCITE_ADMIN_USERNAME` / `LEXCITE_ADMIN_PASSWORD` in `.env`) was verified in Stage 4 unit/regression tests rather than re-tested separately in this container run.
3. **Authenticated Browser Screenshots:** Browser verification confirmed `/login` and `/health` visually with zero console or static-asset errors (`http://localhost:8001`); screenshots of `/login` are withheld by browser harness sensitive-page policy, and all authenticated workflows (QA, matters, pinning, notes, evaluation) were exercised end-to-end against live HTTP routes on port `8001`.
4. **Known Corpus/Legal Limitations Preserved:** As documented in `README.md`, `it_amendment_act_2008.pdf` (`doc_id=7`) remains an image-only scan (`0` parsed sections), and formal human practitioner sign-off has not been performed.
