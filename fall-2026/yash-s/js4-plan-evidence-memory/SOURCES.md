# Sources and AI use

*Drafted by Claude Code on 2026-12-06. The "What is mine" section restates decisions I made in this project; Claude did not make them.*

## What I started from

My own JS2 and JS3, read in place and **pinned by sha256** (`pins.py`; PLAN.md §1). The run stops if any pinned file differs. Nothing in either folder was changed by JS4. Their last commits are JS2 `77f570f2` (2026-11-09) and JS3 `545c4cbb` (2026-11-25), both before JS4 began on 2026-11-30.

| Reused | From | What JS4 uses it for |
|---|---|---|
| `policy.py` (method, host, redirect and create-only rules), `providers.py` (listing URLs, parsing) | JS2 `77f570f2` | S2's requests pass through JS2's policy, after JS4's own path allow-list |
| JS2's saved responses `runs/run-2026-11-10T043813Z/raw-greenhouse-anthropic-…` and `raw-ashby-openai-…`, and `state/` | JS2, saved 2026-11-10 | S0 built memory version 1 from them; every such fact is labeled `js2-import` |
| `persona/priya-nair.resume.example.json`, **fictional** | JS2 | S8's scoring |
| `job_filter.py`, `postings.py`, `rules/` (FILTER.md v1.2) | JS3 `545c4cbb` | S8: decision and score for new postings |

**New in JS4:**
- the path allow-list;
- the step runner (S0–S12);
- versioned shared memory with a stable lock, create-only snapshots and a write log;
- liveness lookups;
- claim extraction with evidence;
- the independent checker;
- the demonstrations and audits.

No code comes from the Reallocation Engine or Lectern.

## Data

