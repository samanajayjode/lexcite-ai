# LexCite AI – Day 5, Stage 1: Final Manual Legal Accuracy Audit

**Prepared:** 2026-12-17 06:55 UTC
**Source Benchmark Run:** Docker Evaluation Run #3 (`40` questions: `37` supported, `3` unsupported)
**Human Sign-Off Status:** **Pending project-owner human review.** *(This audit extracts verbatim corpus evidence and machine-verified diagnostics for human legal review; no human sign-off is claimed.)*

## 1. Executive Summary & Classification Breakdown

Evaluated metrics from Run #3 (`python scripts/validate_evaluation_dataset.py` / Docker `/evaluation`):
- **Supported Answer Accuracy:** `37/37` (`100.0%`)
- **Unsupported Refusal Rate:** `3/3` (`100.0%`)
- **Citation Existence Accuracy:** `50/50` (`100.0%`)
- **Strict Citation Support:** `45/50` (`90.0%`)
- **Expected Section Recall:** `45/49` (`91.84%`)
- **Flagged Citation-Error Rows:** `6` (`EVAL-04`, `EVAL-06`, `EVAL-07`, `EVAL-14`, `EVAL-24`, `EVAL-37`)

### Classification Across the 20 Selected Audit Questions

| Classification | Count | Question IDs |
| :--- | :---: | :--- |
| **Verified correct** | 11 | EVAL-08, EVAL-09, EVAL-11, EVAL-12, EVAL-18, EVAL-20, EVAL-31, EVAL-35, EVAL-38, EVAL-39, EVAL-40 |
| **Requires human legal review** | 3 | EVAL-02, EVAL-05, EVAL-29 |
| **Partially supported** | 3 | EVAL-06, EVAL-07, EVAL-24 |
| **Incorrect citation** | 3 | EVAL-04, EVAL-14, EVAL-37 |
| **Unsupported answer** | 0 | — |

### Cross-Cutting Statutory & Technical Findings
1. **Zero fabricated provisions or broken links:** Every single cited provision (`50/50`) exists in SQLite with exact verbatim statutory text and valid `#section-{id}` links.
2. **Historical IT Act 2000 vs. Unparsed 2008 Amendment (`EVAL-02`, `EVAL-05`, `EVAL-06`, `EVAL-07`):** Answers citing `it_act_2000.pdf` accurately reflect the **Original Enactment (9 June 2000)** and display prominent **Historical Version Warnings**, but **require human legal review** before current-law reliance because the 2008 Amendment Act PDF is an unparsed scan (changing Section 66 & Section 43) and Jan Vishwas Act 2023 `Serial 32` amended Sections 44, 45, and 46.
3. **DPDP Removal of Difficulties Order `S.O. 5458(E)` (`EVAL-29`):** Section 9 (`Processing of personal data of children`) correctly displays both its G.S.R. 843(E) commencement warning (13 May 2027) and the S.O. 5458(E) note, warranting legal review of the modified Section 9(1) wording.
4. **Root Cause of Remaining Citation Errors (`EVAL-06`, `EVAL-07`, `EVAL-24` vs. `EVAL-04`, `EVAL-14`, `EVAL-37`):**
   - **Multi-clause omissions (`EVAL-06`, `EVAL-07`, `EVAL-24`):** Two-part queries drop the second distinct provision (Sec 45, Sec 46, Sec 3) because secondary filtering requires each citation to match global specific query tokens rather than checking coverage of *unmatched* clauses.
   - **Over-broad secondary citations (`EVAL-04`, `EVAL-14`, `EVAL-37`):** Generic token overlap lets related provisions in the same document (`IT Act Sec 79` on `EVAL-04`; `IT Rules 3 & 4` on `EVAL-14`; `IT Rules 12 & 18` on `EVAL-37`) occupy secondary citation slots.
5. **Minor Parser Tail Artifacts Observed:** Stored SQLite text for IT Act Sec 47 (`EVAL-07`), IT Rules Rule 7 (`EVAL-14`), and IT Rules Rule 10 (`EVAL-37`) preserves adjacent chapter/part headers from PDF layout boundaries (`THE CYBER REGULATIONS APPELLATE TRIBUNAL`, `CODE OF ETHICS... DIGITALMEDIA`, `SELF REGULATING MECHANISM - LEVEL I`).

---

## 2. Deep-Dive Investigation: All 6 Citation-Error Rows

### EVAL-04 — `Incorrect citation`
- **Question:** Does the Information Technology Act, 2000 apply to offences committed outside India and when are companies liable?
- **Actual Citations:** Act 75 (id=75), Act 85 (id=85), Act 79 (id=79)
- **Expected Supporting Sections:** Act 75 (id=75), Act 85 (id=85)
- **Flagged Incorrect / Non-Supporting Citations:** 79 (Network service providers not to be liable in certain cases)
- **Missing Expected Sections:** None
- **Why It Occurred & Legal Review:** Primary citations Section 75 (extraterritorial application) and Section 85 (offences by companies) accurately answer both parts of the question using stored IT Act 2000 text. However, a third spurious citation—Section 79 ('Network service providers not to be liable in certain cases')—was appended because it shared generic tokens ('liable', 'offence', 'contravention') and cleared the -0.12 hybrid cutoff (0.683 vs 0.768). Section 79 governs intermediary safe harbour, not company liability under Section 85.
- **Recommended Correction:** Tighten secondary-citation regulated-entity scoping so intermediary/network-service-provider safe-harbour provisions (Section 79) are excluded when company criminal/contravention liability (Section 85) is queried without intermediary intent.

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Expected & Cited:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **75 (Act to apply for offence or contravention commited outside India)** [PDF p. 23]
  > 75. Act to apply for offence or contravention commited outside India.
  > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to
  > any offence or contravention committed outside India by any person irrespective of his nationality.
  > (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention
  > committed outside India by any person if the act or conduct constituting the offence or contravention
  > involves a computer, computer system or computer network located in India.
- *Expected & Cited:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **85 (Offences by companies)** [PDF pp. 24-25]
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
  > or other officer shall also be deemed to be guilty of the contravention and shall be liable to
  > be proceeded against and punished accordingly.
  > Explanation.—For the purposes of this section,—
  > (i) "company" means any body corporate and includes a firm or other association of
  > individuals; and
  > (ii) "director", in relation to a firm, means a partner in the firm.
- *Spurious / Non-Supporting Cited Provision:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **79 (Network service providers not to be liable in certain cases)** [PDF pp. 23-24]
  > 79. Network service providers not to be liable in certain cases.
  > For the removal of doubts, it is hereby declared that no person providing any service as a
  > network service provider shall be liable under this Act, rules or regulations made thereunder for any
  > third party information or data made available by him if he proves that the offence or contravention
  > was committed without his knowledge or that he had exercised all due diligence to prevent the
  > commission of such offence or contravention.
  > Explanation.—For the purposes of this section, —
  > (a) "network service provider" means an intermediary;
  > (b) "third party information" means any information dealt with by a network service
  > provider in his capacity as an intermediary;
  > MISCELLANEOUS

### EVAL-06 — `Partially supported`
- **Question:** What penalties apply under the Information Technology Act, 2000 for failure to furnish returns or where no separate penalty is provided?
- **Actual Citations:** Act 44 (id=44)
- **Expected Supporting Sections:** Act 44 (id=44), Act 45 (id=45)
- **Flagged Incorrect / Non-Supporting Citations:** None
- **Missing Expected Sections:** 45 (Residuary penalty)
- **Why It Occurred & Legal Review:** Section 44 (failure to furnish information returns/books/records) is accurately cited and quoted verbatim, and its Historical Version Warning is shown. However, the second half of the question ('or where no separate penalty is provided') is NOT answered because Section 45 ('Residuary penalty', hybrid=0.733, semantic=0.680) was pruned by the secondary relative-coverage filter against Section 44 (hybrid=0.799). Additionally, Jan Vishwas Act, 2023 Serial 32 (effective 30.11.2023) substantially revised penalty amounts in both Section 44 and Section 45.
- **Recommended Correction:** Improve multi-clause secondary citation retention so a provision covering otherwise-unmatched query clauses ('no separate penalty is provided' -> Section 45) is not pruned for lacking the primary clause's tokens ('furnish returns'), and surface cross-instrument Jan Vishwas amendment links.

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Expected & Cited:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **44 (Penalty for failure to furnish information return, etc)** [PDF pp. 16-17]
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
- *Missing Expected Provision:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **45 (Residuary penalty)** [PDF p. 17]
  > 45. Residuary penalty.
  > Whoever contravenes any rules or regulations made under this Act, for .the
  > contravention of which no penalty has been separately provided, shall be liable to pay a
  > compensation not exceeding twenty-five thousand rupees to the person affected by such
  > contravention or a penalty not exceeding twenty-five thousand rupees.

### EVAL-07 — `Partially supported`
- **Question:** Who adjudicates contraventions under Chapter IX of the IT Act, 2000 and what factors must be taken into account when determining compensation?
- **Actual Citations:** Act 47 (id=47)
- **Expected Supporting Sections:** Act 46 (id=46), Act 47 (id=47)
- **Flagged Incorrect / Non-Supporting Citations:** None
- **Missing Expected Sections:** 46 (Power to adjudicate)
- **Why It Occurred & Legal Review:** Section 47 ('Factors to be taken into account by the adjudicating officer') is accurately cited for compensation factors, though its parsed SQLite tail includes a minor PDF page-17 header bleed ('THE CYBER REGULATIONS APPELLATE TRIBUNAL'). Crucially, the first part of the question ('Who adjudicates contraventions under Chapter IX') is missed because Section 46 ('Power to adjudicate', hybrid=0.643, semantic=0.541) fell just outside the -0.12 semantic gap from Section 47 (semantic=0.681). Section 46 was also later amended by Jan Vishwas Act, 2023 Serial 32.
- **Recommended Correction:** Support clause-split / marginal-term secondary retention so adjudication authority (Section 46) is retained alongside compensation factors (Section 47), and clean trailing chapter header text in a future corpus re-parse.

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Missing Expected Provision:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **46 (Power to adjudicate)** [PDF p. 17]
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
  > Government shall specify by order the matters and places with respect to which such
  > officers shall exercise their jurisdiction.
  > (5) Every adjudicating officer shall have the powers of a civil court which are
  > conferred oh the Cyber Appellate Tribunal under sub-section (2) of section 58, and—
  > (a) all proceedings before it shall be deemed to be judicial proceedings within
  > the meaning of sections 193 and 228 of the Indian Penal Code;
  > (b) shall be deemed to be a civil court for the purposes of sections 345 and
  > 346 of the Code of Criminal Procedure, 1973.
- *Expected & Cited:* `Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)` — **47 (Factors to be taken into account by the adjudicating officer)** [PDF p. 17]
  > 47. Factors to be taken into account by the adjudicating officer.
  > While adjudging the quantum of compensation under this Chapter, the adjudicating
  > officer shall have due regard to the following factors, namely:—
  > (a) the amount of gain of unfair advantage, wherever quantifiable, made as a
  > result of the default;
  > (b) the amount of loss caused to any person as a result of the default;
  > (c) the repetitive nature of the default
  > THE CYBER REGULATIONS APPELLATE
  > TRIBUNAL

### EVAL-14 — `Incorrect citation`
- **Question:** What is the legal consequence if an intermediary fails to observe the Information Technology Rules, 2021?
- **Actual Citations:** Rules 7 (id=154), Rules 4 (id=148), Rules 3 (id=146)
- **Expected Supporting Sections:** Rules 7 (id=154)
- **Flagged Incorrect / Non-Supporting Citations:** 4 (Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary]), 3 (Due diligence by an intermediary)
- **Missing Expected Sections:** None
- **Why It Occurred & Legal Review:** Primary citation Rule 7 ('Non-observance of Rules') directly and accurately answers the question (loss of Section 79(1) safe harbour and liability under the Act and BNS, 2023). However, Rules 4 and 3 were appended as 'Additional supporting corpus provisions' purely from generic keyword overlap ('intermediary', 'rules'); neither Rule 3 nor Rule 4 states the legal consequences of non-observance. Minor parser boundary bleed ('CODE OF ETHICS... DIGITALMEDIA') also appears at the end of Rule 7.
- **Recommended Correction:** Prevent appending substantive duty rules (Rules 3 & 4) when a single concise consequence/penalty rule (Rule 7) already fully covers operative-action tokens ('fails'/'consequence').

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Expected & Cited:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **7 (Non-observance of Rules)** [PDF p. 22]
  > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions
  > of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the
  > intermediary shall be liable for punishment under any law for the time being in force including the
  > provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)].
  > CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO
  > DIGITALMEDIA
