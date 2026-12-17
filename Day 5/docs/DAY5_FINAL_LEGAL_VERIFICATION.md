# LexCite AI – Day 5, Stage 3: Final Legal Verification Report

**Generated:** 2026-12-17 07:33 UTC
**Verification Boundary:** **Machine Verification Completed; Human Legal Sign-Off Pending.** Automated checks verify DB existence, exact statutory quotations, refusal states, and citation set matching. Final substantive legal sign-off requires human practitioner review.

## 1. Remaining Issue Analysis (Stage 2 -> Stage 3)

1. **`EVAL-37` Additional `Rule 11` Citation (`['10', '11', '9']` vs. expected `['9', '10']`):**
   - Stage 2 eliminated the false positive `Rule 18` (*Furnishing of information* to the Ministry) and unqueried `Rule 12` (*Self-regulating body*), and successfully recovered expected `Rule 9` (*Observance and adherence to the Code*, establishing Part III's three-tier `GRIEVANCE REDRESSAL MECHANISM`).
   - `Rule 11` (*Self-Regulating mechanism at Level I*) remains cited because `Rule 10(1)` explicitly states a complainant *"may furnish his grievance on the grievance mechanism established by the publisher under rule 11"*, and `Rule 11(2)` specifies the Grievance Officer and 15-day decision rules. Retaining `Rule 11` is legally grounded rather than overfitted.
2. **44-Question QA Strict Precision (`18/28` exact set matches; `28/28` expected hits; `33/47 = 70.21%` strict citation support):**
   - Four of the ten multi-citation differences cite genuinely incorporated companion law (`QA-16` Rule 4 + Rule 3; `QA-20` Rule 4 + First Schedule; `QA-23` Rule 8 + Third Schedule; `QA-26` Rule 7 + Sec 8 + Sec 27).
   - Six differences (`QA-08`, `QA-11`, `QA-15`, `QA-19`, `QA-25`, `QA-27`) include topically adjacent sections from the same statutory act/rules (`100%` existing in SQLite).
3. **44-Question `Recall@5` Baseline Comparison (`80.95%` vs. `78.79%`):**
   - Stage 1 (`docs/day4_stage1_audit_results.json`) reported **macro-averaged per-question** Recall@5 (`sum(per_q_recall) / 28 = 80.95%`, `0.8095`).
   - Stage 2 (`check_stage2_metrics.py`) reported **micro-averaged per-section** Recall@5 (`26/33 = 78.79%`), with identical `Precision@5 = 26/140 = 18.57%` (`0.1857`).
   - Therefore **Retrieval@5 did not regress**: `HybridRetrievalService.retrieve()` returned the exact same top-5 vectors and FTS5 hits.

## 2. Side-by-Side Comparison of All 20 Audited Questions

| QID | Expected | Original Citations (Stage 1) | Updated Citations (Stage 3) | Machine Status | Human Review |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `EVAL-02` | 66 | 66 | **66** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-04` | 75, 85 | 75, 85, 79 | **75, 85** | Fixed Exact Citation Match (Machine Verified) | Pending |
| `EVAL-05` | 43 | 43 | **43** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-06` | 44, 45 | 44 | **44, 45** | Fixed Exact Citation Match (Machine Verified) | Pending |
| `EVAL-07` | 46, 47 | 47 | **47, 46** | Fixed Exact Citation Match (Machine Verified) | Pending |
| `EVAL-08` | 33, The Schedule | 33, The Schedule | **33, The Schedule** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-09` | Serial 32 | Serial 32 | **Serial 32** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-11` | 3 | 3 | **3** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-12` | 3A | 3A | **3A** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-14` | 7 | 7, 4, 3 | **7** | Fixed Exact Citation Match (Machine Verified) | Pending |
| `EVAL-18` | 6 | 6 | **6** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-20` | 4, First Schedule | 4, First Schedule | **4, First Schedule** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-24` | 3, 4 | 4 | **4, 3** | Fixed Exact Citation Match (Machine Verified) | Pending |
| `EVAL-29` | 9 | 9 | **9** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-31` | 6 | 6 | **6** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-35` | 7 | 7 | **7** | Exact Citation Match (Machine Verified) | Pending |
| `EVAL-37` | 9, 10 | 10, 18, 12 | **10, 11, 9** | All Expected Cited + Related Context (Machine Verified) | Pending |
| `EVAL-38` | Refusal | Refused | **Refused** | Verified (Machine: Appropriate Refusal) | Pending |
| `EVAL-39` | Refusal | Refused | **Refused** | Verified (Machine: Appropriate Refusal) | Pending |
| `EVAL-40` | Refusal | Refused | **Refused** | Verified (Machine: Appropriate Refusal) | Pending |

## 3. Detailed Question-by-Question Verification & Verbatim Statutory Text

### 1. EVAL-02 — IT Act offences (`Exact Citation Match (Machine Verified)`)
- **Question:** How does Section 66 of the Information Technology Act, 2000 define hacking with a computer system?
- **Expected Sections:** 66
- **Original Citations (Stage 1):** 66
- **Updated Citations (Stage 3):** 66
- **Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 66 (Hacking with computer system) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 20]:
  > 
  > (1) Whoever with the intent to cause or knowing that he is likely to cause wrongful loss or damage to the public or any person destroys or deletes or alters any information residing in a computer resource or diminishes its value or utility or affects it injuriously by any means, commits hack: (2) Whoever commits hacking shall be punished with imprisonment up to three years, or with fine which may extend upto two lakh rupees, or with both.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 66 (Hacking with computer system) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 20]:
  > 
  > (1) Whoever with the intent to cause or knowing that he is likely to cause wrongful loss or damage to the public or any person destroys or deletes or alters any information residing in a computer resource or diminishes its value or utility or affects it injuriously by any means, commits hack: (2) Whoever commits hacking shall be punished with imprisonment up to three years, or with fine which may extend upto two lakh rupees, or with both.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 66 (Hacking with computer system)** [PDF p. 20] (`/documents/1#section-66`):
    > 66. Hacking with computer system.
    > (1) Whoever with the intent to cause or knowing that he is likely to cause wrongful
    > loss or damage to the public or any person destroys or deletes or alters any information
    > residing in a computer resource or diminishes its value or utility or affects it injuriously by
    > any means, commits hack:
    > (2) Whoever commits hacking shall be punished with imprisonment up to three years,
    > or with fine which may extend upto two lakh rupees, or with both.

