# REGISTER.md — AI-use register for my job-search agent

> Plain words. The file list in section 1 was gathered by Claude (2026-12-03) from my folders; the label, keep and
> delete columns and sections 2–5 are mine **[ARUNDHATI]**.
>
> "By the real policy": **[ARUNDHATI]** which policy I used for the labels (my own lookup: name, URL, date, what it
> says about public / personal data):

## 1. Data

| source / file | what it is | where it is stored | label (public / synthetic / personal) | kept how long | deleted how |
|---|---|---|---|---|---|
| Greenhouse board API (Stripe, Figma), Ashby board API (Notion) | public job postings, GET only | `../js4-plan-evidence-memory/data/raw/<date>/*.json.gz`, GitHub | | | |
| `persona/rohan-desai.resume.example.json` | fictional résumé (Rohan Desai) | repo + GitHub | | | |
| `state/state.json`, `state/versions/`, `notes.jsonl` | agent memory derived from postings | local only (not committed in JS4) | | | |
| `out/` run outputs, `evidence/` logs | derived from postings + my runs | repo + GitHub | | | |
| approvals log (JS5, new) | who approved what, when | **[ARUNDHATI]** | | | |
| Claude Code transcripts / prompts | my conversations with Claude | **[ARUNDHATI]** | | | |
| my real résumé, contacts, tracker | real personal data | my machine only, never in the repo | | | |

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