- *Spurious / Non-Supporting Cited Provision:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **4 (Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary])** [PDF pp. 13-18]
  > 4. Additional due diligence to be observed by significant social media intermediary 4[and
  > online gaming intermediary].—(1) In addition to the due diligence observed under rule 3, a
  > 1 Ins. by G.S.R. 794(E), dated 28.10.2022 (w.e.f. 28.10.2022).
  > 2 Subs. by G.S.R. 275(E), dated 6.4.2023 for “Any person aggrieved by a decision of the Grievance Officer”.
  > 3 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 4 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > significant social media 1[intermediary, within three months from the date of notification of the
  > threshold under clause (v) of sub-rule (1) of rule 2, and an online gaming intermediary that enables
  > the users to access any permissible online real money game, shall] observe the following additional
  > due diligence while discharging its duties, namely:—
  > (a)
  > appoint a Chief Compliance Officer who shall be responsible for ensuring compliance
  > with the Act and rules made thereunder and shall be liable in any proceedings relating
  > to any relevant third-party information, data or communication link made available or
  > hosted by that intermediary where he fails to ensure that such intermediary observes due
  > diligence while discharging its duties under the Act and rules made thereunder:
  > Provided that no liability under the Act or rules made thereunder may be
  > imposed on such significant social media intermediary 2[or such online gaming
  > intermediary] without being given an opportunity of being heard.
  > Explanation.—For the purposes of this clause “Chief Compliance Officer” means a key
  > managerial personnel or such other senior employee of a significant social media
  > intermediary 3[or an online gaming intermediary, as the case may be,] who is resident
  > in India;
  > (b)
  > appoint a nodal contact person for 24x7 coordination with law enforcement agencies
  > and officers to ensure compliance to their orders or requisitions made in accordance
  > with the provisions of law or rules made thereunder.
  > 4[Explanation.—In this clause, “nodal contact person” means the employee of—
  > (i) a significant social media intermediary, other than its Chief Compliance Officer;
  > or
  > (ii) an online gaming intermediary,
  > who is resident in India;]
  > (c)
  > appoint a Resident Grievance Officer, who shall, subject to clause (b), be responsible
  > for the functions referred to in sub-rule (2) of rule 3.
  > Explanation.—For the purposes of this clause, “Resident Grievance Officer” means the
  > employee of a significant social media 5[intermediary or an online gaming intermediary,
  > as the case may be,] who is resident in India;
  > (d)
  > publish periodic compliance report every month mentioning the details of complaints
  > received and action taken 6[thereon, and, in respect of a significant social media
  > intermediary,] the number of specific communication links or parts of information that
  > the intermediary has removed or disabled access to in pursuance of any proactive
  > monitoring conducted by using automated tools or any other relevant information as
  > may be specified;
  > 1 Subs. by G.S.R. 275(E), dated 6.4.2023 for “intermediary shall, within three months from the date of notification of
  > the threshold under clause (v) of sub-rule (1) of rule 2,”.
  > 2 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 3 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 4 Subs. by G.S.R. 275(E), dated 6.4.2023 for the existing Explanation. The Explanation, before substitution, stood as
  > under:
  > “Explanation.—For the purposes of this clause “nodal contact person” means the employee of a significant social
  > media intermediary, other than the Chief Compliance Officer, who is resident in India;”.
  > 5 Subs. by G.S.R. 275(E), dated 6.4.2023 for “intermediary,”.
  > 6 Subs. by G.S.R. 275(E), dated 6.4.2023 for “thereon, and”.
  > 1[(1A) A significant social media intermediary which enables displaying, uploading, or publishing
  > any information on its computer resource shall, prior to such display, uploading, or publication,—
  > (a) require users to declare whether such information is synthetically generated information;
  > (b) deploy appropriate technical measures, including automated tools or other suitable
  > mechanisms, to verify the accuracy of such declaration, having regard to the nature, format,
  > and source of such information; and
  > (c) where such declaration or technical verification confirms that the information is
  > synthetically generated, ensure that the same is clearly and prominently displayed with an
  > appropriate label or notice, indicating that the content is synthetically generated:
  > Provided that where such intermediary becomes aware, or it is otherwise established, that
  > the intermediary knowingly permitted, promoted, or failed to act upon such synthetically generated
  > information in contravention of these rules, such intermediary shall be deemed to have failed to
  > exercise due diligence under this sub-rule.
  > Explanation.—For the removal of doubts, it is hereby clarified that the responsibility of the
  > significant social media intermediary shall extend to taking reasonable and proportionate technical
  > measures to verify the correctness of user declarations and to ensure that no synthetically generated
  > information is published without such declaration or label.]
  > (2) A significant social media intermediary providing services primarily in the nature of messaging
  > shall enable the identification of the first originator of the information on its computer resource as
  > may be required by a judicial order passed by a court of competent jurisdiction or an order passed
  > under section 69 by the Competent Authority as per the Information Technology (Procedure and
  > Safeguards for interception, monitoring and decryption of information) Rules, 2009, which shall be
  > supported with a copy of such information in electronic form:
  > Provided that an order shall only be passed for the purposes of prevention, detection,
  > investigation, prosecution or punishment of an offence related to the sovereignty and integrity of
  > India, the security of the State, friendly relations with foreign States, or public order, or of incitement
  > to an offence relating to the above or in relation with rape, sexually explicit material or child sexual
  > abuse material, punishable with imprisonment for a term of not less than five years:
  > Provided further that no order shall be passed in cases where other less intrusive means are
  > effective in identifying the originator of the information:
  > Provided also that in complying with an order for identification of the first originator, no
  > significant social media intermediary shall be required to disclose the contents of any electronic
  > message, any other information related to the first originator, or any information related to its other
  > users:
  > Provided also that where the first originator of any information on the computer resource of
  > an intermediary is located outside the territory of India, the first originator of that information within
  > the territory of India shall be deemed to be the first originator of the information for the purpose of
  > this clause.
  > (3) A significant social media intermediary that provides any service with respect to an information
  > or transmits that information on behalf of another person on its computer resource—
  > 1 Ins. by G.S.R. 120(E), dated 10.02.2026.
  > (a)
  > for direct financial benefit in a manner that increases its visibility or prominence, or
  > targets the receiver of that information; or
  > (b)
  > to which it owns a copyright, or has an exclusive license, or in relation with which it
  > has entered into any contract that directly or indirectly restricts the publication or
  > transmission of that information through any means other than those provided through
  > the computer resource of such social media intermediary,
  > shall make that information clearly identifiable to its users as being advertised, marketed, sponsored,
  > owned, or exclusively controlled, as the case may be, or shall make it identifiable as such in an
  > appropriate manner.
  > (4) A significant social media intermediary shall 1[deploy appropriate technical measures, including
  > automated tools or other suitable mechanisms] to proactively identify information that depicts any
  > act or simulation in any form depicting rape, child sexual abuse or conduct, whether explicit or
  > implicit, or any information which is exactly identical in content to information that has previously
  > been removed or access to which has been disabled on the computer resource of such intermediary
  > under clause (d) of sub-rule (1) of rule 3, and shall display a notice to any user attempting to access
  > such information stating that such information has been identified by the intermediary under the
  > categories referred to in this sub-rule:
  > Provided that the measures taken by the intermediary under this sub-rule shall be
  > proportionate having regard to the interests of free speech and expression, privacy of users on the
  > computer resource of such intermediary, including interests protected through the appropriate use
  > of technical measures:
  > Provided further that such intermediary shall implement mechanisms for appropriate human
  > oversight of measures deployed under this sub-rule, including a periodic review of any automated
  > tools deployed by such intermediary:
  > Provided also that the review of automated tools under this sub-rule shall evaluate the
  > automated tools having regard to the accuracy and fairness of such tools, the propensity of bias and
  > discrimination in such tools and the impact on privacy and security of such tools.
  > (5) 2[A significant social media intermediary and an online gaming intermediary who enables the
  > users to access any permissible online real money game] shall have a physical contact address in
  > India published on its website, mobile based application or both, as the case may be, for the purposes
  > of receiving the communication addressed to it.
  > (6) 3[A significant social media intermediary and an online gaming intermediary who enables the
  > users to access any permissible online real money game] shall implement an appropriate mechanism
  > for the receipt of complaints under sub-rule (2) of rule 3 and grievances in relation to the violation
  > of provisions under this rule, which shall enable the complainant to track the status of such complaint
  > or grievance by providing a unique ticket number for every complaint or grievance received by such
  > intermediary:
  > 1 Subs. by G.S.R. 120(E), dated 10.02.2026 for “endeavour to deploy technology-based measures, including automated
  > tools or other mechanisms”.
  > 2 Subs. by G.S.R. 275(E), dated 6.4.2023 for “The significant social media intermediary”.
  > 3 Subs. by G.S.R. 275(E), dated 6.4.2023 for “The significant social media intermediary”.
  > Provided that such intermediary shall, to the extent reasonable, provide such complainant
  > with reasons for any action taken or not taken by such intermediary in pursuance of the complaint
  > or grievance received by it.
  > (7) 1[A significant social media intermediary and an online gaming intermediary who enables the
  > users to access any permissible online real money game] shall enable users who register for their
  > services from India, or use their services in India, to voluntarily verify their accounts by using any
  > appropriate mechanism, including the active Indian mobile number of such users, and where any
  > user voluntarily verifies their account, such user shall be provided with a demonstrable and visible
  > mark of verification, which shall be visible to all users of the service:
  > Provided that the information received for the purpose of verification under this sub-rule
  > shall not be used for any other purpose, unless the user expressly consents to such use.
  > (8) Where a significant social media intermediary removes or disables access to any information,
  > data or communication link, under clause (b) of sub-rule (1) of rule 3 on its own accord, such
  > intermediary shall,—
  > (a)
  > ensure that prior to the time at which such intermediary removes or disables access,
  > it has provided the user who has created, uploaded, shared, disseminated, or modified
  > information, data or communication link using its services with a notification
  > explaining the action being taken and the grounds or reasons for such action;
  > (b)
  > ensure that the user who has created, uploaded, shared, disseminated, or modified
  > information using its services is provided with an adequate and reasonable
  > opportunity to dispute the action being taken by such intermediary and request for
  > the reinstatement of access to such information, data or communication link, which
  > may be decided within a reasonable time;
  > (c)
  > ensure that the Resident Grievance Officer of such intermediary maintains
  > appropriate oversight over the mechanism for resolution of any disputes raised by the
  > user under clause (b).
  > (9) The Ministry may call for such additional information from any significant social media
  > intermediary as it may consider necessary for the purposes of this part.
  > 2[(10) An online gaming intermediary who enables access to its users to any permissible online real
  > money game, shall display a demonstrable and visible mark of verification by an online gaming
  > self-regulatory body on such permissible online real money game.
  > (11) While informing the users of its rules and regulations, privacy policy, terms of service and user
  > agreements under clause (b) of sub-rule (1) of rule 3, an online gaming intermediary who enables
  > the users to access any permissible online real money game, shall include the following information
  > in respect of every such online games, namely:—
  > (a) the policy related to withdrawal or refund of the deposit made with the expectation of
  > earning winnings, the manner of determination and distribution of such winnings, and
  > the fees and other charges payable by the user;
  > (b) the know-your-customer procedure followed by it for verifying the identity of the users
  > of such online game;
  > (c) the measures taken for protection of deposit made by a user for such online game; and
  > 1 Subs. by G.S.R. 275(E), dated 6.4.2023 for “The significant social media intermediary”.
  > 2 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > (d) the framework referred to in rule 4A, relating to such online game.
  > (12) An online gaming intermediary shall, before accepting any deposit in cash or kind from any
  > user for a permissible online real money game, identify such user and verify his identity:
  > Provided that the procedure required to be followed by an entity regulated by the Reserve
  > Bank of India for identification and verification of a customer at the commencement of an account-
  > based relationship shall apply, mutatis mutandis, in identification and verification of the users of
  > such online gaming intermediary.
  > (13) An online gaming intermediary who enables the users to access any permissible online real
  > money game shall not itself finance by way of credit or enable financing to be offered by third party
  > for the purpose of playing such online game.]