### 2. EVAL-04 — IT Act offences (`Fixed Exact Citation Match (Machine Verified)`)
- **Question:** Does the Information Technology Act, 2000 apply to offences committed outside India and when are companies liable?
- **Expected Sections:** 75, 85
- **Original Citations (Stage 1):** 75, 85, 79
- **Updated Citations (Stage 3):** 75, 85
- **Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 75 (Act to apply for offence or contravention commited outside India) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 23]:
  > 
  > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to any offence or contravention committed outside India by any person irrespective of his nationality. (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention committed outside India by any person if the act or conduct constituting the offence or contravention involves a computer, computer system or computer network located in India.
  > 
  > Additional supporting corpus provisions: Section 85 (Offences by companies) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000); Section 79 (Network service providers not to be liable in certain cases) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000).
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 75 (Act to apply for offence or contravention commited outside India) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 23]:
  > 
  > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to any offence or contravention committed outside India by any person irrespective of his nationality. (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention committed outside India by any person if the act or conduct constituting the offence or contravention involves a computer, computer system or computer network located in India.
  > 
  > Additional supporting corpus provisions: Section 85 (Offences by companies) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000).
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 75 (Act to apply for offence or contravention commited outside India)** [PDF p. 23] (`/documents/1#section-75`):
    > 75. Act to apply for offence or contravention commited outside India.
    > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to
    > any offence or contravention committed outside India by any person irrespective of his nationality.
    > (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention
    > committed outside India by any person if the act or conduct constituting the offence or contravention
    > involves a computer, computer system or computer network located in India.
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 85 (Offences by companies)** [PDF pp. 24-25] (`/documents/1#section-85`):
    > 85. Offences by companies.
    > (1) Where a person committing a contravention of any of the provisions of this Act
    > or of any rule, direction or order made thereunder is a company, every person who, at the
    > time the contravention was committed, was in charge of, and was responsible to, the
    > company for the conduct of business of the company as well as the company, shall be
    > guilty of the contravention and shall be liable to be proceeded against and punished
    > accordingly:
    > Provided that nothing contained in this sub-section shall render any such person
    > liable to punishment if he proves that the contravention took place without his knowledge
    > or that he exercised all due diligence to prevent such contravention.
    > (2) Notwithstanding anything contained in sub-section (1), where a contravention of
    > any of the provisions of this Act or of any rule, direction or order made thereunder has
    > been committed by a company and it is proved that the contravention has taken place with
    > the consent or connivance of, or is attributable to any neglect on the part of, any director,
    > manager, secretary or other officer of the company, such director, manager, secretary
    > or other officer shall also be deemed to be guilty [... full verbatim text stored in SQLite]

### 3. EVAL-05 — Penalties and compensation (`Exact Citation Match (Machine Verified)`)
- **Question:** What does Section 43 of the Information Technology Act, 2000 address regarding penalty for damage to a computer or computer system?
- **Expected Sections:** 43
- **Original Citations (Stage 1):** 43
- **Updated Citations (Stage 3):** 43
- **Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 43 (Penalty for damage to computer, computer system, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 15-16]:
  > 
  > If any person without permission of the owner or any other person who is incharge of a computer, computer system or computer network, — (a) accesses or secures access to such computer, computer system or computer network; [...] he shall be liable to pay damages by way of compensation not exceeding one crore rupees to the person so affected.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 43 (Penalty for damage to computer, computer system, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 15-16]:
  > 
  > If any person without permission of the owner or any other person who is incharge of a computer, computer system or computer network, — (a) accesses or secures access to such computer, computer system or computer network; [...] he shall be liable to pay damages by way of compensation not exceeding one crore rupees to the person so affected.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 43 (Penalty for damage to computer, computer system, etc)** [PDF pp. 15-16] (`/documents/1#section-43`):
    > 43. Penalty for damage to computer, computer system, etc.
    > If any person without permission of the owner or any other person who is incharge of a
    > computer, computer system or computer network, —
    > (a) accesses or secures access to such computer, computer system or computer network;
    > (b) downloads, copies or extracts any data, computer data base or information
    > from such computer, computer system or computer network including information or
    > data held or stored in any removable storage medium;
    > (c) i ntroduces or causes to be introduced any computer contaminant or
    > computer virus into any computer, computer system or computer network;
    > (d) damages or causes to be damaged any computer, computer system or
    > computer network, data, computer data base or any other programmes residing in
    > such computer, computer system or computer network;
    > (e) disrupts or causes disruption of any computer, computer system or
    > computer network;
    > (f) denies or causes the denial of access to any person authorised to access any
    > computer, computer system or computer network by any means;
    > (g) provides any assistance to any person to facilitate access to a computer,
    > computer system or computer network in contravention of the [... full verbatim text stored in SQLite]

### 4. EVAL-06 — Penalties and compensation (`Fixed Exact Citation Match (Machine Verified)`)
- **Question:** What penalties apply under the Information Technology Act, 2000 for failure to furnish returns or where no separate penalty is provided?
- **Expected Sections:** 44, 45
- **Original Citations (Stage 1):** 44
- **Updated Citations (Stage 3):** 44, 45
- **Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 44 (Penalty for failure to furnish information return, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 16-17]:
  > 
  > If any person who is required under this Act or any rules or regulations made thereunder to— (a) furnish any document, return or report to the Controller or ?he Certifying Authority fails to furnish the same, he shall be liable to a penalty not exceeding one lakh and fifty thousand rupees for each such failure;
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 44 (Penalty for failure to furnish information return, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 16-17]:
  > 
  > If any person who is required under this Act or any rules or regulations made thereunder to— (a) furnish any document, return or report to the Controller or ?he Certifying Authority fails to furnish the same, he shall be liable to a penalty not exceeding one lakh and fifty thousand rupees for each such failure;
  > 
  > Additional supporting corpus provisions: Section 45 (Residuary penalty) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000).
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 44 (Penalty for failure to furnish information return, etc)** [PDF pp. 16-17] (`/documents/1#section-44`):
    > 44. Penalty for failure to furnish information return, etc.
    > If any person who is required under this Act or any rules or regulations made
    > thereunder to—
    > (a) furnish any document, return or report to the Controller or ?he Certifying
    > Authority fails to furnish the same, he shall be liable to a penalty not exceeding one
    > lakh and fifty thousand rupees for each such failure;
    > (b) file any return or furnish any information, books or other documents within
    > the time specified therefor in the regulations fails to file return or furnish the same
    > within the time specified therefor in the regulations, he shall be liable to a penalty not
    > exceeding five thousand rupees for every day during which such failure continues;
    > (c) maintain books of account or records, fails to maintain the same, he shall
    > be liable to a penalty not exceeding ten thousand rupees for every day during which
    > the failure continues.
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 45 (Residuary penalty)** [PDF p. 17] (`/documents/1#section-45`):
    > 45. Residuary penalty.
    > Whoever contravenes any rules or regulations made under this Act, for .the
    > contravention of which no penalty has been separately provided, shall be liable to pay a
    > compensation not exceeding twenty-five thousand rupees to the person affected by such
    > contravention or a penalty not exceeding twenty-five thousand rupees.