| Source | What | When |
|---|---|---|
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | Anthropic's public job-board listing (Greenhouse), no login | Day 1: 2026-12-05 22:36 ET. Day 2: 2026-12-06 01:05 ET |
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/<id>` | Single-posting lookups: 10 on Day 1, 2 on Day 2 | as above |
| `https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true` | OpenAI's public job-board listing (Ashby), no login | as above |
| JS2's saved responses from 2026-11-10 | The baseline for memory version 1 | collected 2026-11-10 |

- **Requests:** 12 GETs on Day 1 and 4 on Day 2, each recorded in `runs/<run>/<worker>/trace.jsonl`, with every response saved byte for byte.
- **User-Agent:** `js4-plan-evidence-memory (INFO 7375 coursework)`.
- Nothing was applied to, emailed, messaged or logged into. Databricks was approved but not used.
- **Not checked:** I did not re-read Greenhouse's or Ashby's terms of use during JS4. The requests were kept few, unauthenticated, and limited to the public endpoints these boards publish for job listings.

## Course material

- The JS4 brief, `assignments/assignment-js4-the-plan-the-evidence-and-the-memory.md`.
- The course AI policy linked in the brief.

## The real Claude call

| When | What | Model and client | Cost reported |
|---|---|---|---|
| 2026-11-30 20:31 UTC (15:31 ET) | **The plan review:** a fresh, headless Claude Code session (`claude -p`), with no tools (`--tools ""`), no tool servers (`--strict-mcp-config`), started in an empty folder, reviewing PLAN.md v1.0 | `claude-opus-5-5`, Claude Code 2.1.331 | **$1.43** (Claude's own estimate beforehand had been $0.10), 615 s |

- The review is saved unchanged in `review/PLAN-REVIEW-2026-11-30.md`, with its session log `review/plan-review-2026-11-30T203129Z.jsonl`, both in commit `568a798c`.
- The prompt and instructions are `review/review-prompt.txt` and `review/review-instructions.md`.
- No other Claude response is shown in this folder. **The agent itself calls no model.**

## What Claude contributed

Claude Code (Opus 5.5, in VS Code) worked with me from 2026-11-30 to 2026-12-06.

**Written by Claude:**
- **All the Python code** and **all 60 tests**, including the 13 wrong versions and the test fixture (`tests/fixtures/day1-absence-cases.json`, copied unchanged from Day 1's data). **None of the tests was written by me before I read Claude's code.**
- **PLAN.md:** v1.0 drafted from my decisions of 2026-11-30; v1.1 from my decisions of 2026-12-05; and §10 entry A from my "Option A" decision of 2026-12-05.
- **Review documents:**
  - `review/PRE-REVIEW-OBSERVATIONS.md`, `review/REVIEW-CHECK.md` and `review/check_plan.py`.
  - In REVIEW-CHECK, Claude checked each finding's factual premise against the code and data. **My verdicts are provisional acceptances, not my own verification of each finding.**
  - `review/IMPLEMENTATION-NOTES.md`.
- **Templates and drafts:**
  - The `FRICTIONAL.md` template, with headings and placeholders (2026-11-30).
  - The `PREMORTEM.md` template, with blanks.
  - The **Results section of PREMORTEM.md**, labeled in the file as drafted by Claude.
  - The section of `FRICTIONAL.md` labeled as Claude's: the measured results against my predictions.
- **Records and evidence notes:**
  - `checks/*RECORD.md`, `checks/day1-2026-12-05-KNOWN-ERRORS.md`, the READMEs in `demo/`.
  - This file, `README.md` and `EVIDENCE-MATRIX.md`.
  - **The draft of `SIGNOFF.md`**, for my review: the Checked, Not checked and Not claiming lists, the "by recomputation" and "with Claude's help" parts of How, and the driver's-seat rows.
- **Running things:** Claude ran every command that produced evidence, including both live runs, each after my approval and on the dates I set. It also did the read-only audit that found the 18 wrong claims.

**Claude's drafts that I reviewed and adopted:**
- PLAN.md v1.0, approved 2026-11-30 before the review.
- PLAN.md v1.1 and §10 entry A, both approved 2026-12-05.
- `review/REVIEW-CHECK.md`, with my verdicts written in by Claude from my instructions, 2026-12-05.
- PREMORTEM.md's Results section, approved with the CE1 results on 2026-12-05.
- The Day 1 and Day 2 records, approved 2026-12-05 and 2026-12-06.
- `README.md`, `EVIDENCE-MATRIX.md`, this file, FRICTIONAL's measured-results section and the SIGNOFF draft: reviewed by me on 2026-12-06 and adopted with the final commit.

## What is mine

- **My predictions:** the 2026-11-30 FRICTIONAL entry (`9e85a1b3`), written into Claude's template.
- **The 2026-11-30 decisions:**
  - live runs on the JS2 allow-list;
  - a fresh Claude session as the reviewer;
  - Anthropic and OpenAI as the two watchers;
  - JS2 and JS3 reused.
- **The 2026-12-05 decisions on the review:**
  - CE1 as the counterexample;
  - the 41 fixes accepted provisionally;
  - FLAG, not BLOCK;
  - time Option B;
  - CE2 snapshots;
  - O1–O3 kept separate.
- **PREMORTEM.md sections 1–5**, committed by me in `eac5d175` before the failure was triggered.
- **My approvals after review:**
  - the CE1 results, including the unexpected snapshot behavior;
  - the Day 1 evidence;
  - Option A, after the audit;
  - entry A;
  - the Day 2 results;
  - not adding a third live run.
- Every commit was made by me.
- In `SIGNOFF.md`: my review and edits of Claude's draft, the "by hand" part of How, the paragraph on why deciding which check counts as independent stays mine, and my signature or my reason for withholding it.
- My FRICTIONAL reflection after the runs.

## Claude's mistakes, found and fixed

Each one is recorded where it was found.

| Mistake | Found by | Fixed in |
|---|---|---|
| PLAN v1.0's memory lock could lose an update (**CE1**) | The independent review | v1.1 (`4bf5440c`); shown in `demo/ce1-race/` |
| `Run.save` wrote text files as JSON strings, breaking `trace.jsonl` and `report.md` | S12, during the build | before `6051f268` |
| S12's notes-leak check flagged posting IDs as leaked text | Tests, during the build | IMPLEMENTATION-NOTES note 4 |
| `wrong_versions.py` did not pass `JS4_CONTENTION` to its copies, so the race tests were skipped and it still printed "6 of 6" | Running it after the premortem | IMPLEMENTATION-NOTES note 10 (`a8e78c7f`) |
| Each worker's lookup seed defaulted to the **UTC** date, which would have given Day 1 the Day 2 seed | Before Day 1 ran | IMPLEMENTATION-NOTES note 11 (`f1a9ab2e`) |
| **18 wrong "not stated" claims on Day 1:** pay matched only `$`; OpenAI remote ignored the location fields | The read-only audit after Day 1 | PLAN §10 entry A (`ec1850c4`); `checks/day1-2026-12-05-KNOWN-ERRORS.md` |
| The first export-control rule also matched "export-controlled environments" | Reading the matches, before the commit | narrowed in entry A |
| Documentation slips: a demo README named the wrong worker as rejected; two timestamps were first written as guesses | Rechecking against the files, before each commit | corrected before commit |
| The review's cost was estimated at $0.10; it was $1.43 | The session's own report | recorded above and in PLAN §6 |