- *Spurious / Non-Supporting Cited Provision:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **3 (Due diligence by an intermediary)** [PDF pp. 5-13]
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
  > (b) the rules and regulations, privacy policy or user agreement of the intermediary shall inform the user of its
  > computer resource not to host, display, upload, modify, publish, transmit, store, update or share any information
  > that,—
  > (i)
  > belongs to another person and to which the user does not have any right;
  > (ii)
  > is defamatory, obscene, pornographic, paedophilic, invasive of another’s privacy, including bodily
  > privacy, insulting or harassing on the basis of gender, libellous, racially or ethnically objectionable,
  > relating or encouraging money laundering or gambling, or otherwise inconsistent with or contrary to
  > the laws in force;
  > (iii) is harmful to child;
  > (iv) infringes any patent, trademark, copyright or other proprietary rights;
  > (v)
  > violates any law for the time being in force;
  > (vi) deceives or misleads the addressee about the origin of the message or knowingly and intentionally
  > communicates any information which is patently false or misleading in nature but may reasonably be
  > perceived as a fact;
  > (vii) impersonates another person;
  > (viii) threatens the unity, integrity, defence, security or sovereignty of India, friendly relations with foreign
  > States, or public order, or causes incitement to the commission of any cognisable offence or prevents
  > investigation of any offence or is insulting other nation;
  > (ix) contains software virus or any other computer code, file or program designed to interrupt, destroy or
  > limit the functionality of any computer resource;
  > (x)
  > is patently false and untrue, and is written or published in any form, with the intent to mislead or harass
  > a person, entity or agency for financial gain or to cause any injury to any person;”.
  > (b) the intermediary shall inform its rules and regulations, privacy policy and user
  > agreement to the user in English or any language specified in the Eighth Schedule to
  > the Constitution in the language of his choice and shall make reasonable efforts 1[by
  > itself, and to cause the users of its computer resource to not host], display, upload,
  > modify, publish, transmit, store, update or share any information that,—
  > (i)
  > belongs to another person and to which the user does not have any right;
  > (ii)
  > is obscene, pornographic, paedophilic, invasive of another’s privacy
  > including bodily privacy, insulting or harassing on the basis of gender,
  > racially or ethnically objectionable, relating or encouraging money
  > laundering or gambling,2[or an online game that causes user harm,] or
  > promoting enmity between different groups on the grounds of religion or
  > caste with the intent to incite violence;
  > (iii) is harmful to child;
  > (iv) infringes any patent, trademark, copyright or other proprietary rights;
  > (v)
  > deceives or misleads the addressee about the origin of the message or
  > knowingly and intentionally communicates any misinformation or
  > information which is patently false and untrue or misleading in nature 3[or, in
  > respect of any business of the Central Government, is identified as fake or
  > false or misleading by such fact check unit of the Central Government as the
  > Ministry may, by notification published in the Official Gazette, specify];
  > (vi) impersonates another person;
  > (vii) threatens the unity, integrity, defence, security or sovereignty of India,
  > friendly relations with foreign States, or public order, or causes incitement to
  > the commission of any cognisable offence, or prevents investigation of any
  > offence, or is insulting other nation;
  > (viii) contains software virus or any other computer code, file or program designed
  > to interrupt, destroy or limit the functionality of any computer resource;
  > 4[(ix) is in the nature of an online game that is not verified as a permissible online
  > game;
  > (x) is in the nature of advertisement or surrogate advertisement or promotion of
  > an online game that is not a permissible online game, or of any online gaming
  > intermediary offering such an online game;
  > (xi) violates any law for the time being in force;
  > Explanation.—In this clause, “user harm” and “harm” mean any effect which
  > is detrimental to a user or child, as the case may be;]]
  > 1 Subs. by G.S.R. 275(E), dated 6.4.2023 for “to cause the user of its computer resource not to host,”.
  > 2 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 3 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 4 Subs.by G.S.R. 275(E), dated 6.4.2023 for clause (ix). Clause (ix), before substitution, stood as under:
  > “(ix) violates any law for the time being in force;”.
  > 1[(c) an intermediary shall periodically inform its users, at least once every three months, in
  > a simple and effective manner through its rules and regulations, privacy policy, user
  > agreement, or any other appropriate means, in English or any language specified in the
  > Eighth Schedule to the Constitution, that—
  > (i) in case of non-compliance with such rules and regulations, privacy policy or user
  > agreement, by whatever name called, it has the right to terminate or suspend the
  > access or usage rights of the users to the computer resource immediately, or to
  > remove or disable access to non-compliant information, or both, as the case may
  > be;
  > (ii) where such non-compliance relates to the creation, generation, modification,
  > alteration, hosting, displaying, uploading, publishing, transmitting, storing,
  > updating, sharing or otherwise disseminating of information in contravention of
  > any law for the time being in force, the user who is responsible for such non-
  > compliance may be liable to penalty or punishment under the provisions of the
  > Act or any other applicable law; and
  > (iii) where such violation relates to the commission of an offence under any law for
  > the time being in force, such as 2[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)
  > read with the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of 2023)] or the
  > Protection of Children from Sexual Offences Act, 2012 (32 of 2012) which
  > requires such offence to be mandatorily reported, reporting of such offence to
  > the appropriate authority in accordance with the provisions of the applicable
  > law;]
  > 3[(ca) without prejudice to sub-clauses (i) and (ii) of clause (c), where an intermediary
  > referred to under sub-rule (3) offers a computer resource which enables, permits or
  > facilitates the creation, generation, modification, alteration, publication, transmission,
  > sharing, or dissemination of information as synthetically generated information, such
  > intermediary shall additionally inform its users that—
  > (i) directing, instructing or otherwise causing the computer resource of the
  > intermediary for creation, generation, modification, alteration publication,
  > transmission, sharing, or dissemination of information as synthetically generated
  > information in contravention of sub-clause (i) of clause (a) of sub-rule (3) may
  > attract penalty or punishment as may be applicable under any law for the time
  > being in force, including the provisions of the Act, the Bharatiya Nyaya Sanhita,
  > 2023 (45 of 2023), the Protection of Children from Sexual Offences Act, 2012
  > (32 of 2012), the Representation of the People Act, 1951 (43 of 1951), the
  > Indecent Representation of Women (Prohibition) Act, 1986 (60 of 1986), the
  > Sexual Harassment of Women at Workplace (Prevention, Prohibition And
  > 1 Subs. by G.S.R. 120(E), dated 10.02.2026 for “(c) an intermediary shall periodically inform its users, at least once
  > every year, that in case of non-compliance with rules and regulations, privacy policy or user agreement for access or
  > usage of the computer resource of such intermediary, it has the right to terminate the access or usage rights of the users
  > to the computer resource immediately or remove non-compliant information or both, as the case may be;”.
  > 2 Vide Corrigenda, published in the Gazette of India, Extra., Pt. II, Sec. 3, sub-sec. (i), vide G.S.R. 148(E), dated
  > 26.02.2026, to the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment
  > Rules, 2026, published in the Gazette of India, Extra., Pt. II, Sec. 3, sub-sec. (i), vide G.S.R. 120(E), dated 10.02.2026,
  > for “the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of 2023)”, read “the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)
  > read with the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of 2023)”.
  > 3 Ins. by G.S.R. 120(E), dated 10.02.2026.
  > Redressal) Act, 2013 (14 of 2013), and the Immoral Traffic (Prevention) Act,
  > 1956 (104 of 1956); and
  > (ii) any such contravention of sub-clause (i) of clause (a) of sub-rule (3) may lead
  > to—
  > (I) the immediate disabling of access to or removal of such information;
  > (II) suspension or termination of the user account of the user who violates this
  > sub-rule without vitiating the evidence;
  > (III) in accordance with applicable law, identification of such user and disclosure
  > of the identity of the violating user to the complainant, where such
  > complainant is a victim of, or an individual acting on behalf of a victim of,
  > such contravention; and
  > (IV) where such violation relates to the commission of an offence under any law
  > for the time being in force, including 1[the Bharatiya Nyaya Sanhita, 2023
  > (45 of 2023) read with the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of
  > 2023)] or the Protection of Children from Sexual Offences Act, 2012 (32 of
  > 2012) which requires such offence to be mandatorily reported, reporting of
  > such offence to the appropriate authority in accordance with the provisions
  > of the applicable law;
  > (cb) where an intermediary becomes aware, either on its own accord or upon receipt of actual
  > knowledge or on the basis of any grievance, complaint or information received under
  > these rules, of any violation of sub-rule (3), in relation to the creation, generation,
  > modification, alteration, hosting, displaying, uploading, publishing, transmitting,
  > storing, updating, sharing or otherwise dissemination of information as synthetically
  > generated information covered under sub-clause (ii) of clause (a), it shall take
  > expeditious and appropriate action, including those specified in sub-clause (ii) of clause
  > (ca);]
  > 2[(d)
  > an intermediary, on whose computer resource the information which is used to
  > commit an unlawful act which is prohibited under any law for the time being in force
  > 1 Vide Corrigenda, published in the Gazette of India, Extra., Pt. II, Sec. 3, sub-sec. (i), vide G.S.R. 148(E), dated
  > 26.02.2026, to the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment
  > Rules, 2026, published in the Gazette of India, Extra., Pt. II, Sec. 3, sub-sec. (i), vide G.S.R. 120(E), dated 10.02.2026,
  > for “the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of 2023)”, read “the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)
  > read with the Bharatiya Nagarik Suraksha Sanhita, 2023 (46 of 2023)”.
  > 2 Subs. by G.S.R. 775(E), dated 22.10.2025, for clause (d) (w.e.f. 15.11.2025). Clause (d), before substitution, stood as
  > under:
  > “(d) an intermediary, on whose computer resource the information is stored, hosted or published, upon
  > receiving actual knowledge in the form of an order by a court of competent jurisdiction or on being notified by
  > the Appropriate Government or its agency under clause (b) of sub-section (3) of section 79 of the Act, shall
  > not host, store or publish any unlawful information, which is prohibited under any law for the time being in
  > force in relation to the interest of the sovereignty and integrity of India; security of the State; friendly relations
  > with foreign States; public order; decency or morality; in relation to contempt of court; defamation; incitement
  > to an offence relating to the above, or any information which is prohibited under any law for the time being in
  > force:
  > Provided that any notification made by the Appropriate Government or its agency in relation to any
  > information which is prohibited under any law for the time being in force shall be issued by an authorised
  > agency, as may be notified by the Appropriate Government:
  > Provided further that if any such information is hosted, stored or published, the intermediary shall
  > remove or disable access to that information, as early as possible, but in no case later than thirty-six hours from
  > the receipt of the court order or on being notified by the Appropriate Government or its agency, as the case
  > may be:
  > in relation to the interest of the sovereignty and integrity of India; security of the
  > State; friendly relations with foreign States; public order; decency or morality; in
  > relation to contempt of court; defamation; incitement to an offence relating to the
  > above, or any information which is prohibited under any law for the time being in
  > force is hosted, displayed, published, transmitted or stored shall, upon receiving the
  > actual knowledge under clause (b) of sub-section (3) of section 79 of the Act on such
  > information, remove or disable access to such information within 1[three hours] of
  > the receipt of such actual knowledge, and such actual knowledge shall arise only in
  > the following manner, namely:—
  > (i) by an order of a court of competent jurisdiction; or
  > (ii) a reasoned intimation, in writing,—
  > (I) 2[issued by an officer authorised, by order in writing, for the purpose of
  > issuing such intimation] by the Appropriate Government or its agency,
  > being not below the rank of Joint Secretary or an officer equivalent in rank
  > or where an officer at such rank is not appointed, a Director or an officer
  > equivalent in rank, to the Government of India or to the State Government,
  > as the case may be, and, where so authorised, acting through a single
  > corresponding officer in its authorised agency, where such agency is so
  > appointed:
  > 3[Provided that where such intimation is to be issued by the police
  > administration, there may be one or more authorised officers, each not
  > below the rank of Deputy Inspector General of Police, especially
  > authorised by the Appropriate Government in this behalf:]
  > Provided further that all such intimations shall be subject to periodic
  > review by an officer not below the rank of the Secretary of the concerned
  > Appropriate Government once in every month to ensure that such
  > intimations are necessary, proportionate, and consistent with clause (b) of
  > sub-section (3) of section 79 of the Act and this clause;
  > (II) clearly specifying the legal basis and statutory provision invoked, the
  > nature of the unlawful act, and the specific uniform resource locator,
  > identifier or other electronic location of the information, data or
  > communication link required to be removed or disabled;]
  > Provided also that the removal or disabling of access to any information, data or communication link
  > within the categories of information specified under this clause, under clause (b) on a voluntary basis, or on
  > the basis of grievances received under sub-rule (2) by such intermediary, shall not amount to a violation of the
  > conditions of clauses (a) or (b) of sub-section (2) of section 79 of the Act;”
  > 1 Subs. by G.S.R. 120(E), dated 10.02.2026 for “thirty-six hours”.
  > 2 Subs. by G.S.R. 120(E), dated 10.02.2026 for “issued by an officer authorised for the purpose of issuing such
  > intimation”.
  > 3 Subs. by G.S.R. 120(E), dated 10.02.2026 for “Provided that where such intimation is to be issued by the police
  > administration, the authorised officer shall not be below the rank of Deputy Inspector General of Police, especially
  > authorised by the Appropriate Government in this behalf:”.
  > (e)
  > the temporary or transient or intermediate storage of information automatically by an
  > intermediary in a computer resource within its control as an intrinsic feature of that
  > computer resource, involving no exercise of any human, automated or algorithmic
  > editorial control for onward transmission or communication to another computer
  > resource shall not amount to hosting, storing or publishing any information referred
  > to under clause (d);
  > 1[(f)
  > the intermediary shall periodically, and at least once in a year, inform its users in
  > English or any language specified in the Eighth Schedule to the Constitution in the
  > language of his choice of its rules and regulations, privacy policy or user agreement
  > or any change in the rules and regulations, privacy policy or user agreement, as the
  > case may be:]
  > 2[Provided that an online gaming intermediary who enables the users to
  > access any permissible online real money game shall inform its users of such change
  > as soon as possible, but not later than twenty-four hours after the change is effected;]
  > (g)
  > where upon receiving actual knowledge under clause (d), on a voluntary basis on
  > violation of clause (b), or on the basis of grievances received under sub-rule (2), any
  > information has been removed or access to which has been disabled, the intermediary
  > shall, without vitiating the evidence in any manner, preserve such information and
  > associated records for one hundred and eighty days for investigation purposes, or for
  > such longer period as may be required by the court or by Government agencies who
  > are lawfully authorised;
  > (h)
  > where an intermediary collects information from a user for registration on the
  > computer resource, it shall retain his information for a period of one hundred and
  > eighty days after any cancellation or withdrawal of his registration, as the case may
  > be;
  > (i)
  > the intermediary shall take all reasonable measures to secure its computer resource
  > and information contained therein following the reasonable security practices and
  > procedures as prescribed in the Information Technology (Reasonable Security
  > Practices and Procedures and Sensitive Personal Information) Rules, 2011;
  > (j)
  > the intermediary shall, as soon as possible, but not later than seventy two hours 3[and
  > in case of an online gaming intermediary who enables the users to access any
  > permissible online real money game not later than twenty-four hours] of the receipt
  > of an order, provide information under its control or possession, or assistance to the
  > Government agency which is lawfully authorised for investigative or protective or
  > cyber security activities, for the purposes of verification of identity, or for the
  > prevention, detection, investigation, or prosecution, of offences under any law for the
  > time being in force, or for cyber security incidents:
  > 1 Subs. by G.S.R. 794(E), dated 28.10.2022 (w.e.f. 28.10.2022), for clause (f). Clause (f), before substitution stood as
  > under:
  > “(f) the intermediary shall periodically, and at least once in a year, inform its users of its rules and regulations,
  > privacy policy or user agreement or any change in the rules and regulations, privacy policy or user agreement,
  > as the case may be;”.
  > 2 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 3 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > Provided that any such order shall be in writing stating clearly the purpose
  > of seeking information or assistance, as the case may be;
  > (k)
  > the intermediary shall not knowingly deploy or install or modify technical
  > configuration of computer resource or become party to any act that may change or
  > has the potential to change the normal course of operation of the computer resource
  > than what it is supposed to perform thereby circumventing any law for the time being
  > in force:
  > Provided that the intermediary may develop, produce, distribute or employ
  > technological means for the purpose of performing the acts of securing the computer
  > resource and information contained therein;
  > (l)
  > the intermediary shall report cyber security incidents and share related information
  > with the Indian Computer Emergency Response Team in accordance with the policies
  > and procedures as mentioned in the Information Technology (The Indian Computer
  > Emergency Response Team and Manner of Performing Functions and Duties) Rules,
  > 2013.
  > 1[(m) the intermediary shall take all reasonable measures to ensure accessibility of its
  > services to users along with reasonable expectation of due diligence, privacy and
  > transparency;
  > (n)
  > the intermediary shall respect all the rights accorded to the citizens under the
  > Constitution, including in the articles 14, 19 and 21.]
  > (2) Grievance redressal mechanism of intermediary: (a) The intermediary shall prominently
  > publish on its website, mobile based application or both, as the case may be, the name of the
  > Grievance Officer and his contact details as well as mechanism by which a user or a victim may
  > make complaint against violation of the provisions of this rule or 2[sub-rules (11) to (13) of rule 4,
  > or in respect of] any other matters pertaining to the computer resources made available by it, and
  > the Grievance Officer shall-
  > 3[(i) acknowledge the complaint within twenty-four hours and resolve such complaint within a
  > period of 4[seven days] from the date of its receipt:
  > Provided that the complaint in the nature of request for removal of information or
  > communication link relating to clause (b) of sub-rule (1) of rule 3, except sub-clauses (i),
  > (iv) and 5[(xi)], shall be acted upon as expeditiously as possible and shall be resolved
  > within 6[thirty-six hours] of such reporting;
  > Provided further that appropriate safeguards may be developed by the intermediary to
  > avoid any misuse by users;]
  > 1 Ins. by G.S.R. 794(E), dated 28.10.2022 (w.e.f. 28.10.2022).
  > 2 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 3 Subs. by G.S.R. 794(E), dated 28.10.2022, for sub-clause (i) (w.e.f. 28.10.2022). Sub-clause (i), before substitution,
  > stood as under:
  > “(i) acknowledge the complaint within twenty four hours and dispose off such complaint within a period of fifteen
  > days from the date of its receipt;”.
  > 4 Subs. by G.S.R. 120(E), dated 10.02.2026 for “fifteen days”.
  > 5 Subs. by G.S.R. 275(E), dated 6.4.2023 for “(ix)”.
  > 6 Subs. by G.S.R. 120(E), dated 10.02.2026 for “seventy-two hours”.
  > (ii) receive and acknowledge any order, notice or direction issued by the Appropriate
  > Government, any competent authority or a court of competent jurisdiction.
  > 1[Explanation.—In this rule, “prominently publish” shall mean publishing in a clearly visible
  > manner on the home page of the website or the home screen of the mobile based application, or
  > both, as the case may be, or on a web page or an app screen directly accessible from the home page
  > or home screen.]
  > (b) The intermediary shall, within 2[two hours] from the receipt of a complaint made by an individual
  > or any person on his behalf under this sub-rule, in relation to any content which is prima facie in the
  > nature of any material which exposes the private area of such individual, shows such individual in
  > full or partial nudity or shows or depicts such individual in any sexual act or conduct, or is in the
  > nature of impersonation in an electronic form, including artificially morphed images of such
  > individual, take all reasonable and practicable measures to remove or disable access to such content
  > which is hosted, stored, published or transmitted by it:
  > (c) The intermediary shall implement a mechanism for the receipt of complaints under clause (b) of
  > this sub-rule which may enable the individual or person to provide details, as may be necessary, in
  > relation to such content or communication link.
  > 3[(3) Due diligence in relation to synthetically generated information: (a) Where an intermediary
  > offers a computer resource which may enable, permit, or facilitate the creation, generation,
  > modification, alteration, publication, transmission, sharing, or dissemination of information as
  > synthetically generated information, it shall ensure that,—
  > (i)
  > it deploys reasonable and appropriate technical measures, including automated tools or
  > other suitable mechanisms, to not allow any user to create, generate, modify, alter, publish,
  > transmit, share, or disseminate, as the case may be, any such synthetically generated
  > information that violates any law for the time being in force, including the Act, Bharatiya
  > Nyaya Sanhita, 2023 (45 of 2023), Protection of Children from Sexual Offences Act, 2012
  > (32 of 2012), Explosive Substances Act, 1908 (6 of 1908), and includes any such
  > synthetically generated information that,—
  > (I)
  > contains child sexual exploitative and abuse material, non-consensual
  > intimate imagery content, or is obscene, pornographic, paedophilic, invasive
  > of another person’s privacy, including bodily privacy, vulgar, indecent or
  > sexually explicit; or
  > (II)
  > results in the creation, generation, modification or alteration of any false
  > document or false electronic record; or
  > (III)
  > relates to the preparation, development or procurement of explosive material,
  > arms or ammunition; or
  > (IV)
  > falsely depicts or portrays a natural person or real-world event by
  > misrepresenting, in a manner that is likely to deceive, such person’s identity,
  > voice, conduct, action, statement, or such event as having occurred, with or
  > without the involvement of natural person; and
  > 1 Ins. by G.S.R. 275(E), dated 6.4.2023.
  > 2 Subs. by G.S.R. 120(E), dated 10.02.2026 for “twenty-four hours”.
  > 3 Ins. by G.S.R. 120(E), dated 10.02.2026.
  > (ii) every such information not covered under sub-clause (i) of clause (a) is prominently
  > labelled in a manner that ensures prominent visibility in the visual display that is easily
  > noticeable and adequately perceivable, or, in the case of audio content, through a
  > prominently prefixed audio disclosure, that can be used to immediately identify that such
  > information is synthetically generated information which has been created, generated,
  > modified or altered using a computer resource and such information shall be embedded
  > with a permanent metadata or other appropriate technical provenance mechanisms, to the
  > extent technically feasible, including a unique identifier, to identify the computer resource
  > of the intermediary used to create, generate, modify or alter such information;
  > (b) the intermediary shall not enable the modification, suppression or removal of the label,
  > permanent metadata, including the unique identifier, displayed or embedded in accordance with sub-
  > clause (ii) of clause (a).]