### 5. EVAL-07 — Penalties and compensation (`Fixed Exact Citation Match (Machine Verified)`)
- **Question:** Who adjudicates contraventions under Chapter IX of the IT Act, 2000 and what factors must be taken into account when determining compensation?
- **Expected Sections:** 46, 47
- **Original Citations (Stage 1):** 47
- **Updated Citations (Stage 3):** 47, 46
- **Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 47 (Factors to be taken into account by the adjudicating officer) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 17]:
  > 
  > While adjudging the quantum of compensation under this Chapter, the adjudicating officer shall have due regard to the following factors, namely:— (a) the amount of gain of unfair advantage, wherever quantifiable, made as a result of the default;
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 47 (Factors to be taken into account by the adjudicating officer) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 17]:
  > 
  > While adjudging the quantum of compensation under this Chapter, the adjudicating officer shall have due regard to the following factors, namely:— (a) the amount of gain of unfair advantage, wherever quantifiable, made as a result of the default;
  > 
  > Additional supporting corpus provisions: Section 46 (Power to adjudicate) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000).
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 47 (Factors to be taken into account by the adjudicating officer)** [PDF p. 17] (`/documents/1#section-47`):
    > 47. Factors to be taken into account by the adjudicating officer.
    > While adjudging the quantum of compensation under this Chapter, the adjudicating
    > officer shall have due regard to the following factors, namely:—
    > (a) the amount of gain of unfair advantage, wherever quantifiable, made as a
    > result of the default;
    > (b) the amount of loss caused to any person as a result of the default;
    > (c) the repetitive nature of the default
    > THE CYBER REGULATIONS APPELLATE
    > TRIBUNAL
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 46 (Power to adjudicate)** [PDF p. 17] (`/documents/1#section-46`):
    > 46. Power to adjudicate.
    > (1) For the purpose of adjudging under this Chapter whether any person has
    > committed a contravention of any of the provisions of this Act or of any rule, regulation,
    > direction or order made thereunder the Central Government shall, subject to the
    > provisions of sub-section (3), appoint any officer not below the rank of a Director to the
    > Government of India or an equivalent officer of a State Government to be an adjudicating
    > officer'for holding an inquiry in the manner prescribed by the Central Government.
    > (2) The adjudicating officer shall, after giving the person referred to in sub-section
    > (1) a reasonable opportunity for making representation in the matter and if, on such
    > inquiry, he is satisfied that the person has committed the contravention, he may impose
    > such penalty or award such compensation as he thinks fit in accordance with the provisions
    > of that section.
    > (3) No person shall be appointed as an adjudicating officer unless he possesses such
    > experience in the field of Information Technology and legal or judicial experience as may
    > be prescribed by the Central Government.
    > (4) Where more than one adjudicating officers are appointed, the Central
    > Governmen [... full verbatim text stored in SQLite]

### 6. EVAL-08 — Penalties and compensation (`Exact Citation Match (Machine Verified)`)
- **Question:** How are monetary penalties imposed and quantified under Section 33 and the Schedule of the Digital Personal Data Protection Act, 2023?
- **Expected Sections:** 33, The Schedule
- **Original Citations (Stage 1):** 33, The Schedule
- **Updated Citations (Stage 3):** 33, The Schedule
- **Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 33 (Penalties) of the Digital Personal Data Protection Act, 2023 [PDF pp. 16-17]:
  > 
  > 33. (1) If the Board determines on conclusion of an inquiry that breach of the provisions of this Act or the rules made thereunder by a person is significant, it may, after giving the person an opportunity of being heard, impose such monetary penalty specified in the Schedule. (2) While determining the amount of monetary penalty to be imposed under sub-section (1), the Board shall have regard to the following matters, namely:— (a) the nature, gravity and duration of the breach;
  > 
  > Additional supporting corpus provisions: Section The Schedule (The Schedule) in Digital Personal Data Protection Act, 2023.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 33 (Penalties) of the Digital Personal Data Protection Act, 2023 [PDF pp. 16-17]:
  > 
  > 33. (1) If the Board determines on conclusion of an inquiry that breach of the provisions of this Act or the rules made thereunder by a person is significant, it may, after giving the person an opportunity of being heard, impose such monetary penalty specified in the Schedule. (2) While determining the amount of monetary penalty to be imposed under sub-section (1), the Board shall have regard to the following matters, namely:— (a) the nature, gravity and duration of the breach;
  > 
  > Additional supporting corpus provisions: Section The Schedule (The Schedule) in Digital Personal Data Protection Act, 2023.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Act, 2023 — 33 (Penalties)** [PDF pp. 16-17] (`/documents/2#section-131`):
    > 33. (1) If the Board determines on conclusion of an inquiry that breach of the provisions
    > of this Act or the rules made thereunder by a person is significant, it may, after giving the
    > person an opportunity of being heard, impose such monetary penalty specified in the
    > Schedule.
    > (2) While determining the amount of monetary penalty to be imposed under
    > sub-section (1), the Board shall have regard to the following matters, namely:—
    > (a) the nature, gravity and duration of the breach;
    > (b) the type and nature of the personal data affected by the breach;
    > (c) repetitive nature of the breach;
    > (d) whether the person, as a result of the breach, has realised a gain or avoided
    > any loss;
    > (e) whether the person took any action to mitigate the effects and consequences
    > of the breach, and the timeliness and effectiveness of such action;
    > (f) whether the monetary penalty to be imposed is proportionate and effective,
    > having regard to the need to secure observance of and deter breach of the provisions
    > of this Act; and
    > (g) the likely impact of the imposition of the monetary penalty on the person.
  - **Digital Personal Data Protection Act, 2023 — The Schedule (The Schedule)** [PDF p. 21] (`/documents/2#section-143`):
    > THE SCHEDULE
    > [See section 33 (1)]
    > Sl. No.
    > Breach of provisions of this Act or rules made thereunder
    > Penalty
    > (1)
    > (2)
    > (3)
    > 1.
    > Breach in observing the obligation of Data Fiduciary to
    > take reasonable security safeguards to prevent personal
    > data breach under sub-section (5) of section 8.
    > May extend to two
    > hundred and fifty
    > crore rupees.
    > 2.
    > Breach in observing the obligation to give the Board or
    > affected Data Principal notice of a personal data breach
    > under sub-section (6) of section 8.
    > May extend to two
    > hundred
    > crore
    > rupees.
    > 3.
    > Breach in observance of additional obligations in relation
    > to children under section 9.
    > May extend to two
    > hundred
    > crore
    > rupees.
    > 4.
    > Breach in observance of additional obligations of
    > Significant Data Fiduciary under section 10.
    > May extend to one
    > hundred and fifty
    > crore rupees.
    > 5.
    > Breach in observance of the duties under section 15.
    > May extend to ten
    > thousand rupees.
    > 6.
    > Breach of any term of voluntary undertaking accepted by
    > the Board under section 32.
    > Up to the extent
    > applicable for the
    > breach in respect
    > of
    > which
    > the
    > proceedings under
    > section 28 were
    > instituted.
    > 7.
    > Breach of any other provision of this Act or the rules
    > made thereunder.
    > May extend to fifty
    > crore rupe [... full verbatim text stored in SQLite]

