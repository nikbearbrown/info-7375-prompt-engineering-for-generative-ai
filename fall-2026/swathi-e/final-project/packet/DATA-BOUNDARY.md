# Final Project — Data Boundary

**Date:** December 10, 2026
**Author:** Swathi Baba Eswarappa

**Labels:** I use the five labels from the brief: public, synthetic, internal, personal and unknown.

| Source or file | Label | Stored | Committed? | Retention / deletion | Note |
|---|---|---|---|---|---|
| DOL LCA FY2026 Q1–Q4 raw Excel files | personal (public government data that names people) | `~/INFO7375/data/final-project/dol/` (outside repo) | No | Delete by Dec 28, 2026 | Contain contact, attorney and preparer names; never committed |
| DOL LCA record layout PDF | public | `~/INFO7375/data/final-project/dol/` (outside repo) | No | Kept locally (public document, no personal data) | Column definitions |
| Keep-list extract (16 columns, sampled employers) | public | Final project folder | Yes | Kept in repo as submitted coursework | This is what a fresh clone uses |
| ai-jobs clone, 2026-10-24 snapshot (commit `5c51503a`) | public | `~/INFO7375/data/final-project/ai-jobs` (outside repo) | Only after Aravind confirms | Delete clone by Dec 28, 2026 | No license; reuse terms unknown; Aravind confirming |
| SEEDED Northstar cases | synthetic | Final project folder, separate from real data | Yes | Kept in repo as submitted coursework | Marked SEEDED |
| My labels and gate receipts | internal | Final project folder | Yes, after checking | Kept in repo as submitted coursework | Checked for personal information before commit |
| Claude Code scratchpad (helper scripts, 4 count-only `.json` files) | internal | Local temporary folder (outside repo) | No | Delete by Dec 28, 2026 | Counts and column names only; no case numbers, employer names or data rows |
| Claude Code memory note | internal | Claude Code's memory folder (outside repo) | No | Delete by Dec 28, 2026 | Project progress notes |
| JS5 Nov 28 raw files | personal | Local only (`fall-2026/swathi-e/js4-plan-evidence-memory/evidence/live-raw/c7-live-2026-11-28/`) | No | Delete by Dec 28, 2026, with deletion log | Only for JS5 offline evaluation; not used in this project |
| My drafts and notes | internal | `~/INFO7375/final-project-notes/` (outside repo) | No | Kept until submission | My own drafts and notes |

No personal data of mine (résumé, contacts, tracker or private conversations) is used in this project.

## 1. DOL raw files

The four DOL Excel files and the record layout PDF are stored in `~/INFO7375/data/final-project/dol/`, outside the course repository. They will not be committed, and I plan to delete the raw Excel files by December 28, 2026.

**Provenance:** downloaded by hand in a browser on December 10, 2026 from the official page https://www.dol.gov/agencies/eta/foreign-labor/performance (LCA Programs, FY2026).

| File | Bytes | SHA-256 | Decision dates |
|---|---:|---|---|
| LCA_Disclosure_Data_FY2026_Q1.xlsx | 60,623,403 | `f0ddd57b2ccd668dba774b73060c26ea5a2dffbd21d6073b42df1bc291660727` | 2025-10-01 – 2025-12-31 |
| LCA_Disclosure_Data_FY2026_Q2.xlsx | 81,161,043 | `f83934abf4c9d7d58380def574dbbc153769dbfd5340c60870dcca8583843eb5` | 2026-01-01 – 2026-03-31 |
| LCA_Disclosure_Data_FY2026_Q3.xlsx | 122,427,255 | `9bb7750ad32762b132f939e935052ba162c0979a578e97e42d1366c5e1308da3` | 2026-04-01 – 2026-06-30 |
| LCA_Disclosure_Data_FY2026_Q4.xlsx | 80,152,538 | `525a090def156e650a33797dde22bcb2307f51bf6b1b46a52ef84cb01af67c03` | 2026-07-01 – 2026-09-30 |
| LCA_Record_Layout_FY2026_Q4.pdf | 218,537 | `81f6480c1953ae6da386ad6cc4ed8508ca1c7fa241db4f76b5aad9fccfa396e8` | — |