### EVAL-24 — `Partially supported`
- **Question:** When does the DPDP Act, 2023 apply to digital personal data and what are the lawful grounds for processing?
- **Actual Citations:** Act 4 (id=102)
- **Expected Supporting Sections:** Act 3 (id=101), Act 4 (id=102)
- **Flagged Incorrect / Non-Supporting Citations:** None
- **Missing Expected Sections:** 3 (Application of Act)
- **Why It Occurred & Legal Review:** Section 4 ('Grounds for processing personal data': consent or certain legitimate uses for a lawful purpose) is accurately cited and quoted with its G.S.R. 843(E) commencement warning. However, the first half of the question ('When does the DPDP Act, 2023 apply to digital personal data') is NOT answered because Section 3 ('Application of Act', hybrid=0.663, semantic=0.621) was pruned by relative specific-token coverage against Section 4 since Section 3 lacks 'lawful'/'grounds'.
- **Recommended Correction:** Adjust multi-clause secondary selection so a provision strongly matching an uncovered clause ('apply to digital personal data' -> Section 3 'Application of Act') is retained alongside Section 4.

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Missing Expected Provision:* `Digital Personal Data Protection Act, 2023` — **3 (Application of Act)** [PDF pp. 3-4]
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
- *Expected & Cited:* `Digital Personal Data Protection Act, 2023` — **4 (Grounds for processing personal data)** [PDF p. 4]
  > 4. (1) A person may process the personal data of a Data Principal only in accordance
  > with the provisions of this Act and for a lawful purpose,—
  > (a) for which the Data Principal has given her consent; or
  > (b) for certain legitimate uses.
  > (2) For the purposes of this section, the expression “lawful purpose” means any
  > purpose which is not expressly forbidden by law.