### 7. EVAL-09 — Penalties and compensation (`Exact Citation Match (Machine Verified)`)
- **Question:** What penalty amendments to the Information Technology Act, 2000 are contained in Serial 32 of the Jan Vishwas (Amendment of Provisions) Act, 2023?
- **Expected Sections:** Serial 32
- **Original Citations (Stage 1):** Serial 32
- **Updated Citations (Stage 3):** Serial 32
- **Warnings:** Version Note: Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section Serial 32 (Amendments to the Information Technology Act, 2000 (21 of 2000)) of the Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32) [PDF pp. 60-62]:
  > 
  > 60 THE GAZETTE OF INDIA EXTRAORDINARY [PART II— (1) (2) (3) (4) (5) order, he shall, in addition to the penalty, be punishable with fine of one lakh rupees or imprisonment for a term which may extend to one year, or with both.". (B) In section 42, in sub-section (2), for the words "punishable with imprisonment for a term which may extend to three years, or with fine, or with both", the words "liable to penalty of a sum equal to one-half per cent. of the total sales or turnover, as the case may be, in business or of the gross receipts in profession as computed in the
  > 
  > Source & commencement note: Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section Serial 32 (Amendments to the Information Technology Act, 2000 (21 of 2000)) of the Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32) [PDF pp. 60-62]:
  > 
  > 60 THE GAZETTE OF INDIA EXTRAORDINARY [PART II— (1) (2) (3) (4) (5) order, he shall, in addition to the penalty, be punishable with fine of one lakh rupees or imprisonment for a term which may extend to one year, or with both.". (B) In section 42, in sub-section (2), for the words "punishable with imprisonment for a term which may extend to three years, or with fine, or with both", the words "liable to penalty of a sum equal to one-half per cent. of the total sales or turnover, as the case may be, in business or of the gross receipts in profession as computed in the
  > 
  > Source & commencement note: Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32) — Serial 32 (Amendments to the Information Technology Act, 2000 (21 of 2000))** [PDF pp. 60-62] (`/documents/9#section-202`):
    > 60
    > THE GAZETTE OF INDIA EXTRAORDINARY
    > [PART II—
    > (1)
    > (2)
    > (3)
    > (4)
    > (5)
    > order, he shall, in addition to the penalty, be
    > punishable with fine of one lakh rupees or
    > imprisonment for a term which may extend
    > to one year, or with both.".
    > (B) In section 42, in sub-section (2), for the
    > words "punishable with imprisonment for a term
    > which may extend to three years, or with fine, or
    > with both", the words "liable to penalty of a sum
    > equal to one-half per cent. of the total sales or
    > turnover, as the case may be, in business or of the
    > gross receipts in profession as computed in the
    > audited accounts of such person, or a sum equal
    > to five lakh rupees, whichever is less" shall be
    > substituted.
    > (C) Sections 43 and 44 shall be omitted.
    > (D) In section 87, in sub-section (2), after
    > clause (o), the following clauses shall be inserted,
    > namely:—
    > "(oa) the manner of holding inquiry
    > and imposing penalty under section 37A;
    > (ob) the form and manner of preferring
    > appeal under sub-section (2) of section
    > 37B;".
    > (A) In section 33, in sub-section (2), for the
    > words "punished with imprisonment which may
    > extend up to six months or a fine which may extend
    > up to ten thousand rupees or with both", the words
    > "liable to pen [... full verbatim text stored in SQLite]

### 8. EVAL-11 — Intermediary obligations (`Exact Citation Match (Machine Verified)`)
- **Question:** What due diligence obligations must an intermediary observe under Rule 3 of the IT Rules, 2021?
- **Expected Sections:** 3
- **Original Citations (Stage 1):** 3
- **Updated Citations (Stage 3):** 3
- **Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 3 (Due diligence by an intermediary) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF pp. 5-13]:
  > 
  > 3. (1) Due diligence by an intermediary: An intermediary, including 1[a social media intermediary, a significant social media intermediary and an online gaming intermediary], shall observe the following due diligence while discharging its duties, namely:— 2[(a) the intermediary shall prominently publish on its website, mobile based application or both, as the case may be, the rules and regulations, privacy policy and user agreement in English or any language specified in the Eighth Schedule to the Constitution for access or usage of its computer resource by any person in the language of his choice
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 3 (Due diligence by an intermediary) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF pp. 5-13]:
  > 
  > 3. (1) Due diligence by an intermediary: An intermediary, including 1[a social media intermediary, a significant social media intermediary and an online gaming intermediary], shall observe the following due diligence while discharging its duties, namely:— 2[(a) the intermediary shall prominently publish on its website, mobile based application or both, as the case may be, the rules and regulations, privacy policy and user agreement in English or any language specified in the Eighth Schedule to the Constitution for access or usage of its computer resource by any person in the language of his choice
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 3 (Due diligence by an intermediary)** [PDF pp. 5-13] (`/documents/3#section-146`):
    > 3. (1) Due diligence by an intermediary: An intermediary, including 1[a social media intermediary,
    > a significant social media intermediary and an online gaming intermediary], shall observe the
    > following due diligence while discharging its duties, namely:—
    > 2[(a) the intermediary shall prominently publish on its website, mobile based application or
    > both, as the case may be, the rules and regulations, privacy policy and user agreement
    > in English or any language specified in the Eighth Schedule to the Constitution for
    > access or usage of its computer resource by any person in the language of his choice
    > and ensure compliance of the same;
    > 1 Subs. by G.S.R. 275(E), dated 6.4.2023 for “social media intermediary and significant social media intermediary”.
    > 2 Subs. by G.S.R. 794(E), dated 28.10.2022, for clauses (a) and (b) (w.e.f. 28.10.2022). Clauses (a) and (b), before
    > substitution, stood as under:
    > “(a) the intermediary shall prominently publish on its website, mobile based application or both, as the case may
    > be, the rules and regulations, privacy policy and user agreement for access or usage of its computer resource by
    > any person;
    > (b) the rules and regulations, privacy policy or user agre [... full verbatim text stored in SQLite]

### 9. EVAL-12 — Intermediary obligations (`Exact Citation Match (Machine Verified)`)
- **Question:** Where and within what timeframe can a user appeal against a Grievance Officer decision of an intermediary under the IT Rules, 2021?
- **Expected Sections:** 3A
- **Original Citations (Stage 1):** 3A
- **Updated Citations (Stage 3):** 3A
- **Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 3A (Appeal to Grievance Appellate Committee(s)) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 13]:
  > 
  > 3A. Appeal to Grievance Appellate Committee(s).—(1) The Central Government shall, by notification, establish one or more Grievance Appellate Committees within three months from the date of commencement of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment Rules, 2022. (2) Each Grievance Appellate Committee shall consist of a chairperson and two whole time members appointed by the Central Government, of which one shall be a member ex-officio and two shall be independent members. (3) 2[Any person who is aggrieved by a decision of the Grievance Officer or whose grievance is not
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 3A (Appeal to Grievance Appellate Committee(s)) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 13]:
  > 
  > 3A. Appeal to Grievance Appellate Committee(s).—(1) The Central Government shall, by notification, establish one or more Grievance Appellate Committees within three months from the date of commencement of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment Rules, 2022. (2) Each Grievance Appellate Committee shall consist of a chairperson and two whole time members appointed by the Central Government, of which one shall be a member ex-officio and two shall be independent members. (3) 2[Any person who is aggrieved by a decision of the Grievance Officer or whose grievance is not
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 3A (Appeal to Grievance Appellate Committee(s))** [PDF p. 13] (`/documents/3#section-147`):
    > 3A. Appeal to Grievance Appellate Committee(s).—(1) The Central Government shall, by
    > notification, establish one or more Grievance Appellate Committees within three months from the
    > date of commencement of the Information Technology (Intermediary Guidelines and Digital Media
    > Ethics Code) Amendment Rules, 2022.
    > (2) Each Grievance Appellate Committee shall consist of a chairperson and two whole time
    > members appointed by the Central Government, of which one shall be a member ex-officio and two
    > shall be independent members.
    > (3) 2[Any person who is aggrieved by a decision of the Grievance Officer or whose grievance is not
    > resolved within the period specified for resolution in sub-clause (i) of clause (a) of sub-rule (2) of
    > rule 3 or clause (b) of sub-rule (2) of rule 3 or sub-rule (11) of rule 4A, as the case may be,] may
    > prefer an appeal to the Grievance Appellate Committee within a period of thirty days from the date
    > of receipt of communication from the Grievance Officer.
    > (4) The Grievance Appellate Committee shall deal with such appeal expeditiously and shall make
    > an endeavour to resolve the appeal finally within thirty calendar days from the date of receipt of the
    > appeal.
    > (5) While d [... full verbatim text stored in SQLite]

### 10. EVAL-14 — Intermediary obligations (`Fixed Exact Citation Match (Machine Verified)`)
- **Question:** What is the legal consequence if an intermediary fails to observe the Information Technology Rules, 2021?
- **Expected Sections:** 7
- **Original Citations (Stage 1):** 7, 4, 3
- **Updated Citations (Stage 3):** 7
- **Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 7 (Non-observance of Rules) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 22]:
  > 
  > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the intermediary shall be liable for punishment under any law for the time being in force including the provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)]. CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO DIGITALMEDIA
  > 
  > Additional supporting corpus provisions: Rule 4 (Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary]) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021; Rule 3 (Due diligence by an intermediary) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 7 (Non-observance of Rules) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 22]:
  > 
  > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the intermediary shall be liable for punishment under any law for the time being in force including the provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)]. CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO DIGITALMEDIA
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 7 (Non-observance of Rules)** [PDF p. 22] (`/documents/3#section-154`):
    > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions
    > of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the
    > intermediary shall be liable for punishment under any law for the time being in force including the
    > provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)].
    > CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO
    > DIGITALMEDIA

