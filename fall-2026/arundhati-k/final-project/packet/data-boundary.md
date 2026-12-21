# Data boundary (packet document 2/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** every source and file, labeled public, synthetic, internal, personal, or unknown **by the real policy**; retention and deletion. Name the policy you used (your own lookup: name, URL, date).

**[ARUNDHATI]**

*Policy lookup is mine; Claude Code gave a format sample for an invented library policy and the list of files the code touches.*

## Policy I used

*Final version: policy section from my second message (2026-12-19); table and "could not classify" from my
first; classification sentence from my third; all sent before 19:31 EST (commit da41ace0). All verbatim; markers were Claude Code's and are resolved.*

Name: Northeastern University — Policy on Protecting Confidential Information (Policy 702), and Northeastern University — Data Classification Guidelines, "Categorizing and Securing Institutional Data."
Policy URL: https://policies.northeastern.edu/policy702/
Data Classification Guidelines: Northeastern University, "Categorizing and Securing Institutional Data" (official university guidance). URL: https://uds.northeastern.edu/wp-content/uploads/Data-Classification-Matrix-Link.pdf (the link I opened carried `?utm_source=chatgpt.com`: ChatGPT gave me the link; I opened and read the PDF myself)
Date opened: 2026-12-19 (guidelines PDF open in my own Safari at 19:30 EST — screenshot shared with Claude Code, not committed because it shows personal tabs)
Levels in the policy and guidelines:

* Critical Risk Level (4 Lock)
* High Risk Level (3 Lock)
* Limited Risk Level (2 Lock) (checked on the PDF 2026-12-19; my first draft's "Low Risk" was wrong)
* No Risk Level

The project also uses the required labels public, synthetic, internal, personal, and unknown. These are my project-level labels, not the official Northeastern risk-level names. I use the guidelines to decide how carefully each source should be handled. The matrix describes itself as educational guidance.

I classify each file according to its actual contents, not only its filename. If a file contains information with different sensitivity levels, I apply the more protective handling to the file until the sensitive content is removed or separated.

A small but important correction: Synthetic is not an official Northeastern risk level. Similarly, personal does not automatically mean High Risk; the actual information shown determines the risk. If screenshots contain passwords or financial credentials, they could be Critical Risk.


## Every source and file

*"Northeastern reference" column moved in from my separate mapping table (sent before 19:31 EST), which was removed 2026-12-19 at my request (before 19:36 EST, commit 08e5b201) to avoid duplication; values unchanged. SEC EDGAR row added at my request (same commit); its deletion wording and "No Risk" filled in by Claude Code to match how the project actually stores it (URLs only) and my other public rows.*

| File / source | Label (project category) | Northeastern reference | Why | Kept for | Deleted when / how |
|---|---|---|---|---|---|
| `data/sponsor/sponsor_records_v3_tool_columns.csv` | Public | No Risk | Derived from the public 80 Days to Stay dataset; six columns are retained, with personal contact and leadership fields removed. | Project development and evaluation | Remove local copies when the project is retired. |
| `data/raw/` | Public | No Risk | Job postings fetched from public Greenhouse and Ashby board APIs. | Project development and reproducibility | Delete downloaded copies when no longer needed. |
| `persona/` JSON files | Synthetic | No Risk equivalent | Fictional Rohan Desai persona; not my real résumé. | Project lifetime | Delete with the project. |
| `eval/HOLDOUT.md` | Internal | Limited Risk | Contains my evaluation labels and references to public SEC EDGAR pages. | Grading and evaluation | Retain until grading and any required review are complete. |
| Public SEC EDGAR company filings/pages | Public | No Risk | Public company filing information used to identify legal entities. | Evaluation and reproducibility | Not stored in the project: only the page URLs and the date I opened them are recorded in `eval/HOLDOUT.md`; nothing to delete locally. |
| `tests/fixtures/` | Synthetic | No Risk equivalent | Contains invented company test cases. | While tests are maintained | Delete when the test suite is retired. |
| `eval/fixtures/` | Synthetic | No Risk equivalent | Contains invented evaluation cases. | While evaluation is maintained | Delete when the project is retired. |
| `approvals/approvals.jsonl` | Internal | Limited Risk | Records my approval decisions, written by `run.py decide`. | Project audit and grading | Delete after grading and any required review. |
| `out/proposals/` | Internal | Limited Risk | Generated agent proposals. | Development and evaluation | Delete generated files when no longer needed. |
| `out/acts/` | Internal | Limited Risk | Generated agent action records. | Development and evaluation | Delete generated files when no longer needed. |
| Raw Safari screenshots | Personal | High Risk, depending on contents | May show personal browser tabs and other personal information. | On my own laptop only; none are in the repository (checked 2026-12-19) | Kept out of Git: `evidence/screenshots-raw/` is in `.gitignore`. Deletion (my plan, sent 2026-12-19 before 19:36 EST, commit 08e5b201): “I’ll keep the screenshots on my laptop only while debugging, keep them out of Git, and delete the local copies once debugging is complete.” |

## Anything I could not classify

- Any unexpected personal information in job-posting responses or generated outputs: unknown until inspected. I will not share it until I check the contents.
- Raw screenshots may contain more personal information than intended, so I will treat them as personal and keep them out of the repository.


## Revisions