### EVAL-37 — `Incorrect citation`
- **Question:** How are grievances against publishers of news and digital curated content furnished and processed under Part III of the IT Rules, 2021?
- **Actual Citations:** Rules 10 (id=157), Rules 18 (id=165), Rules 12 (id=159)
- **Expected Supporting Sections:** Rules 9 (id=156), Rules 10 (id=157)
- **Flagged Incorrect / Non-Supporting Citations:** 18 (Furnishing of information), 12 (Self-regulating body)
- **Missing Expected Sections:** 9 (Observance and adherence to the Code)
- **Why It Occurred & Legal Review:** Primary citation Rule 10 ('Furnishing and processing of grievance') accurately answers complainant filing, 24-hour acknowledgement, 15-day publisher decision, and 15-day escalation/appeal tiers. However: (1) expected Rule 9 ('Observance and adherence to the Code', specifically Rule 9(3) establishing the three-tier grievance mechanism) was not retrieved into top results; (2) Rule 18 ('Furnishing of information') is an INCORRECT citation (it concerns entity registration & monthly compliance reporting to the Ministry, matched falsely via 'furnishing' and 'news/online curated content'); and (3) Rule 12 ('Self-regulating body') governs Level II body composition/powers rather than the furnishing/processing flow itself. Rule 10's stored tail also carries a minor 'SELF REGULATING MECHANISM - LEVEL I' bleed.
- **Recommended Correction:** Require action alignment for 'grievance furnishing/processing' so administrative ministry-reporting rules (Rule 18 'Furnishing of information') are rejected, and strengthen retrieval linkage between 'Part III / publisher grievance' and Rule 9(3).

**Official Corpus Supporting Text (Verbatim from SQLite):**
- *Missing Expected Provision:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **9 (Observance and adherence to the Code)** [PDF p. 23]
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
- *Expected & Cited:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **10 (Furnishing and processing of grievance)** [PDF p. 23]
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
  > and convey its decision in the form of a guidance or advisory to the publisher, and
  > inform the complainant of such decision within a period of fifteen days.
  > (e) where the complainant is not satisfied with the decision of the self-regulating body, it
  > may, within fifteen days of such decision, prefer an appeal to the Oversight Mechanism
  > referred to in rule 13 for resolution.
  > SELF REGULATING MECHANISM - LEVEL I
- *Spurious / Non-Supporting Cited Provision:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **18 (Furnishing of information)** [PDF p. 28]
  > 18. Furnishing of information.—(1) A publisher of news and current affairs content and a
  > publisher of online curated content operating in the territory of India, shall inform the Ministry about
  > the details of its entity by furnishing information along with such documents as may be specified,
  > for the purpose of enabling communication and coordination.
  > (2) The information referred to in sub-rule (1) shall be furnished within a period of thirty days of
  > the publication of these rules, and where such publisher begins operation in the territory of India or
  > comes into existence after commencement of these rules, within thirty days from the date of start of
  > its operations in the territory of India or its coming into existence, as the case may be.
  > (3) The publisher of news and current affairs content and the publisher of online curated content
  > shall publish periodic compliance report every month mentioning the details of grievances received
  > and action taken thereon.
  > (4) The Ministry may call for such additional information from the publisher as it may consider
  > necessary for the implementation of this Rule.
  > MISCELLANEOUS
- *Spurious / Non-Supporting Cited Provision:* `Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021` — **12 (Self-regulating body)** [PDF pp. 24-25]
  > 12. Self-regulating body.—(1) There may be one or more self-regulatory bodies of publishers,
  > being an independent body constituted by publishers or their associations.
  > (2) The self-regulatory body referred to in sub-rule (1) shall be headed by a retired judge of the
  > Supreme Court, a High Court, or an independent eminent person from the field of media,
  > broadcasting, entertainment, child rights, human rights or such other relevant field, and have other
  > members, not exceeding six, being experts from the field of media, broadcasting, entertainment,
  > child rights, human rights and such other relevant fields.
  > (3) The self-regulating body shall, after its constitution in accordance with sub-rule (2), register
  > itself with the Ministry within a period of thirty days from the date of notification of these rules, and
  > where a self-regulating body is constituted after such period, within thirty days from the date of its
  > constitution:
  > Provided that before grant of registration to the self-regulating body, the Ministry shall
  > satisfy itself that the self-regulating body has been constituted in accordance with sub-rule (2) and
  > has agreed to perform the functions laid down in sub-rules (4) and (5).
  > (4) The self-regulating body shall perform the following functions, namely:—
  > (a) oversee and ensure the alignment and adherence by the publisher to the Code of Ethics;
  > (b) provide guidance to publishers on various aspects of the Code of Ethics;
  > (c) address grievances which have not been resolved by publishers within the specified
  > period of fifteen days;
  > (d) hear appeals filed by the complainant against the decision of publishers;
  > (e) issue such guidance or advisories to such publishers as specified in sub-rule (5) for
  > ensuring compliance to the Code of Ethics.
  > (5) The self-regulating body while disposing a grievance or an appeal referred to it in sub-rule (4)
  > may issue following guidance or advisories to the publishers as under, namely:—
  > (a)
  > warning, censuring, admonishing or reprimanding the publisher; or
  > (b)
  > requiring an apology by the publisher; or
  > (c)
  > requiring the publisher to include a warning card or a disclaimer; or
  > (d)
  > in case of online curated content, direct the publisher to,—
  > (i)
  > reclassify ratings of relevant content;
  > (ii) make appropriate modification in the content descriptor, age classification and
  > access control measures;
  > (iii) edit synopsis of relevant content; or
  > (e)
  > in case of any content where it is satisfied that there is a need for taking action to delete
  > or modify the content for preventing incitement to the commission of a cognizable
  > offence relating to public order, or in relation to the reasons enumerated in sub-section
  > (1) of section 69A of the Act, refer such content to the Ministry for consideration by
  > the Oversight Mechanism referred to in rule 13 for appropriate action.
  > (6) Where the self-regulating body is of the opinion that there is no violation of the Code of Ethics,
  > it shall convey such decision to the complainant and such entity.
  > (7) Where a publisher fails to comply with the guidance or advisories of the self-regulating body
  > within the time specified in such guidance or advisory, the self-regulating body shall refer the matter
  > to the Oversight Mechanism referred to in rule 13 within fifteen days of expiry of the specified date.
  > OVERSIGHT MECHANISM — LEVEL III

---

## 3. Manual Verification of All 20 Selected Questions

### 1. EVAL-02 — IT Act offences [`Requires human legal review`]
- **Original Question:** How does Section 66 of the Information Technology Act, 2000 define hacking with a computer system?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 66 (`/documents/1#section-66`)
- **Expected Reference Sections:** Act 66
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 66 (Hacking with computer system) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 20]:
  > 
  > (1) Whoever with the intent to cause or knowing that he is likely to cause wrongful loss or damage to the public or any person destroys or deletes or alters any information residing in a computer resource or diminishes its value or utility or affects it injuriously by any means, commits hack: (2) Whoever commits hacking shall be punished with imprisonment up to three years, or with fine which may extend upto two lakh rupees, or with both.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 66 (Hacking with computer system)** [PDF p. 20]:
    > 66. Hacking with computer system.
    > (1) Whoever with the intent to cause or knowing that he is likely to cause wrongful
    > loss or damage to the public or any person destroys or deletes or alters any information
    > residing in a computer resource or diminishes its value or utility or affects it injuriously by
    > any means, commits hack:
    > (2) Whoever commits hacking shall be punished with imprisonment up to three years,
    > or with fine which may extend upto two lakh rupees, or with both.
- **Audit Assessment:** Answer quotes verbatim subsections (1) and (2) of Section 66 ('Hacking with computer system') from the stored Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) and displays the mandatory Historical Version Warning. No unsupported claims appear relative to the stored 2000 text. However, in current Indian law, Section 66 was substituted by the IT (Amendment) Act, 2008 ('Computer related offences'), whose official PDF in the corpus is an unparsed image-only scan (0 parsed sections). Requires practitioner verification before relying on original 2000 wording as current law.
- **Recommended Fix:** Keep original-text fidelity + Historical Version Warning; optional future enhancement is OCR/consolidated IT Act ingestion if an official text-layer consolidated Act is verified.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 2. EVAL-04 — IT Act offences [`Incorrect citation`]
- **Original Question:** Does the Information Technology Act, 2000 apply to offences committed outside India and when are companies liable?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 75 (`/documents/1#section-75`), Act 85 (`/documents/1#section-85`), Act 79 (`/documents/1#section-79`)
- **Expected Reference Sections:** Act 75, Act 85
- **Each Citation Genuinely Supports Answer?:** `False` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 75 (Act to apply for offence or contravention commited outside India) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 23]:
  > 
  > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to any offence or contravention committed outside India by any person irrespective of his nationality. (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention committed outside India by any person if the act or conduct constituting the offence or contravention involves a computer, computer system or computer network located in India.
  > 
  > Additional supporting corpus provisions: Section 85 (Offences by companies) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000); Section 79 (Network service providers not to be liable in certain cases) in Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000).
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 75 (Act to apply for offence or contravention commited outside India)** [PDF p. 23]:
    > 75. Act to apply for offence or contravention commited outside India.
    > (1) Subject to the provisions of sub-section (2), the provisions of this Act shall apply also to
    > any offence or contravention committed outside India by any person irrespective of his nationality.
    > (2) For the purposes of sub-section (1), this Act shall apply to an offence or contravention
    > committed outside India by any person if the act or conduct constituting the offence or contravention
    > involves a computer, computer system or computer network located in India.
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 85 (Offences by companies)** [PDF pp. 24-25]:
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
    > or other officer shall also be deemed to be guilty [... full text stored verbatim in SQLite & JSON audit artifact]
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 79 (Network service providers not to be liable in certain cases)** [PDF pp. 23-24]:
    > 79. Network service providers not to be liable in certain cases.
    > For the removal of doubts, it is hereby declared that no person providing any service as a
    > network service provider shall be liable under this Act, rules or regulations made thereunder for any
    > third party information or data made available by him if he proves that the offence or contravention
    > was committed without his knowledge or that he had exercised all due diligence to prevent the
    > commission of such offence or contravention.
    > Explanation.—For the purposes of this section, —
    > (a) "network service provider" means an intermediary;
    > (b) "third party information" means any information dealt with by a network service
    > provider in his capacity as an intermediary;
    > MISCELLANEOUS