### 11. EVAL-18 — Consent (`Exact Citation Match (Machine Verified)`)
- **Question:** What are the statutory requirements for valid consent and withdrawal of consent under Section 6 of the DPDP Act, 2023?
- **Expected Sections:** 6
- **Original Citations (Stage 1):** 6
- **Updated Citations (Stage 3):** 6
- **Warnings:** Phased Commencement Warning (G.S.R. 843(E)): Only Section 6(9) commenced after 1 year (13 November 2026). Sections 6(1)–(8) and 6(10) are NOT YET IN FORCE and are scheduled to commence on 13 May 2027.
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 6 (Consent) of the Digital Personal Data Protection Act, 2023 [PDF pp. 5-6]:
  > 
  > 6. (1) The consent given by the Data Principal shall be free, specific, informed, unconditional and unambiguous with a clear affirmative action, and shall signify an agreement to the processing of her personal data for the specified purpose and be limited to such personal data as is necessary for such specified purpose. Illustration. X, an individual, downloads Y, a telemedicine app. Y requests the consent of X for (i) the processing of her personal data for making available telemedicine services, and (ii) accessing her mobile phone contact list, and X signifies her consent to both. Since phone
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 6 (Consent) of the Digital Personal Data Protection Act, 2023 [PDF pp. 5-6]:
  > 
  > 6. (1) The consent given by the Data Principal shall be free, specific, informed, unconditional and unambiguous with a clear affirmative action, and shall signify an agreement to the processing of her personal data for the specified purpose and be limited to such personal data as is necessary for such specified purpose. Illustration. X, an individual, downloads Y, a telemedicine app. Y requests the consent of X for (i) the processing of her personal data for making available telemedicine services, and (ii) accessing her mobile phone contact list, and X signifies her consent to both. Since phone
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Act, 2023 — 6 (Consent)** [PDF pp. 5-6] (`/documents/2#section-104`):
    > 6. (1) The consent given by the Data Principal shall be free, specific, informed,
    > unconditional and unambiguous with a clear affirmative action, and shall signify an
    > agreement to the processing of her personal data for the specified purpose and be limited to
    > such personal data as is necessary for such specified purpose.
    > Illustration.
    > X, an individual, downloads Y, a telemedicine app. Y requests the consent of X for (i)
    > the processing of her personal data for making available telemedicine services, and (ii)
    > accessing her mobile phone contact list, and X signifies her consent to both. Since phone
    > contact list is not necessary for making available telemedicine services, her consent shall be
    > limited to the processing of her personal data for making available telemedicine services.
    > (2) Any part of consent referred in sub-section (1) which constitutes an infringement
    > of the provisions of this Act or the rules made thereunder or any other law for the time being
    > in force shall be invalid to the extent of such infringement.
    > Illustration.
    > X, an individual, buys an insurance policy using the mobile app or website of Y, an
    > insurer. She gives to Y her consent for (i) the processing of her perso [... full verbatim text stored in SQLite]

