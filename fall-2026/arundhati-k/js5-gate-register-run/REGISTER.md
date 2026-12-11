# REGISTER.md — AI-use register for my job-search agent

> Plain words. The file list and the "what / where" columns in section 1 were gathered by Claude (2026-12-03, updated 2026-12-11) from my folders; the label, keep and
> delete columns and sections 2–5 are mine **[ARUNDHATI]**.
>
> "By the real policy": **[ARUNDHATI]** which policy I used for the labels (my own lookup: name, URL, date, what it
> says about public / personal data):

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