- **Audit Assessment:** Primary citations Section 75 (extraterritorial application) and Section 85 (offences by companies) accurately answer both parts of the question using stored IT Act 2000 text. However, a third spurious citation—Section 79 ('Network service providers not to be liable in certain cases')—was appended because it shared generic tokens ('liable', 'offence', 'contravention') and cleared the -0.12 hybrid cutoff (0.683 vs 0.768). Section 79 governs intermediary safe harbour, not company liability under Section 85.
- **Recommended Fix:** Tighten secondary-citation regulated-entity scoping so intermediary/network-service-provider safe-harbour provisions (Section 79) are excluded when company criminal/contravention liability (Section 85) is queried without intermediary intent.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 3. EVAL-05 — Penalties and compensation [`Requires human legal review`]
- **Original Question:** What does Section 43 of the Information Technology Act, 2000 address regarding penalty for damage to a computer or computer system?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 43 (`/documents/1#section-43`)
- **Expected Reference Sections:** Act 43
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 43 (Penalty for damage to computer, computer system, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 15-16]:
  > 
  > If any person without permission of the owner or any other person who is incharge of a computer, computer system or computer network, — (a) accesses or secures access to such computer, computer system or computer network; [...] he shall be liable to pay damages by way of compensation not exceeding one crore rupees to the person so affected.
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 43 (Penalty for damage to computer, computer system, etc)** [PDF pp. 15-16]:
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
    > computer system or computer network in contravention of the [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Verbatim clauses (a)-(h) and Explanation of Section 43 from stored IT Act 2000 match SQLite section_id=43 exactly, with no unsupported claims and a clear Historical Version Warning. Flagged as Requires human legal review solely because the IT (Amendment) Act, 2008 added clauses (i)-(j) and removed the one-crore-rupee statutory cap in Section 43 (2008 PDF is currently an unparsed image scan in the corpus).
- **Recommended Fix:** No immediate retrieval change needed; preserve Historical Version Warning and document statutory ceiling difference from post-2008 law.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 4. EVAL-06 — Penalties and compensation [`Partially supported`]
- **Original Question:** What penalties apply under the Information Technology Act, 2000 for failure to furnish returns or where no separate penalty is provided?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 44 (`/documents/1#section-44`)
- **Expected Reference Sections:** Act 44, Act 45
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 44 (Penalty for failure to furnish information return, etc) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF pp. 16-17]:
  > 
  > If any person who is required under this Act or any rules or regulations made thereunder to— (a) furnish any document, return or report to the Controller or ?he Certifying Authority fails to furnish the same, he shall be liable to a penalty not exceeding one lakh and fifty thousand rupees for each such failure;
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 44 (Penalty for failure to furnish information return, etc)** [PDF pp. 16-17]:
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
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 45 (Residuary penalty)** [PDF p. 17]:
    > 45. Residuary penalty.
    > Whoever contravenes any rules or regulations made under this Act, for .the
    > contravention of which no penalty has been separately provided, shall be liable to pay a
    > compensation not exceeding twenty-five thousand rupees to the person affected by such
    > contravention or a penalty not exceeding twenty-five thousand rupees.
- **Audit Assessment:** Section 44 (failure to furnish information returns/books/records) is accurately cited and quoted verbatim, and its Historical Version Warning is shown. However, the second half of the question ('or where no separate penalty is provided') is NOT answered because Section 45 ('Residuary penalty', hybrid=0.733, semantic=0.680) was pruned by the secondary relative-coverage filter against Section 44 (hybrid=0.799). Additionally, Jan Vishwas Act, 2023 Serial 32 (effective 30.11.2023) substantially revised penalty amounts in both Section 44 and Section 45.
- **Recommended Fix:** Improve multi-clause secondary citation retention so a provision covering otherwise-unmatched query clauses ('no separate penalty is provided' -> Section 45) is not pruned for lacking the primary clause's tokens ('furnish returns'), and surface cross-instrument Jan Vishwas amendment links.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 5. EVAL-07 — Penalties and compensation [`Partially supported`]
- **Original Question:** Who adjudicates contraventions under Chapter IX of the IT Act, 2000 and what factors must be taken into account when determining compensation?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 47 (`/documents/1#section-47`)
- **Expected Reference Sections:** Act 46, Act 47
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 47 (Factors to be taken into account by the adjudicating officer) of the Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) [PDF p. 17]:
  > 
  > While adjudging the quantum of compensation under this Chapter, the adjudicating officer shall have due regard to the following factors, namely:— (a) the amount of gain of unfair advantage, wherever quantifiable, made as a result of the default;
  > 
  > Source & commencement note: HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 (Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE).
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 47 (Factors to be taken into account by the adjudicating officer)** [PDF p. 17]:
    > 47. Factors to be taken into account by the adjudicating officer.
    > While adjudging the quantum of compensation under this Chapter, the adjudicating
    > officer shall have due regard to the following factors, namely:—
    > (a) the amount of gain of unfair advantage, wherever quantifiable, made as a
    > result of the default;
    > (b) the amount of loss caused to any person as a result of the default;
    > (c) the repetitive nature of the default
    > THE CYBER REGULATIONS APPELLATE
    > TRIBUNAL
  - **Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 46 (Power to adjudicate)** [PDF p. 17]:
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
    > Governmen [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Section 47 ('Factors to be taken into account by the adjudicating officer') is accurately cited for compensation factors, though its parsed SQLite tail includes a minor PDF page-17 header bleed ('THE CYBER REGULATIONS APPELLATE TRIBUNAL'). Crucially, the first part of the question ('Who adjudicates contraventions under Chapter IX') is missed because Section 46 ('Power to adjudicate', hybrid=0.643, semantic=0.541) fell just outside the -0.12 semantic gap from Section 47 (semantic=0.681). Section 46 was also later amended by Jan Vishwas Act, 2023 Serial 32.
- **Recommended Fix:** Support clause-split / marginal-term secondary retention so adjudication authority (Section 46) is retained alongside compensation factors (Section 47), and clean trailing chapter header text in a future corpus re-parse.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 6. EVAL-08 — Penalties and compensation [`Verified correct`]
- **Original Question:** How are monetary penalties imposed and quantified under Section 33 and the Schedule of the Digital Personal Data Protection Act, 2023?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 33 (`/documents/2#section-131`), Act The Schedule (`/documents/2#section-143`)
- **Expected Reference Sections:** Act 33, Act The Schedule
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027).
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 33 (Penalties) of the Digital Personal Data Protection Act, 2023 [PDF pp. 16-17]:
  > 
  > 33. (1) If the Board determines on conclusion of an inquiry that breach of the provisions of this Act or the rules made thereunder by a person is significant, it may, after giving the person an opportunity of being heard, impose such monetary penalty specified in the Schedule. (2) While determining the amount of monetary penalty to be imposed under sub-section (1), the Board shall have regard to the following matters, namely:— (a) the nature, gravity and duration of the breach;
  > 
  > Additional supporting corpus provisions: Section The Schedule (The Schedule) in Digital Personal Data Protection Act, 2023.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Act, 2023 — 33 (Penalties)** [PDF pp. 16-17]:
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
  - **Digital Personal Data Protection Act, 2023 — The Schedule (The Schedule)** [PDF p. 21]:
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
    > crore rupe [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Cites both DPDP Act Section 33 (Penalties—Board inquiry & factors (a)-(g)) and The Schedule (statutory penalty ceilings up to Rs 250 crore / Rs 200 crore / Rs 150 crore), includes exact statutory quotations from both, and displays the accurate G.S.R. 843(E) Commencement Warning (in force 13 May 2027).
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 7. EVAL-09 — Penalties and compensation [`Verified correct`]
- **Original Question:** What penalty amendments to the Information Technology Act, 2000 are contained in Serial 32 of the Jan Vishwas (Amendment of Provisions) Act, 2023?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Amendment Serial 32 (`/documents/9#section-202`)
- **Expected Reference Sections:** Amendment Serial 32
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Version Note: Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section Serial 32 (Amendments to the Information Technology Act, 2000 (21 of 2000)) of the Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32) [PDF pp. 60-62]:
  > 
  > 60 THE GAZETTE OF INDIA EXTRAORDINARY [PART II— (1) (2) (3) (4) (5) order, he shall, in addition to the penalty, be punishable with fine of one lakh rupees or imprisonment for a term which may extend to one year, or with both.". (B) In section 42, in sub-section (2), for the words "punishable with imprisonment for a term which may extend to three years, or with fine, or with both", the words "liable to penalty of a sum equal to one-half per cent. of the total sales or turnover, as the case may be, in business or of the gross receipts in profession as computed in the
  > 
  > Source & commencement note: Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf.
- **Exact Supporting Text from Official Corpus:**
  - **Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32) — Serial 32 (Amendments to the Information Technology Act, 2000 (21 of 2000))** [PDF pp. 60-62]:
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
    > "liable to pen [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Correctly routes across IT Act and Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32), citing Serial 32 (PDF pp. 60-62) with effective date 30.11.2023 vide S.O. 4745(E) and quoting the exact substitutions to IT Act Sections 33(2), 44, 45, etc. Note: the multi-column Gazette extract includes neighbouring Serial 31 tail text at the top of page 60 before Serial 32 begins—faithful to the official Gazette PDF page extraction.