**Rebuilding the extract:** dol.gov blocks terminal downloads, so a person must download the four files in a browser from the page above. The rebuild script will check each file's SHA-256 against this table before building, and will stop if any hash differs. After I delete the raw files, the committed extract is what a fresh clone actually uses; a reviewer only needs the raw files to rebuild it.

## 2. Keep-list extract

I will commit only the 16 approved columns for the sampled employers. The remaining 82 columns, including contact person, attorney, preparer, phone and FEIN information, will be removed before saving the extract.

The 16 keep-list columns are: CASE_NUMBER, CASE_STATUS, RECEIVED_DATE, DECISION_DATE, VISA_CLASS, JOB_TITLE, SOC_CODE, SOC_TITLE, FULL_TIME_POSITION, EMPLOYER_NAME, TRADE_NAME_DBA, EMPLOYER_CITY, EMPLOYER_STATE, NAICS_CODE, WORKSITE_CITY, WORKSITE_STATE.

## 3. ai-jobs snapshot

I will use the company names and job titles from the October 24, 2026 snapshot at commit `5c51503a`. The repository has no license, so I will wait for Aravind's final confirmation before committing any of its data.

## 4. SEEDED Northstar cases

I will clearly mark these cases as SEEDED and keep them separate from the real DOL data. The check across all four FY2026 files found zero matches for Northstar Analytics.

## 5. Labels and gate receipts

I will store my evaluation labels and gate receipts in the final project folder and commit them as evidence, after checking that they contain no personal or sensitive information.

## 6. JS5 raw files

The November 28 raw files will not be used in this final project. I will delete them by December 28, 2026, as previously planned.

## 7. Risk: employer names that are people

If an employer name looks like a person's name, I will flag it for manual review and exclude it from the committed extract if I cannot confirm that it represents a business without exposing personal information.

## 8. Updates (December 17, 2026)

- ai-jobs: TA Aravind confirmed on December 15 that
  company names and job titles may be committed as long
  as no personal information is included.
  Label: public.
  Committed: yes, company names and job titles of the
  60 sampled employers only.

- Slim file: ~/INFO7375/data/final-project/slim/lca_fy2026_slim.csv
  contains 553,859 rows and 17 columns.
  SHA-256:
  7c4e3bb4652e0fc5fdb4943f9d28b38e4b5453fa8636f3039ded36d2405e4467
  Label: personal, because employer names may include
  individuals' names. I will keep this file outside
  the repository and delete it by December 28, 2026,
  the same date as the raw DOL files.

- Selection files: dev.csv and heldout.csv will remain
  outside the repository during development and evaluation.
  Their frozen hashes are recorded in SPLIT-FREEZE.md.

- Labels: LABELS.csv and LABELLING-DECISIONS.md will remain
  private in my notes folder. The label splitting tool
  will create separate dev and held-out label files outside
  the repository without modifying the original labels.
  Only the independent scorer can read the relevant labels.

- Run outputs: runs/ and evaluation-results/ will remain
  outside the repository. I will commit only screened
  evidence according to PLAN.md section 6.

- Synthetic fixtures: These may be committed because
  they contain SEEDED data rather than real employer
  records or reference labels.

- Pre-flight outputs: These will remain outside the
  repository. Before committing any screened evidence,
  I will replace my personal home directory path with ~.

- Fresh clone: PLAN.md section 6 supersedes the earlier
  statement about using a committed extract. A fresh
  clone will use synthetic fixtures and offline replay.

## 9. Corrections and affected people (December 18, 2026)

### 9.1 Corrections to earlier statements

The earlier sections record my original data-handling plans. During implementation, I narrowed what could be included in the repository. The following statements clarify the final data boundary.

- The initial source table and section 1 stated that a committed DOL extract would be used by a fresh clone. This was not implemented. No real DOL extract was committed. A fresh clone uses SEEDED synthetic fixtures and offline replay, as specified in PLAN.md section 6 and README.md.

