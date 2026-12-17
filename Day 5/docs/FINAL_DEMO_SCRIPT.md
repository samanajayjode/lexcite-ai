# LexCite AI — Final Live Demonstration Script (5–8 Minutes)

**Target Duration:** ~6 minutes 30 seconds (fits comfortably within 5–8 minutes)  
**Target Version:** `LexCite AI v1.0.0` (`Day 4/`)  
**Live Local URL:** `http://localhost:8000` *(or `http://localhost:8001` if running the isolated clean-install check)*

---

## Pre-Demo Environment Check (Before Presenting)

Verify the containerized application is running and healthy without exposing credentials on screen:

```powershell
docker compose ps
Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:8000/health" | Select-Object -ExpandProperty Content
```

Expected response:
`{"status":"ok","app":"LexCite AI","documents":13,"sections":206}`

Ensure a workspace account already exists (provisioned via `docker compose exec lexcite-ai python scripts/create_user.py --username <your_username> --role admin`) so sign-in takes seconds during the live session.

---

## Step-by-Step Live Walkthrough

### 1. Workspace Authentication & Security (`0:00 – 0:45`)
- **Action:** Open `http://localhost:8000/` in the browser. Point out that unauthenticated requests redirect immediately (`303`) to `/login`.
- **Action:** Sign in with your provisioned workspace account (no default public admin password ships with the release).
- **Talking Points:**
  - Authentication uses salted `hashlib.scrypt` password hashes, signed `HttpOnly` `SameSite=Lax` cookies, CSRF tokens across HTML forms and API headers, and non-root execution in Docker.

---

### 2. Search & Browse the Imported Legal Corpus (`0:45 – 1:30`)
- **Action:** Navigate to **Legal Library** (`/library`).
- **What to Show:**
  1. Show the `13` imported official documents (`206` parsed sections total), including the **IT Act, 2000**, **DPDP Act, 2023**, **IT Rules, 2021** (updated 26 Feb 2026), **DPDP Rules, 2025**, plus separate Gazette commencement notifications, corrigenda, `Jan Vishwas Act, 2023 Serial 32`, and the unparsed scanned `IT (Amendment) Act, 2008`.
  2. Type `safeguards` (or `43`) into the Library search bar to filter the expandable section tree.
  3. Click a matching section (e.g., `Rule 6 — Reasonable security safeguards`) to display its complete verbatim statutory text, PDF page location, and document viewer link in the inspection panel.

---

### 3. Ask an IT Act Question & Inspect Warnings (`1:30 – 2:15`)
- **Action:** Return to the **Research Console** (`/`) and submit:
  > `What does Section 43 of the Information Technology Act, 2000 deal with?`
- **What to Show:**
  - The concise extractive summary stays strictly separate from verbatim statutory quotes.
  - Highlight the **Historical Version Warning**: clearly states `it_act_2000.pdf` is the original June 2000 enactment (commenced 17 October 2000 vide `G.S.R. 788(E)`), not consolidated law, because the 2008 Amendment PDF is an unsearchable image scan (`0` parsed sections) and `Jan Vishwas Act, 2023` amendments are stored separately.

---

### 4. Ask a DPDP Act / Rules Question & Verify Exact Citations (`2:15 – 3:00`)
- **Action:** In the **Research Console**, submit:
  > `What safeguards are required to protect personal data and prevent a personal data breach?`
  *(Alternative follow-up if time allows: `"What is consent under Section 6 of the DPDP Act?"`)*
- **What to Show:**
  1. `DPDP Rules, 2025 — Rule 6 (Reasonable security safeguards)` ranks first, supported by `DPDP Rules, 2025 — Rule 7` and `DPDP Act, 2023 — Section 8`.
  2. Point out the **Commencement Warnings** (`Rule 1(4)` and `G.S.R. 843(E)` phased dates — noting future commencement vs. provisions already in force).
  3. **Click the primary citation link** (`/documents/4#section-174`) to open the **Document Viewer** anchored directly to exact stored statutory wording inside SQLite.

---

### 5. Demonstrate Honest Refusal for Unsupported Questions (`3:00 – 3:45`)
- **Action:** Return to `/` and ask a question outside the statutory corpus:
  > `Are cryptocurrency mining licences and proof-of-work tax incentives regulated under these Acts?`
  *(Or demonstrate missing 2008 text: `"What compensation does Section 43A of the IT Act prescribe?"`)*
- **What to Show:**
  - LexCite AI refuses honestly (`answered=false`, status `insufficient_evidence` or `not_found`), emits **zero citations**, and displays up to **3 closest stored sections strictly labeled as reference only** rather than inventing law.

---

### 6. Create a Research Matter, Save Q&A, & Pin a Section (`3:45 – 4:45`)
- **Action:** Open **Research Matters** (`/matters`).
- **Steps:**
  1. Create a new matter, e.g. Name: `Demo – Data Breach Obligations`, Description: `DPDP safeguards and intimation review`.
  2. Inside the matter workspace (`/matters/{id}`), submit `"What safeguards are required to protect personal data and prevent a personal data breach?"` via **Ask & Save** (point out HTTP `303` PRG prevents duplicate entries on browser refresh).
  3. Click **Pin Section** on `Rule 6` (or `Rule 7`) and note that duplicate pinning is prevented (`409 Conflict` / SQLite unique constraint).

---

### 7. Generate a Printable Research Note (`4:45 – 5:20`)
- **Action:** Click **Printable Note** (`/matters/{id}/note`) inside the matter workspace.
- **What to Show:**
  - Displays matter metadata, chronological Q&As, verified citations with source document provenance, verbatim statutory quotations, commencement/historical warnings, and pinned sections ready for **Print / Save as PDF**.

---

### 8. Run the Live Evaluation Benchmark (`5:20 – 6:30`)
- **Action:** Open the **Evaluation Dashboard** (`/evaluation`) and click **Run Evaluation** (or show the persisted run results if already completed, explaining live execution via `POST /api/evaluation/run`).
- **What to Show:**
  - Live progress polling across the `40`-question benchmark (`37` supported, `3` unsupported) plus CSV/JSON export.
  - Highlight the verified Day 5 v1.0.0 benchmark scores:
    - Supported Answer Accuracy: **`37/37` (`100.0%`)**
    - Unsupported Refusal Rate: **`3/3` (`100.0%`)**
    - Citation Existence Accuracy: **`50/50` (`100.0%`)**
    - Strict Citation Support: **`49/50` (`98.0%`)**
    - Expected Section Recall: **`49/49` (`100.0%`)**
  - **Closing Disclaimer:** Conclude by noting that automated citation verification and Stage 5 clean Docker installation passed (`16/16` functional checks), while **formal human legal practitioner review remains pending**.
