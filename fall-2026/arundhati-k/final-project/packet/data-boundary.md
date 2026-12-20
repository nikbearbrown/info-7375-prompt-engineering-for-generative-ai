# Data boundary (packet document 2/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** every source and file, labeled public, synthetic, internal, personal, or unknown **by the real policy**; retention and deletion. Name the policy you used (your own lookup: name, URL, date).

**[ARUNDHATI]**

*Policy lookup is mine; Claude Code gave a format sample for an invented library policy and the list of files the code touches.*

## Policy I used

*Final version: policy section from my second message (2026-12-19 ~18:10 EST); table and "could not classify" from my
first (~18:00); classification sentence from my third (~18:15). All verbatim; markers are Claude Code's, for me to resolve.*

Name: Northeastern University — Policy on Protecting Confidential Information (Policy 702), and Northeastern University — Data Classification Guidelines, "Categorizing and Securing Institutional Data."
Policy URL: https://policies.northeastern.edu/policy702/
Data Classification Guidelines: Northeastern University, "Categorizing and Securing Institutional Data" (official university guidance). URL: https://uds.northeastern.edu/wp-content/uploads/Data-Classification-Matrix-Link.pdf (the link I opened carried `?utm_source=chatgpt.com`: ChatGPT gave me the link; I opened and read the PDF myself)
Date opened: 2026-12-19 (guidelines PDF open in my own Safari at 19:30 EST — screenshot shared with Claude Code, not committed because it shows personal tabs)
Levels in the policy and guidelines:

* Critical Risk Level (4 Lock)
* High Risk Level (3 Lock)
* Limited Risk Level (2 Lock) (checked on the PDF 2026-12-19; my first draft's "Low Risk" was wrong)
* No Risk Level (Public)

The project also uses the required labels public, synthetic, internal, personal, and unknown. These are my project-level labels, not the official Northeastern risk-level names. I use the guidelines to decide how carefully each source should be handled. The matrix describes itself as educational guidance.

I classify each file according to its actual contents, not only its filename. If a file contains information with different sensitivity levels, I apply the more protective handling to the file until the sensitive content is removed or separated.

## Classification mapping for files

*My mapping, sent 2026-12-19 ~18:25 EST, pasted verbatim by Claude Code (formatted as a table).*

| File/source | Project label | Northeastern reference | Reason |
|---|---|---|---|
| data/sponsor/sponsor_records_v3_tool_columns.csv | Public | No Risk | Public dataset with personal contact and leadership columns excluded. |
| data/raw/ | Public | No Risk | Public job-board postings. |
| persona/*.json | Synthetic | No Risk equivalent | Fictional persona, not real personal data. |
| eval/HOLDOUT.md | Internal | Limited Risk | Internal evaluation notes and labels. |
| tests/fixtures/ | Synthetic | No Risk equivalent | Invented test companies. |
| eval/fixtures/ | Synthetic | No Risk equivalent | Invented evaluation cases. |
| approvals/approvals.jsonl | Internal | Limited Risk | Records approval decisions and project activity. |
| out/proposals/ | Internal | Limited Risk | Generated project proposals. |
| out/acts/ | Internal | Limited Risk | Generated action records. |
| Raw Safari screenshots | Personal | High Risk, depending on contents | May expose personal information, browser tabs, or account details. |

A small but important correction: Synthetic is not an official Northeastern risk level. Similarly, personal does not automatically mean High Risk; the actual information shown determines the risk. If screenshots contain passwords or financial credentials, they could be Critical Risk.


## Every source and file

| File / source | Label (project category) | Why | Kept for | Deleted when / how |
|---|---|---|---|---|
| `data/sponsor/sponsor_records_v3_tool_columns.csv` | Public | Derived from the public 80 Days to Stay dataset; six columns are retained, with personal contact and leadership fields removed. | Project development and evaluation | Remove local copies when the project is retired. |
| `data/raw/` | Public | Job postings fetched from public Greenhouse and Ashby board APIs. | Project development and reproducibility | Delete downloaded copies when no longer needed. |
| `persona/` JSON files | Synthetic | Fictional Rohan Desai persona; not my real résumé. | Project lifetime | Delete with the project. |
| `eval/HOLDOUT.md` | Internal | Contains my evaluation labels and references to public SEC EDGAR pages. | Grading and evaluation | Retain until grading and any required review are complete. |
| `tests/fixtures/` | Synthetic | Contains invented company test cases. | While tests are maintained | Delete when the test suite is retired. |
| `eval/fixtures/` | Synthetic | Contains invented evaluation cases. | While evaluation is maintained | Delete when the project is retired. |
| `approvals/approvals.jsonl` | Internal | Records my approval decisions, written by `run.py decide`. | Project audit and grading | Delete after grading and any required review. |
| `out/proposals/` | Internal | Generated agent proposals. | Development and evaluation | Delete generated files when no longer needed. |
| `out/acts/` | Internal | Generated agent action records. | Development and evaluation | Delete generated files when no longer needed. |
| Raw Safari screenshots | Personal | May show personal browser tabs and other personal information. | Only while needed for debugging | Keep out of Git; delete after debugging. |

## Anything I could not classify

- Any unexpected personal information in job-posting responses or generated outputs: unknown until inspected. I will not share it until I check the contents.
- Raw screenshots may contain more personal information than intended, so I will treat them as personal and keep them out of the repository.


## Revisions
