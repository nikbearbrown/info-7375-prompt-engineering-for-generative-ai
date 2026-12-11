# REGISTER.md — AI-use register for my job-search agent

> Plain words. The file list and the "what / where" columns in section 1 were gathered by Claude (2026-12-03, updated 2026-12-11) from my folders; the label, keep and
> delete columns and sections 2–5 are mine **[ARUNDHATI]**.
>
> "By the real policy": which policy I used for the labels (pasted by Arundhati 2026-12-11; the search was done with
> ChatGPT — the links it returned carried `utm_source=chatgpt.com`, removed here; see SOURCES):
>
> - **Northeastern University Data Classification Guidelines** — public matrix:
>   https://uds.northeastern.edu/wp-content/uploads/Data-Classification-Matrix-Home.pdf (full guidelines are login-required)
> - Supporting policy: **Policy 702 — Policy on Protecting Confidential Information**: https://policies.northeastern.edu/policy702/
> - Date checked: December 11, 2026
> - Public vs. personal data: Public data may be disclosed without confidentiality restrictions. Personal information,
>   including student educational records and contact details, is confidential information and requires appropriate protection.
> - Opened by me in my browser: **[ARUNDHATI — yes/no, and one thing you saw on the page]**

## 1. Data

| source / file | what it is | where it is stored | label (public / synthetic / personal) | kept how long | deleted how |
|---|---|---|---|---|---|
| Greenhouse board API (Stripe, Figma), Ashby board API (Notion) | public job postings, GET only; the saved raw text may name real people (e.g. recruiters, hiring managers) — not checked | `data/raw/2026-11-10/`, `2026-11-30/`, `2026-12-11/` in this folder, committed to GitHub | | | |
| `persona/rohan-desai.resume.example.json` | fictional résumé (Rohan Desai) | repo + GitHub | | | |
| JS4 memory (`state/`, `notes.jsonl`) | agent memory derived from postings | JS4 folder only; JS5 does not read or write it | | | |
| `out/` proposals and act results, `evidence/` logs, `eval/cases.json` | derived from postings + my runs (3 SYNTHETIC eval cases) | this folder, committed to GitHub | | | |
| `approvals/approvals.jsonl` (JS5, new) | my decisions: my handle `arundhati-k`, timestamps, my notes | this folder, committed to GitHub | | | |
| Claude Code transcripts / prompts; ChatGPT conversations | my conversations with Claude and ChatGPT | on my machine / in my accounts; not in the repo | | | |
| my real résumé, contacts, tracker; browser screenshots | real personal data (screenshots show my name, email, grades tabs) | my machine only, never in the repo | | | |

> Note (Claude, 2026-12-11, after review F7 and Arundhati's choice): the F-1/CPT, Northeastern OGS and Boston co-op
> details in this folder are written about the fictional persona Rohan Desai (`persona/…json`: Northeastern MS, Boston).
> Two first-person lines were reworded to the persona; older local commits keep the original wording.

## 2. Owners [ARUNDHATI]
Who decides what the agent may do? Who can pause it, and how (the exact command / file)?

## 3. Never [ARUNDHATI]
What the agent may never do. (Brief's minimum: apply, email, message, scrape beyond the allow-list, store another
person's data.) Add anything specific to mine, and say which ones are enforced IN CODE vs only written here.

## 4. People [ARUNDHATI]
Every real person whose data touches this project (recruiters named in postings? classmates who review? the TA?).
How did each consent? How could someone affected contest a result? (Simulated people are not consent.)

## 5. Deferral [ARUNDHATI]
One case where the responsible output is "stop and ask a person" — which person, and what the agent shows them.