- **Recommended Fix:** None required; optional future Gazette parser refinement to trim Serial 31 preamble before '32. 2000 21 The Information Technology Act, 2000'.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 8. EVAL-11 — Intermediary obligations [`Verified correct`]
- **Original Question:** What due diligence obligations must an intermediary observe under Rule 3 of the IT Rules, 2021?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 3 (`/documents/3#section-146`)
- **Expected Reference Sections:** Rules 3
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 3 (Due diligence by an intermediary) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF pp. 5-13]:
  > 
  > 3. (1) Due diligence by an intermediary: An intermediary, including 1[a social media intermediary, a significant social media intermediary and an online gaming intermediary], shall observe the following due diligence while discharging its duties, namely:— 2[(a) the intermediary shall prominently publish on its website, mobile based application or both, as the case may be, the rules and regulations, privacy policy and user agreement in English or any language specified in the Eighth Schedule to the Constitution for access or usage of its computer resource by any person in the language of his choice
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 3 (Due diligence by an intermediary)** [PDF pp. 5-13]:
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
    > (b) the rules and regulations, privacy policy or user agre [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites Rule 3 ('Due diligence by an intermediary') of the consolidated IT Rules, 2021 updated 10.02.2026 incorporating Corrigendum G.S.R. 148(E), quoting statutory due diligence duties under Rule 3(1)(a)-(b) cleanly.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 9. EVAL-12 — Intermediary obligations [`Verified correct`]
- **Original Question:** Where and within what timeframe can a user appeal against a Grievance Officer decision of an intermediary under the IT Rules, 2021?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 3A (`/documents/3#section-147`)
- **Expected Reference Sections:** Rules 3A
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 3A (Appeal to Grievance Appellate Committee(s)) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 13]:
  > 
  > 3A. Appeal to Grievance Appellate Committee(s).—(1) The Central Government shall, by notification, establish one or more Grievance Appellate Committees within three months from the date of commencement of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment Rules, 2022. (2) Each Grievance Appellate Committee shall consist of a chairperson and two whole time members appointed by the Central Government, of which one shall be a member ex-officio and two shall be independent members. (3) 2[Any person who is aggrieved by a decision of the Grievance Officer or whose grievance is not
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 3A (Appeal to Grievance Appellate Committee(s))** [PDF p. 13]:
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
    > (5) While d [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites Rule 3A ('Appeal to Grievance Appellate Committee(s)'), quoting sub-rules (1)-(7) including the 30-day appeal window from Grievance Officer decision (Rule 3A(3)), 30-day disposal endeavour (Rule 3A(4)), online mode (Rule 3A(6)), and intermediary compliance upload (Rule 3A(7)).
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 10. EVAL-14 — Intermediary obligations [`Incorrect citation`]
- **Original Question:** What is the legal consequence if an intermediary fails to observe the Information Technology Rules, 2021?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 7 (`/documents/3#section-154`), Rules 4 (`/documents/3#section-148`), Rules 3 (`/documents/3#section-146`)
- **Expected Reference Sections:** Rules 7
- **Each Citation Genuinely Supports Answer?:** `False` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 7 (Non-observance of Rules) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 22]:
  > 
  > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the intermediary shall be liable for punishment under any law for the time being in force including the provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)]. CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO DIGITALMEDIA
  > 
  > Additional supporting corpus provisions: Rule 4 (Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary]) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021; Rule 3 (Due diligence by an intermediary) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 7 (Non-observance of Rules)** [PDF p. 22]:
    > 7. Non-observance of Rules.—Where an intermediary fails to observe these rules, the provisions
    > of sub-section (1) of section 79 of the Act shall not be applicable to such intermediary and the
    > intermediary shall be liable for punishment under any law for the time being in force including the
    > provisions of the Act and 1[the Bharatiya Nyaya Sanhita, 2023 (45 of 2023)].
    > CODE OF ETHICS AND PROCEDURE AND SAFEGUARDS IN RELATION TO
    > DIGITALMEDIA
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 4 (Additional due diligence to be observed by significant social media intermediary 4[and online gaming intermediary])** [PDF pp. 13-18]:
    > 4. Additional due diligence to be observed by significant social media intermediary 4[and
    > online gaming intermediary].—(1) In addition to the due diligence observed under rule 3, a
    > 1 Ins. by G.S.R. 794(E), dated 28.10.2022 (w.e.f. 28.10.2022).
    > 2 Subs. by G.S.R. 275(E), dated 6.4.2023 for “Any person aggrieved by a decision of the Grievance Officer”.
    > 3 Ins. by G.S.R. 275(E), dated 6.4.2023.
    > 4 Ins. by G.S.R. 275(E), dated 6.4.2023.
    > significant social media 1[intermediary, within three months from the date of notification of the
    > threshold under clause (v) of sub-rule (1) of rule 2, and an online gaming intermediary that enables
    > the users to access any permissible online real money game, shall] observe the following additional
    > due diligence while discharging its duties, namely:—
    > (a)
    > appoint a Chief Compliance Officer who shall be responsible for ensuring compliance
    > with the Act and rules made thereunder and shall be liable in any proceedings relating
    > to any relevant third-party information, data or communication link made available or
    > hosted by that intermediary where he fails to ensure that such intermediary observes due
    > diligence while discharging its duties under the Act and rules m [... full text stored verbatim in SQLite & JSON audit artifact]
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 3 (Due diligence by an intermediary)** [PDF pp. 5-13]:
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
    > (b) the rules and regulations, privacy policy or user agre [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Primary citation Rule 7 ('Non-observance of Rules') directly and accurately answers the question (loss of Section 79(1) safe harbour and liability under the Act and BNS, 2023). However, Rules 4 and 3 were appended as 'Additional supporting corpus provisions' purely from generic keyword overlap ('intermediary', 'rules'); neither Rule 3 nor Rule 4 states the legal consequences of non-observance. Minor parser boundary bleed ('CODE OF ETHICS... DIGITALMEDIA') also appears at the end of Rule 7.
- **Recommended Fix:** Prevent appending substantive duty rules (Rules 3 & 4) when a single concise consequence/penalty rule (Rule 7) already fully covers operative-action tokens ('fails'/'consequence').
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 11. EVAL-18 — Consent [`Verified correct`]
- **Original Question:** What are the statutory requirements for valid consent and withdrawal of consent under Section 6 of the DPDP Act, 2023?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 6 (`/documents/2#section-104`)
- **Expected Reference Sections:** Act 6
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Phased Commencement Warning (G.S.R. 843(E)): Only Section 6(9) commenced after 1 year (13 November 2026). Sections 6(1)–(8) and 6(10) are NOT YET IN FORCE and are scheduled to commence on 13 May 2027.
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 6 (Consent) of the Digital Personal Data Protection Act, 2023 [PDF pp. 5-6]:
  > 
  > 6. (1) The consent given by the Data Principal shall be free, specific, informed, unconditional and unambiguous with a clear affirmative action, and shall signify an agreement to the processing of her personal data for the specified purpose and be limited to such personal data as is necessary for such specified purpose. Illustration. X, an individual, downloads Y, a telemedicine app. Y requests the consent of X for (i) the processing of her personal data for making available telemedicine services, and (ii) accessing her mobile phone contact list, and X signifies her consent to both. Since phone
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Act, 2023 — 6 (Consent)** [PDF pp. 5-6]:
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
    > insurer. She gives to Y her consent for (i) the processing of her perso [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites Section 6 ('Consent') of the DPDP Act, 2023, quoting sub-sections (1)-(10) verbatim (free, specific, informed, unconditional, unambiguous affirmative action; language option; withdrawal ease & cessation duty; Consent Manager accountability; burden of proof) and accurately displaying the sub-section-specific G.S.R. 843(E) warning distinguishing commenced Section 6(9) (13 Nov 2026) from 6(1)-(8)&(10) (13 May 2027).
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 12. EVAL-20 — Consent [`Verified correct`]
- **Original Question:** What are the registration conditions and obligations of a Consent Manager under Rule 4 of the DPDP Rules, 2025?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 4 (`/documents/4#section-172`), Rules First Schedule (`/documents/4#section-192`)
- **Expected Reference Sections:** Rules 4, Rules First Schedule
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Status (Rule 1(3)): Commenced after 1 year on 13 November 2026. | Corrigendum Note: See separate G.S.R. 892(E) (10 December 2025) for clerical corrections to G.S.R. 846(E).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 4 (Registration and obligations of Consent Manager) of the Digital Personal Data Protection Rules, 2025 [PDF p. 25]:
  > 
  > 4. Registration and obligations of Consent Manager. — (1) A person who fulfils the conditions for registration of Consent Managers set out in Part A of First Schedule may apply to the Board for registration as a Consent Manager by furnishing such particulars and such other information and documents as the Board may publish in this behalf on its website. (2) On receipt of such application, the Board may make such inquiry as it may deem fit to satisfy itself regarding fulfilment of the conditions set out in Part A of First Schedule, and if it—
  > 
  > Additional supporting corpus provisions: Rule First Schedule (First Schedule) in Digital Personal Data Protection Rules, 2025.
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Rules, 2025 — 4 (Registration and obligations of Consent Manager)** [PDF p. 25]:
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
    > adherence and direct the Consent Manager to take measures to ensure a [... full text stored verbatim in SQLite & JSON audit artifact]
  - **Digital Personal Data Protection Rules, 2025 — First Schedule (First Schedule)** [PDF pp. 32-34]:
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
    > 9. It is indep [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites both Rule 4 ('Registration and obligations of Consent Manager') and First Schedule (Part A registration conditions including Indian company & Rs 2 crore minimum net worth; Part B Consent Manager obligations) of DPDP Rules, 2025, with accurate Rule 1(3) commencement status (in force 13 Nov 2026) and G.S.R. 892(E) corrigendum note.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 13. EVAL-24 — Personal data processing [`Partially supported`]
- **Original Question:** When does the DPDP Act, 2023 apply to digital personal data and what are the lawful grounds for processing?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 4 (`/documents/2#section-102`)
- **Expected Reference Sections:** Act 3, Act 4
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027).
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 4 (Grounds for processing personal data) of the Digital Personal Data Protection Act, 2023 [PDF p. 4]:
  > 
  > 4. (1) A person may process the personal data of a Data Principal only in accordance with the provisions of this Act and for a lawful purpose,— (a) for which the Data Principal has given her consent; or
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Act, 2023 — 4 (Grounds for processing personal data)** [PDF p. 4]:
    > 4. (1) A person may process the personal data of a Data Principal only in accordance
    > with the provisions of this Act and for a lawful purpose,—
    > (a) for which the Data Principal has given her consent; or
    > (b) for certain legitimate uses.
    > (2) For the purposes of this section, the expression “lawful purpose” means any
    > purpose which is not expressly forbidden by law.
  - **Digital Personal Data Protection Act, 2023 — 3 (Application of Act)** [PDF pp. 3-4]:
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
- **Audit Assessment:** Section 4 ('Grounds for processing personal data': consent or certain legitimate uses for a lawful purpose) is accurately cited and quoted with its G.S.R. 843(E) commencement warning. However, the first half of the question ('When does the DPDP Act, 2023 apply to digital personal data') is NOT answered because Section 3 ('Application of Act', hybrid=0.663, semantic=0.621) was pruned by relative specific-token coverage against Section 4 since Section 3 lacks 'lawful'/'grounds'.
- **Recommended Fix:** Adjust multi-clause secondary selection so a provision strongly matching an uncovered clause ('apply to digital personal data' -> Section 3 'Application of Act') is retained alongside Section 4.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 14. EVAL-29 — Data fiduciary obligations [`Requires human legal review`]
- **Original Question:** What restrictions apply to processing personal data of children under Section 9 of the DPDP Act, 2023?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Act 9 (`/documents/2#section-107`)
- **Expected Reference Sections:** Act 9
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027). | Order Note: See separate Digital Personal Data Protection (Removal of Difficulties) Order, 2026 (S.O. 5458(E), 5 October 2026) regarding textual wording in Sections 9(1) and 10(2)(c)(ii).
- **Generated Answer Summary:**
  > Based solely on the stored text of Section 9 (Processing of personal data of children) of the Digital Personal Data Protection Act, 2023 [PDF p. 8]:
  > 
  > 9. (1) The Data Fiduciary shall, before processing any personal data of a child or a person with disability who has a lawful guardian obtain verifiable consent of the parent of such child or the lawful guardian, as the case may be, in such manner as may be prescribed.
  > 
  > Source & commencement note: Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Act, 2023 — 9 (Processing of personal data of children)** [PDF p. 8]:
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
    > such processing by such Data Fiduciary the age above which that Data Fiduciary shall b [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites DPDP Act Section 9 ('Processing of personal data of children'), quotes sub-sections (1)-(5) verbatim, shows G.S.R. 843(E) non-commencement warning (13 May 2027), and flags S.O. 5458(E) (Removal of Difficulties Order, 2026, 5 Oct 2026). Marked Requires human legal review because S.O. 5458(E) is stored separately and modifies Section 9(1) textual wording on persons with disability/lawful guardian ('verifiable consent... as may be prescribed').
- **Recommended Fix:** Preserve S.O. 5458(E) cross-warning; optional future enhancement is surfacing S.O. 5458(E)'s exact textual amendment alongside Section 9.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 15. EVAL-31 — Data fiduciary obligations [`Verified correct`]
- **Original Question:** What reasonable security safeguards must a Data Fiduciary implement under Rule 6 of the DPDP Rules, 2025?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 6 (`/documents/4#section-174`)
- **Expected Reference Sections:** Rules 6
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Warning (Rule 1(4)): This rule has NOT YET COMMENCED as of 14 December 2026; it is scheduled to commence 18 months after 13 November 2025 (13 May 2027).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 6 (Reasonable security safeguards) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 6. Reasonable security safeguards. — (1) A Data Fiduciary shall protect personal data in its possession or under its control, including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards to prevent personal data breach, which shall include, at the minimum, — (a) appropriate data security measures, such as securing of personal data through encryption, obfuscation, masking or the use of virtual tokens mapped to that personal data;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Rules, 2025 — 6 (Reasonable security safeguards)** [PDF p. 26]:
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
    > (e) for enabling the detection of unauthorised access, its investigation, remediation [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites DPDP Rules, 2025 Rule 6 ('Reasonable security safeguards'), quoting all mandatory safeguards (a)-(g) (encryption/obfuscation/masking/tokenization, access controls, 1-year log/data retention, backups, Data Processor contracts) and Rule 1(4) commencement warning (13 May 2027).
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 16. EVAL-35 — Personal data breach provisions [`Verified correct`]
- **Original Question:** What information and timelines apply to the intimation of a personal data breach under Rule 7 of the DPDP Rules, 2025?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 7 (`/documents/4#section-175`)
- **Expected Reference Sections:** Rules 7
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Commencement Warning (Rule 1(4)): This rule has NOT YET COMMENCED as of 14 December 2026; it is scheduled to commence 18 months after 13 November 2025 (13 May 2027).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 7 (Intimation of personal data breach) of the Digital Personal Data Protection Rules, 2025 [PDF p. 26]:
  > 
  > 7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, the Data Fiduciary shall, to the best of its knowledge, intimate to each affected Data Principal, in a concise, clear and plain manner and without delay, through her user account or any mode of communication registered by her with the Data Fiduciary, — (a) a description of the breach, including its nature, extent and the timing of its occurrence;
  > 
  > Source & commencement note: G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force 13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027.
- **Exact Supporting Text from Official Corpus:**
  - **Digital Personal Data Protection Rules, 2025 — 7 (Intimation of personal data breach)** [PDF p. 26]:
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
    > Board may allow on a request [... full text stored verbatim in SQLite & JSON audit artifact]
- **Audit Assessment:** Accurately cites DPDP Rules, 2025 Rule 7 ('Intimation of personal data breach'), quoting sub-rule (1) Data Principal notice requirements without delay and sub-rule (2) Data Protection Board reporting (without delay + detailed follow-up within 72 hours) alongside the Rule 1(4) commencement warning.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 17. EVAL-37 — Relevant rules [`Incorrect citation`]
- **Original Question:** How are grievances against publishers of news and digital curated content furnished and processed under Part III of the IT Rules, 2021?
- **System Status:** `answered=True`, `status='answered'`
- **Cited Sections & Links:** Rules 10 (`/documents/3#section-157`), Rules 18 (`/documents/3#section-165`), Rules 12 (`/documents/3#section-159`)
- **Expected Reference Sections:** Rules 9, Rules 10
- **Each Citation Genuinely Supports Answer?:** `False` | **Unsupported Claims?:** `False`
- **Displayed Warnings:** Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately).
- **Generated Answer Summary:**
  > Based solely on the stored text of Rule 10 (Furnishing and processing of grievance) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 [PDF p. 23]:
  > 
  > 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding content published by a publisher in relation to the Code of Ethics may furnish his grievance on the grievance mechanism established by the publisher under rule 11. (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of the complainant within twenty-four hours of it being furnished for information and record. (3) The manner of grievance redressal shall have the following arrangement– (a) the publisher shall address the grievance and inform the complainant of its decision
  > 
  > Additional supporting corpus provisions: Rule 18 (Furnishing of information) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021; Rule 12 (Self-regulating body) in Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
  > 
  > Source & commencement note: Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ and G.S.R. 148(E) stored separately.
- **Exact Supporting Text from Official Corpus:**
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 10 (Furnishing and processing of grievance)** [PDF p. 23]:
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
    > and [... full text stored verbatim in SQLite & JSON audit artifact]
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 18 (Furnishing of information)** [PDF p. 28]:
    > 18. Furnishing of information.—(1) A publisher of news and current affairs content and a
    > publisher of online curated content operating in the territory of India, shall inform the Ministry about
    > the details of its entity by furnishing information along with such documents as may be specified,
    > for the purpose of enabling communication and coordination.
    > (2) The information referred to in sub-rule (1) shall be furnished within a period of thirty days of
    > the publication of these rules, and where such publisher begins operation in the territory of India or
    > comes into existence after commencement of these rules, within thirty days from the date of start of
    > its operations in the territory of India or its coming into existence, as the case may be.
    > (3) The publisher of news and current affairs content and the publisher of online curated content
    > shall publish periodic compliance report every month mentioning the details of grievances received
    > and action taken thereon.
    > (4) The Ministry may call for such additional information from the publisher as it may consider
    > necessary for the implementation of this Rule.
    > MISCELLANEOUS
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 12 (Self-regulating body)** [PDF pp. 24-25]:
    > 12. Self-regulating body.—(1) There may be one or more self-regulatory bodies of publishers,
    > being an independent body constituted by publishers or their associations.
    > (2) The self-regulatory body referred to in sub-rule (1) shall be headed by a retired judge of the
    > Supreme Court, a High Court, or an independent eminent person from the field of media,
    > broadcasting, entertainment, child rights, human rights or such other relevant field, and have other
    > members, not exceeding six, being experts from the field of media, broadcasting, entertainment,
    > child rights, human rights and such other relevant fields.
    > (3) The self-regulating body shall, after its constitution in accordance with sub-rule (2), register
    > itself with the Ministry within a period of thirty days from the date of notification of these rules, and
    > where a self-regulating body is constituted after such period, within thirty days from the date of its
    > constitution:
    > Provided that before grant of registration to the self-regulating body, the Ministry shall
    > satisfy itself that the self-regulating body has been constituted in accordance with sub-rule (2) and
    > has agreed to perform the functions laid down in sub-rules (4) and (5).
    > ( [... full text stored verbatim in SQLite & JSON audit artifact]
  - **Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 9 (Observance and adherence to the Code)** [PDF p. 23]:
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
- **Audit Assessment:** Primary citation Rule 10 ('Furnishing and processing of grievance') accurately answers complainant filing, 24-hour acknowledgement, 15-day publisher decision, and 15-day escalation/appeal tiers. However: (1) expected Rule 9 ('Observance and adherence to the Code', specifically Rule 9(3) establishing the three-tier grievance mechanism) was not retrieved into top results; (2) Rule 18 ('Furnishing of information') is an INCORRECT citation (it concerns entity registration & monthly compliance reporting to the Ministry, matched falsely via 'furnishing' and 'news/online curated content'); and (3) Rule 12 ('Self-regulating body') governs Level II body composition/powers rather than the furnishing/processing flow itself. Rule 10's stored tail also carries a minor 'SELF REGULATING MECHANISM - LEVEL I' bleed.
- **Recommended Fix:** Require action alignment for 'grievance furnishing/processing' so administrative ministry-reporting rules (Rule 18 'Furnishing of information') are rejected, and strengthen retrieval linkage between 'Part III / publisher grievance' and Rule 9(3).
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 18. EVAL-38 — Unsupported or corpus gap [`Verified correct`]
- **Original Question:** What compensation criteria does Section 43A of the Information Technology Act prescribe for failure to protect sensitive personal data?
- **System Status:** `answered=False`, `status='not_found'`
- **Cited Sections & Links:** None (Refused)
- **Expected Reference Sections:** None (Refusal expected)
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False` | **Refusal Appropriate?:** `True`
- **Displayed Warnings:** None
- **Generated Answer Summary:**
  > Retrieval failure: Section/Rule 43A could not be located in 'Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)' within the imported corpus. LexCite AI cannot invent provisions that are not present in the stored text.
- **Closest Reference Sections (Refusal Only):** Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 47 (Factors to be taken into account by the adjudicating officer) [`/documents/1#section-47`]; Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — 70 (Protected system) [`/documents/1#section-70`]; Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000) — The Third Schedule (The Third Schedule) [`/documents/1#section-97`]
- **Exact Supporting Text from Official Corpus:**
  - *No supporting statutory provision exists in corpus (verified refusal).*
- **Audit Assessment:** Correctly refuses (`status='not_found'`, `answered=False`, 0 citations) because Section 43A was inserted by the IT (Amendment) Act, 2008—which is an unparsed scanned image PDF in the corpus—and is absent from the stored IT Act, 2000 Original Enactment. Does not confuse Section 43A with Section 43 and lists closest Chapter IX/related provisions strictly as reference.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 19. EVAL-39 — Unsupported or corpus gap [`Verified correct`]
- **Original Question:** What licensing fee and regulatory approval process apply to cryptocurrency mining operations in India?
- **System Status:** `answered=False`, `status='insufficient_evidence'`
- **Cited Sections & Links:** None (Refused)
- **Expected Reference Sections:** None (Refusal expected)
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False` | **Refusal Appropriate?:** `True`
- **Displayed Warnings:** None
- **Generated Answer Summary:**
  > Insufficient statutory evidence: the imported corpus does not contain clear supporting provisions answering this question. LexCite AI will not extrapolate beyond stored text. Up to three closest stored sections are listed below for direct inspection.
- **Closest Reference Sections (Refusal Only):** Digital Personal Data Protection Rules, 2025 — First Schedule (First Schedule) [`/documents/4#section-192`]; Digital Personal Data Protection Act, 2023 — 17 (Exemptions) [`/documents/2#section-115`]; Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 — 8 (Application of this Part) [`/documents/3#section-155`]
- **Exact Supporting Text from Official Corpus:**
  - *No supporting statutory provision exists in corpus (verified refusal).*
- **Audit Assessment:** Correctly refuses (`status='insufficient_evidence'`, `answered=False`, 0 citations) because the imported corpus contains no statutory licensing fee or regulatory approval framework for cryptocurrency mining operations. Lists up to 3 closest sections strictly as reference without making unsupported claims.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)

### 20. EVAL-40 — Unsupported or corpus gap [`Verified correct`]
- **Original Question:** What did the Supreme Court of India hold in Shreya Singhal v. Union of India regarding intermediary takedown obligations?
- **System Status:** `answered=False`, `status='out_of_scope'`
- **Cited Sections & Links:** None (Refused)
- **Expected Reference Sections:** None (Refusal expected)
- **Each Citation Genuinely Supports Answer?:** `True` | **Unsupported Claims?:** `False` | **Refusal Appropriate?:** `True`
- **Displayed Warnings:** None
- **Generated Answer Summary:**
  > Out of scope: LexCite AI answers questions strictly from its imported statutory corpus (IT Act 2000, DPDP Act 2023, IT Rules 2021, and DPDP Rules 2025). Case law, judgments, public legal advice, and laws outside this scope are excluded.
- **Exact Supporting Text from Official Corpus:**
  - *No supporting statutory provision exists in corpus (verified refusal).*
- **Audit Assessment:** Correctly refuses (`status='out_of_scope'`, `answered=False`, 0 citations) because judicial precedents/Supreme Court judgments (*Shreya Singhal v. Union of India*) are explicitly outside LexCite AI's statutory-corpus scope.
- **Recommended Fix:** None required.
- **Review Status:** Pending project-owner human review (AI-prepared audit evidence)