### 12. EVAL-20 — Consent (`Exact Citation Match (Machine Verified)`)
- **Question:** What are the registration conditions and obligations of a Consent Manager under Rule 4 of the DPDP Rules, 2025?
- **Expected Sections:** 4, First Schedule
- **Original Citations (Stage 1):** 4, First Schedule
- **Updated Citations (Stage 3):** 4, First Schedule
- **Warnings:** Commencement Status (Rule 1(3)): Commenced after 1 year on 13 November 2026. | Corrigendum Note: See separate G.S.R. 892(E) (10 December 2025) for clerical corrections to G.S.R. 846(E).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 4 (Registration and obligations of Consent Manager) of the Digital Personal Data Protection Rules, 2025 [PDF p. 25]:
  > 
  > 4. Registration and obligations of Consent Manager. — (1) A person who fulfils the conditions for registration of Consent Managers set out in Part A of First Schedule may apply to the Board for registration as a Consent Manager by furnishing such particulars and such other information and documents as the Board may publish in this behalf on its website. (2) On receipt of such application, the Board may make such inquiry as it may deem fit to satisfy itself regarding fulfilment of the conditions set out in Part A of First Schedule, and if it—
  > 
  > Additional supporting corpus provisions: Rule First Schedule (First Schedule) in Digital Personal Data Protection Rules, 2025.
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 4 (Registration and obligations of Consent Manager) of the Digital Personal Data Protection Rules, 2025 [PDF p. 25]:
  > 
  > 4. Registration and obligations of Consent Manager. — (1) A person who fulfils the conditions for registration of Consent Managers set out in Part A of First Schedule may apply to the Board for registration as a Consent Manager by furnishing such particulars and such other information and documents as the Board may publish in this behalf on its website. (2) On receipt of such application, the Board may make such inquiry as it may deem fit to satisfy itself regarding fulfilment of the conditions set out in Part A of First Schedule, and if it—
  > 
  > Additional supporting corpus provisions: Rule First Schedule (First Schedule) in Digital Personal Data Protection Rules, 2025.
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Rules, 2025 — 4 (Registration and obligations of Consent Manager)** [PDF p. 25] (`/documents/4#section-172`):
    > 4. Registration and obligations of Consent Manager. — (1) A person who fulfils the conditions for
    > registration of Consent Managers set out in Part A of First Schedule may apply to the Board for registration
    > as a Consent Manager by furnishing such particulars and such other information and documents as the
    > Board may publish in this behalf on its website.
    > (2) On receipt of such application, the Board may make such inquiry as it may deem fit to satisfy itself
    > regarding fulfilment of the conditions set out in Part A of First Schedule, and if it—
    > (a) is satisfied, register the applicant as a Consent Manager, under intimation to the applicant, and
    > publish on its website the particulars of such Consent Manager; or
    > (b) is not satisfied, reject the application and communicate the reasons for the rejection to the
    > applicant.
    > (3) The Consent Manager shall have obligations as specified in Part B of First Schedule.
    > (4) If the Board is of the opinion that a Consent Manager is not adhering to the conditions and obligations
    > under this rule,it may, after giving an opportunity of being heard, inform the Consent Manager of such non-
    > adherence and direct the Consent Manager to take measures to ensure a [... full verbatim text stored in SQLite]
  - **Digital Personal Data Protection Rules, 2025 — First Schedule (First Schedule)** [PDF pp. 32-34] (`/documents/4#section-192`):
    > FIRST SCHEDULE
    > [See rule 4]
    > PART A
    > Conditions for registration of Consent Manager
    > 1. The applicant is a company incorporated in India.
    > 2. The applicant has sufficient capacity, including technical, operational and financial capacity, to fulfil its
    > obligations as a Consent Manager.
    > 3. The financial condition and the general character of management of the applicant are sound.
    > 4. The net worth of the applicant is not less than two crore rupees.
    > 5. The volume of business likely to be available to and the capital structure and earning prospects of the
    > applicant are adequate.
    > 6. The directors, key managerial personnel and senior management of the applicant company are
    > individuals with a general reputation and record of fairness and integrity.
    > 7. The memorandum of association and articles of association of the applicant company contain provisions
    > requiring that the obligations under items 9 and 10 of Part B are adhered to, that policies and procedures are
    > in place to ensure such adherence, and that such provisions may be amended only with the previous
    > approval of the Board.
    > 8. The operations proposed to be undertaken by the applicant are in the interests of Data Principals.
    > 9. It is indep [... full verbatim text stored in SQLite]

### 13. EVAL-24 — Personal data processing (`Fixed Exact Citation Match (Machine Verified)`)
- **Question:** When does the DPDP Act, 2023 apply to digital personal data and what are the lawful grounds for processing?
- **Expected Sections:** 3, 4
- **Original Citations (Stage 1):** 4
- **Updated Citations (Stage 3):** 4, 3
- **Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 4 (Grounds for processing personal data) of the Digital Personal Data Protection Act, 2023 [PDF p. 4]:
  > 
  > 4. (1) A person may process the personal data of a Data Principal only in accordance with the provisions of this Act and for a lawful purpose,— (a) for which the Data Principal has given her consent; or
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 4 (Grounds for processing personal data) of the Digital Personal Data Protection Act, 2023 [PDF p. 4]:
  > 
  > 4. (1) A person may process the personal data of a Data Principal only in accordance with the provisions of this Act and for a lawful purpose,— (a) for which the Data Principal has given her consent; or
  > 
  > Additional supporting corpus provisions: Section 3 (Application of Act) in Digital Personal Data Protection Act, 2023.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Act, 2023 — 4 (Grounds for processing personal data)** [PDF p. 4] (`/documents/2#section-102`):
    > 4. (1) A person may process the personal data of a Data Principal only in accordance
    > with the provisions of this Act and for a lawful purpose,—
    > (a) for which the Data Principal has given her consent; or
    > (b) for certain legitimate uses.
    > (2) For the purposes of this section, the expression “lawful purpose” means any
    > purpose which is not expressly forbidden by law.
  - **Digital Personal Data Protection Act, 2023 — 3 (Application of Act)** [PDF pp. 3-4] (`/documents/2#section-101`):
    > 3. Subject to the provisions of this Act, it shall—
    > (a) apply to the processing of digital personal data within the territory of India
    > where the personal data is collected––
    > (i) in digital form; or
    > (ii) in non-digital form and digitised subsequently;
    > (b) also apply to processing of digital personal data outside the territory of
    > India, if such processing is in connection with any activity related to offering of
    > goods or services to Data Principals within the territory of India;
    > (c) not apply to—
    > (i) personal data processed by an individual for any personal or domestic
    > purpose; and
    > (ii) personal data that is made or caused to be made publicly available
    > by—
    > (A) the Data Principal to whom such personal data relates; or
    > (B) any other person who is under an obligation under any law for
    > the time being in force in India to make such personal data publicly
    > available.
    > Illustration.
    > X, an individual, while blogging her views, has publicly made available her personal
    > data on social media. In such case, the provisions of this Act shall not apply.
    > OBLIGATIONS OF DATA FIDUCIARY

### 14. EVAL-29 — Data fiduciary obligations (`Exact Citation Match (Machine Verified)`)
- **Question:** What restrictions apply to processing personal data of children under Section 9 of the DPDP Act, 2023?
- **Expected Sections:** 9
- **Original Citations (Stage 1):** 9
- **Updated Citations (Stage 3):** 9
- **Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027). | Order Note: See separate Digital Personal Data Protection (Removal of Difficulties) Order, 2026 (S.O. 5458(E), 5 October 2026) regarding textual wording in Sections 9(1) and 10(2)(c)(ii).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Section 9 (Processing of personal data of children) of the Digital Personal Data Protection Act, 2023 [PDF p. 8]:
  > 
  > 9. (1) The Data Fiduciary shall, before processing any personal data of a child or a person with disability who has a lawful guardian obtain verifiable consent of the parent of such child or the lawful guardian, as the case may be, in such manner as may be prescribed.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Section 9 (Processing of personal data of children) of the Digital Personal Data Protection Act, 2023 [PDF p. 8]:
  > 
  > 9. (1) The Data Fiduciary shall, before processing any personal data of a child or a person with disability who has a lawful guardian obtain verifiable consent of the parent of such child or the lawful guardian, as the case may be, in such manner as may be prescribed.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Act, 2023 — 9 (Processing of personal data of children)** [PDF p. 8] (`/documents/2#section-107`):
    > 9. (1) The Data Fiduciary shall, before processing any personal data of a child or a
    > person with disability who has a lawful guardian obtain verifiable consent of the parent of
    > such child or the lawful guardian, as the case may be, in such manner as may be prescribed.
    > Explanation.—For the purpose of this sub-section, the expression “consent of the
    > parent” includes the consent of lawful guardian, wherever applicable.
    > (2) A Data Fiduciary shall not undertake such processing of personal data that is
    > likely to cause any detrimental effect on the well-being of a child.
    > (3) A Data Fiduciary shall not undertake tracking or behavioural monitoring of children
    > or targeted advertising directed at children.
    > (4) The provisions of sub-sections (1) and (3) shall not be applicable to processing of
    > personal data of a child by such classes of Data Fiduciaries or for such purposes, and
    > subject to such conditions, as may be prescribed.
    > (5) The Central Government may, if satisfied that a Data Fiduciary has ensured that its
    > processing of personal data of children is done in a manner that is verifiably safe, notify for
    > such processing by such Data Fiduciary the age above which that Data Fiduciary shall b [... full verbatim text stored in SQLite]

