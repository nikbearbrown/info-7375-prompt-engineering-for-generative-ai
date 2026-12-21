# 04 Plan: the loop

Drafted by Claude (Opus 5.5) on 2026-12-20 from `proxa-web/js/core/agent.js` and `docs/CONTRACT.md` (C4); Vrajesh
reviews it.

```
 user: confirmed master + criteria + budget
              |
   OBSERVE  search_jobs ---------- 3 errors in a row ------------------> STOP tool-errors
              |  list of postings
   for each posting:
     out of time? ------------------------------------------------------> STOP deadline
     maxJobs tailored already? -----------------------------------------> STOP max-jobs
     seen in an earlier run? ------> skip, 0 calls (case F19)
   DECIDE   preScreen (title, company, location, age) --fail--> record "skipped" + reason
            read_job if no description (maxReads) --------------------> STOP max-reads
            matchJob (clearance, citizenship, years, skill overlap) --fail--> record "skipped"
     maxCalls used? ----------------------------------------------------> STOP max-calls
   ACT      ask_claude (tailorPrompt) -> parse JSON -> C1 checkTailored
              C1 fails and a call is left? -> ask_claude (repairPrompt with the problems) -> C1 again
   RECORD   save_local { status ready | check-failed, problems, tailored, raw, matched }
              |
   no postings left ---------------------------------------------------> STOP no-candidates
              |
   HUMAN GATE (not in the loop): each "ready" resume waits for approve / refuse / defer
              |  approved, still valid
   USER, outside the loop: Download PDF, or Autofill -> side panel Fill on that job's form -> the user submits
```

The loop never reaches autofill: it is not one of the loop's tools, and only the user's two clicks start it (05-gates G4).

## Evidence on each edge

| Edge | What is checked | By | Evidence kept |
|---|---|---|---|
| search -> decide | Response is a list | `agent.js` | Run log: found count |
| decide -> act | Screens and skill overlap | `criteria.js`, `finder.js` (no model) | Saved `skipped` record with the reason |
| act -> record | Every bullet cites a master bullet; no new number, term, skill, employer; no dash or banned word | `trace.js` C1 (no model) | `problems` list on the record; the job page shows the first draft's problems if it was repaired |
| record -> gate | Status `ready` only if C1 passed | `agent.js` | Jobs page filters by status |
| gate -> use | Approval matches the exact HTML, master and job; under 24 h | `gate.js` C2 | Three SHA-256 hashes stored with the decision |
| use -> form | Approval still valid; PDF intact; the tab is the job's own form; only empty contact fields; no submit | `handoff.js`, `background.js`, `fill.js` C6 | The handoff's `resumeHash` and PDF SHA-256; the side panel's report of what it filled and what it left |

## Refusal paths

- A job that fails a screen costs no model call and is recorded with its reason.
- A draft that fails C1 twice is recorded `check-failed` and is never offered for approval (case F20, F21).
- A tool off the allow list, or on the never-list, throws `PolicyError` and is logged as denied (case F26).
- A broken or hung tool call counts as an error; three in a row stop the run; each call races the deadline.

## Memory and state

`seen` (jobs already handled) and the run log persist in the user's IndexedDB between runs (`app.js` `startRun`). A
job is remembered only after its record is saved, and skipped jobs are not remembered, so a new master or new
criteria can match them later.

## Budget defaults

`maxJobs 5, maxCalls 12, maxReads 20, maxMs 10 minutes` (`agent.js` `DEFAULT_BUDGET`), editable on the run page.
Any value that is not a positive number falls back to its default.