- Section 2 stated that I would commit the 16 approved columns for the sampled employers. Instead, I retained the complete slim extract outside the repository. It contains the 16 approved columns and an additional SOURCE_QUARTER column. The file remains labelled personal because employer-name fields may contain individuals' names.

- Section 8 stated that company names and job titles for the 60 sampled employers were committed. This was broader than what was actually committed. Only five selected employer names appear in the repository: two in evaluation/SPLIT-FREEZE.md and three, with their posting titles, in evaluation/GATE-DECISIONS.md. The complete development and held-out selection files remain outside the repository.

- The initial source table and section 5 stated that the evaluation labels and gate receipts would be committed. The original reference labels and detailed labelling decisions were instead retained privately. Only screened gate-decision evidence and aggregate evaluation results were committed.

- LABELLING-DECISIONS.md and LABELS.csv are private records outside the repository. References to these files do not mean that their contents are available in the submitted project.

- PLAN.md section 6 and DATA-BOUNDARY.md section 8 originally allowed screened retrieved filing evidence to be committed. No retrieved real-data filing rows were committed. Only aggregate results and screened evidence records are included in the repository.

These corrections describe the final implementation without removing the original plans. They do not change the frozen evaluation inputs, reference labels, scoring rules or historical results.

### 9.2 Whose data is used and consent

The DOL LCA disclosure files contain publicly released government records based on applications filed by employers. These records may contain employer information and information relating to individuals, including employer representatives, attorneys and preparers.

I excluded designated personal-information columns from the slim extract and kept the raw files and slim extract outside the repository. However, retaining only selected columns does not guarantee that every remaining field is free from personal information. Employer-name fields, for example, may contain an individual's name.

The employers and individuals represented in the DOL data did not provide specific consent for this project. The public availability of the records should not be interpreted as consent for unrestricted reuse or publication.

The employer names and posting titles used for the evaluation came from the publicly accessible ai-jobs snapshot dated October 24, 2026. On December 15, 2026, I received confirmation from the TA that company names and posting titles could be committed for the coursework provided that personal information was excluded.

This confirmation concerned the course submission. It does not establish consent from the employers or individuals represented in the source data, nor does it establish a general license for redistribution.

The stranger-run participant agreed to participate in the project evaluation. I documented his observations and feedback in STRANGER-RUN.md without committing the original private conversation transcript.

### 9.3 People affected by the system

The intended users are job seekers investigating historical employer filing evidence. Employers may also be affected if the system incorrectly associates their names with filings belonging to another legal entity or presents historical evidence without sufficient context.

An incorrect result could cause a job seeker to form an inaccurate understanding of an employer's sponsorship history. It could also create a misleading representation of the employer.

For this reason, my system is limited to supervised historical filing research. It does not determine whether an employer currently sponsors applicants, whether a position is available or whether an individual is eligible for a visa.

### 9.4 How someone affected could contest a result

An employer or job seeker who believes that a result is incorrect could raise an issue through my GitHub fork at https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/issues.

I would ask for enough information to identify the disputed result without requesting unnecessary personal information. I would review the original evidence, the cited filings, the employer identity and any additional reliable evidence provided.

If the available evidence were insufficient, I would treat the result as unresolved rather than continuing to rely on it. If a correction were supported, I would record the correction separately, including the reason, date and supporting evidence.

I would preserve the original sealed record and historical evaluation score rather than silently overwrite them. Any revised assessment would be clearly distinguished from the original result.

Personal or sensitive supporting information should not be posted in a public GitHub issue.

This is the proposed process for handling a contested result. It has not been implemented as an automated appeals mechanism or tested with affected employers.

### 9.5 Final retention boundary

The original deletion commitments remain in effect. I plan to delete the raw DOL Excel files, the slim extract, the local ai-jobs clone and other temporary data identified in the source table by December 28, 2026.

The public coursework repository will retain the synthetic fixtures, code, tests, screened evidence and documentation. The private reference labels, detailed real-data run records and private conversations will not be included in the submission.

The final decision to NARROW the system's use is documented in TRANSFER-REFLECTION.md.