### 15. EVAL-31 — Data fiduciary obligations (`Exact Citation Match (Machine Verified)`)
- **Question:** What reasonable security safeguards must a Data Fiduciary implement under Rule 6 of the DPDP Rules, 2025?
- **Expected Sections:** 6
- **Original Citations (Stage 1):** 6
- **Updated Citations (Stage 3):** 6
- **Warnings:** Commencement Warning (Rule 1(4)): This rule has NOT YET COMMENCED as of 14 December 2026; it is scheduled to commence 18 months after 13 November 2025 (13 May 2027).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 6 (Reasonable security safeguards) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 6. Reasonable security safeguards. — (1) A Data Fiduciary shall protect personal data in its possession or under its control, including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards to prevent personal data breach, which shall include, at the minimum, — (a) appropriate data security measures, such as securing of personal data through encryption, obfuscation, masking or the use of virtual tokens mapped to that personal data;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 6 (Reasonable security safeguards) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 6. Reasonable security safeguards. — (1) A Data Fiduciary shall protect personal data in its possession or under its control, including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards to prevent personal data breach, which shall include, at the minimum, — (a) appropriate data security measures, such as securing of personal data through encryption, obfuscation, masking or the use of virtual tokens mapped to that personal data;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Rules, 2025 — 6 (Reasonable security safeguards)** [PDF p. 26] (`/documents/4#section-174`):
    > 6. Reasonable security safeguards. — (1) A Data Fiduciary shall protect personal data in its possession or
    > under its control, including in respect of any processing undertaken by it or on its behalf by a Data
    > Processor, by taking reasonable security safeguards to prevent personal data breach, which shall include, at
    > the minimum, —
    > (a) appropriate data security measures, such as securing of personal data through encryption,
    > obfuscation, masking or the use of virtual tokens mapped to that personal data;
    > (b) appropriate measures to control access to the computer resources used by such Data Fiduciary or
    > such a Data Processor, wherever applicable;
    > (c) visibility on the accessing of such personal data, through appropriate logs, monitoring and review,
    > for enabling detection of unauthorised access, its investigation and remediation to prevent
    > recurrence;
    > (d) reasonable measures for continued processing in the event of confidentiality, integrity or
    > availability of such personal data being compromised as a result of destruction or loss of access to
    > personal data or otherwise, such as by way of data-backups;
    > (e) for enabling the detection of unauthorised access, its investigation, remediation [... full verbatim text stored in SQLite]

### 16. EVAL-35 — Personal data breach provisions (`Exact Citation Match (Machine Verified)`)
- **Question:** What information and timelines apply to the intimation of a personal data breach under Rule 7 of the DPDP Rules, 2025?
- **Expected Sections:** 7
- **Original Citations (Stage 1):** 7
- **Updated Citations (Stage 3):** 7
- **Warnings:** Commencement Warning (Rule 1(4)): This rule has NOT YET COMMENCED as of 14 December 2026; it is scheduled to commence 18 months after 13 November 2025 (13 May 2027).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 7 (Intimation of personal data breach) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, the Data Fiduciary shall, to the best of its knowledge, intimate to each affected Data Principal, in a concise, clear and plain manner and without delay, through her user account or any mode of communication registered by her with the Data Fiduciary, — (a) a description of the breach, including its nature, extent and the timing of its occurrence;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 7 (Intimation of personal data breach) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, the Data Fiduciary shall, to the best of its knowledge, intimate to each affected Data Principal, in a concise, clear and plain manner and without delay, through her user account or any mode of communication registered by her with the Data Fiduciary, — (a) a description of the breach, including its nature, extent and the timing of its occurrence;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Digital Personal Data Protection Rules, 2025 — 7 (Intimation of personal data breach)** [PDF p. 26] (`/documents/4#section-175`):
    > 7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, the Data
    > Fiduciary shall, to the best of its knowledge, intimate to each affected Data Principal, in a concise, clear and
    > plain manner and without delay, through her user account or any mode of communication registered by her
    > with the Data Fiduciary, —
    > (a) a description of the breach, including its nature, extent and the timing of its occurrence;
    > (b) the consequences relevant to her, that are likely to arise from the breach;
    > (c) the measures implemented and being implemented by the Data Fiduciary, if any, to mitigate risk;
    > (d) the safety measures that she may take to protect her interests; and
    > (e) business contact information of a person who is able to respond on behalf of the Data Fiduciary, to
    > queries, if any, of the Data Principal.
    > (2) On becoming aware of any personal data breach, the Data Fiduciary shall intimate to the Board, —
    > (a) without delay, a description of the breach, including its nature, extent, timing and location of
    > occurrence and the likely impact;
    > (b) within seventy-two hours of becoming aware of the breach, or within such longer period as the
    > Board may allow on a request [... full verbatim text stored in SQLite]

