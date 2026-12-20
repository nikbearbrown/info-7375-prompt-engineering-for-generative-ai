# SOURCES.md: who and what contributed

## People
- **Me (Riya Kapadnis):** every decision in APPROVAL.md (expiry 24 h, budget 10, OGS as escalation, the controlled
  failure, the deferral case, the reviewer), the 21 blind eval labels, the live fetch (21:53:56 UTC, my terminal),
  both review decisions, finding F6 (the review sheet hid years/requirements), confirming REGISTER.md, the three review
  predictions, judging all six review findings, the decision NARROW, FRICTIONAL in my words, the sign-off.
- **Nobody else.** I did not read classmates' JS5 folders.

## Claude (Claude Code 2.1.345, model claude-opus-5-5), 2026-12-11 and 2026-12-13
- Wrote the wording of APPROVAL.md and REGISTER.md from my answers (I confirmed both before they were committed).
- Picked the 21 eval cases and wrote the 6 SEEDED edits (the "why picked" column was hidden from me while labeling).
- Wrote all code in `js5/`, `tools/`, `tests/`, and ran the offline steps, the live re-check, the staged failure, the
  applies, and the headless review command, inside my session.
- Wrote FINDINGS F1 to F10, CLAIMS.md, README.md, this file, and packet documents 01 to 09 from the records; drafted
  the option lists I picked from (predictions, decision). FRICTIONAL.md and the "my words" parts of packet 10 are mine.
- Before I froze my labels, Claude pointed out the sheet's own definition of "escalate" (without showing any agent
  answer); I re-checked and changed 2 labels (F5).
- **Accepted / changed / rejected:** see FRICTIONAL.md.

## Claude as reviewer
- One headless `claude -p` run, read-only, 2026-12-13 22:29 to 22:31 UTC, claude-opus-5-5, USD 0.92.
  Prompt `review/prompt.md`, raw `review/claude-review-1.json`.

## Code reused (imported, unchanged)
- `../js4-plan-evidence-memory/js4/policy.py` (allow-list), `js4/ats.py` (URLs), `js4/claims.py` (sponsorship
  phrases), `js4/run.py` `live_get`.
- `../js3-filter-tool-score/js3/` (`filter.py` v1.1, `ats.py`, `text.py`, `evidence.py`), `filters/filter-v1.1.json`,
  `tools/make_sheets.py` (label-sheet helpers).

## Data
- Greenhouse public Job Board API (`boards-api.greenhouse.io`) and Ashby public posting API (`api.ashbyhq.com`):
  Databricks, Anthropic, OpenAI, Notion. GET only. Saved JS4 bodies (2026-11-30, 2026-12-01) for the real eval cases.

## Course material
- Chapters 13 (evaluation and approval gates), 14 (governance and ethics), 15 (supervised capstone) of this repo.

## Runs not in the main record
- 2026-12-11 ~22:05 ET: one offline smoke test of propose / re-check / stage / rehash / apply in a scratch folder
  outside the repo, on a copy of JS4's 2026-12-01 bodies, with a SIMULATED decision record (`SIM-1`). Not part of any
  result here.

## Code estimate
- Student-written vs external: the design decisions and labels are mine; the code text is Claude's, reviewed and run
  by me through the commands above; the reused JS3/JS4 code was also written with Claude in earlier assignments.