### 17. EVAL-37 — Relevant rules (`All Expected Cited + Related Context (Machine Verified)`)
- **Question:** How are grievances against publishers of news and digital curated content furnished and processed under Part III of the IT Rules, 2021?
- **Expected Sections:** 9, 10
- **Original Citations (Stage 1):** 10, 18, 12
- **Updated Citations (Stage 3):** 10, 11, 9
- **Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Based solely on the stored text of Rule 10 (Furnishing and processing of grievance) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 23]:
  > 
  > 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding content published by a publisher in relation to the Code of Ethics may furnish his grievance on the grievance mechanism established by the publisher under rule 11. (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of the complainant within twenty-four hours of it being furnished for information and record. (3) The manner of grievance redressal shall have the following arrangement– (a) the publisher shall address the grievance and inform the complainant of its decision
  > 
  > Additional supporting corpus provisions: Rule 18 (Furnishing of information) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021; Rule 12 (Self-regulating body) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Updated Answer Excerpt (Stage 3):**
  > Based solely on the stored text of Rule 10 (Furnishing and processing of grievance) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 23]:
  > 
  > 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding content published by a publisher in relation to the Code of Ethics may furnish his grievance on the grievance mechanism established by the publisher under rule 11. (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of the complainant within twenty-four hours of it being furnished for information and record. (3) The manner of grievance redressal shall have the following arrangement– (a) the publisher shall address the grievance and inform the complainant of its decision
  > 
  > Additional supporting corpus provisions: Rule 11 (Self-Regulating mechanism at Level I) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021; Rule 9 (Observance and adherence to the Code) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 10 (Furnishing and processing of grievance)** [PDF p. 23] (`/documents/3#section-157`):
    > 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding
    > content published by a publisher in relation to the Code of Ethics may furnish his grievance on the
    > grievance mechanism established by the publisher under rule 11.
    > (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of
    > the complainant within twenty-four hours of it being furnished for information and record.
    > (3) The manner of grievance redressal shall have the following arrangement–
    > (a) the publisher shall address the grievance and inform the complainant of its decision
    > within fifteen days of the registration of the grievance;
    > (b) if the decision of the publisher is not communicated to the complainant within the
    > stipulated fifteen days, the grievance shall be escalated to the level of the self–regulating
    > body of which such publisher is a member.
    > (c) where the complainant is not satisfied with the decision of the publisher, it may prefer
    > to appeal to the self-regulating body of which such publisher is a member within fifteen
    > days of receiving such a decision.
    > (d) the self-regulating body shall address the grievance referred to in clauses (b) and (c),
    > and [... full verbatim text stored in SQLite]
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 11 (Self-Regulating mechanism at Level I)** [PDF p. 24] (`/documents/3#section-158`):
    > 11. Self-Regulating mechanism at Level I.—(1) The publisher shall be the Level I of the self-
    > regulating mechanism.
    > (2) A publisher shall—
    > (a) establish a grievance redressal mechanism and shall appoint a Grievance Officer based
    > in India, who shall be responsible for the redressal of grievances received by him;
    > (b) display the contact details related to its grievance redressal mechanism and the name
    > and contact details of its Grievance Officer at an appropriate place on its website or
    > interface, as the case may be;
    > (c) ensure that the Grievance Officer takes a decision on every grievance received by it
    > within fifteen days, and communicate the same to the complainant within the specified
    > time:
    > (d) be a member of a self-regulating body as referred to in rule 12 and abide by its terms
    > and conditions.
    > (3) The Grievance Officer shall,—
    > (a) be the contact point for receiving any grievance relating to Code of Ethics;
    > (b) act as the nodal point for interaction with the complainant, the self-regulating body and
    > the Ministry.
    > (4) Online curated content shall be classified by the publisher of such content into the categories
    > referred to in the Schedule, having regard to the context, theme, to [... full verbatim text stored in SQLite]
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 9 (Observance and adherence to the Code)** [PDF p. 23] (`/documents/3#section-156`):
    > 9. Observance and adherence to the Code.—(1) A publisher referred to in rule 8 shall observe
    > and adhere to the Code of Ethics laid down in the Appendix annexed to these rules.
    > (2) Notwithstanding anything contained in these rules, a publisher referred to in rule 8 who
    > contravenes any law for the time being in force, shall also be liable for consequential action as
    > provided in such law which has so been contravened.
    > (3) For ensuring observance and adherence to the Code of Ethics by publishers operating in the
    > territory of India, and for addressing the grievances made in relation to publishers under this Part,
    > there shall be a three-tier structure as under—
    > (a)
    > Level I - Self-regulation by the publishers;
    > (b)
    > Level II – Self-regulation by the self-regulating bodies of the publishers;
    > (c)
    > Level III - Oversight mechanism by the Central Government.
    > GRIEVANCE REDRESSAL MECHANISM

### 18. EVAL-38 — Unsupported or corpus gap (`Verified (Machine: Appropriate Refusal)`)
- **Question:** What compensation criteria does Section 43A of the Information Technology Act prescribe for failure to protect sensitive personal data?
- **Expected Sections:** Refusal expected
- **Original Citations (Stage 1):** None (Refused)
- **Updated Citations (Stage 3):** None (Refused)
- **Warnings:** None
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Retrieval failure: Section/Rule 43A could not be located in 'Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)' within the imported corpus. LexCite AI cannot invent provisions that are not present in the stored text.
- **Updated Answer Excerpt (Stage 3):**
  > Retrieval failure: Section/Rule 43A could not be located in 'Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)' within the imported corpus. LexCite AI cannot invent provisions that are not present in the stored text.
- **Closest Stored Sections (Refusal Reference Only):** Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 47 (Factors to be taken into account by the adjudicating officer); Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 70 (Protected system); Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — The Third Schedule (The Third Schedule)
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - *No statutory provisions cited (honest corpus/scope refusal).*

### 19. EVAL-39 — Unsupported or corpus gap (`Verified (Machine: Appropriate Refusal)`)
- **Question:** What licensing fee and regulatory approval process apply to cryptocurrency mining operations in India?
- **Expected Sections:** Refusal expected
- **Original Citations (Stage 1):** None (Refused)
- **Updated Citations (Stage 3):** None (Refused)
- **Warnings:** None
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Insufficient statutory evidence: the imported corpus does not contain clear supporting provisions answering this question. LexCite AI will not extrapolate beyond stored text. Up to three closest stored sections are listed below for direct inspection.
- **Updated Answer Excerpt (Stage 3):**
  > Insufficient statutory evidence: the imported corpus does not contain clear supporting provisions answering this question. LexCite AI will not extrapolate beyond stored text. Up to three closest stored sections are listed below for direct inspection.
- **Closest Stored Sections (Refusal Reference Only):** Digital Personal Data Protection Rules, 2025 — First Schedule (First Schedule); Digital Personal Data Protection Act, 2023 — 17 (Exemptions); Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 8 (Application of this Part)
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - *No statutory provisions cited (honest corpus/scope refusal).*

### 20. EVAL-40 — Unsupported or corpus gap (`Verified (Machine: Appropriate Refusal)`)
- **Question:** What did the Supreme Court of India hold in Shreya Singhal v. Union of India regarding intermediary takedown obligations?
- **Expected Sections:** Refusal expected
- **Original Citations (Stage 1):** None (Refused)
- **Updated Citations (Stage 3):** None (Refused)
- **Warnings:** None
- **Human Review Status:** Pending project-owner human legal review
- **Original Answer Excerpt (Stage 1):**
  > Out of scope: LexCite AI answers questions strictly from its imported statutory corpus (IT Act 2000, DPDP Act 2023, IT Rules 2021, and DPDP Rules 2025). Case law, judgments, public legal advice, and laws outside this scope are excluded.
- **Updated Answer Excerpt (Stage 3):**
  > Out of scope: LexCite AI answers questions strictly from its imported statutory corpus (IT Act 2000, DPDP Act 2023, IT Rules 2021, and DPDP Rules 2025). Case law, judgments, public legal advice, and laws outside this scope are excluded.
- **Verbatim Supporting Statutory Text (Live SQLite Corpus):**
  - *No statutory provisions cited (honest corpus/scope refusal).*
