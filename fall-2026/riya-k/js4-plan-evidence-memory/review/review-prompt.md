You are reviewing a plan for a student's job-search agent BEFORE it is built or run. Be a hard, specific reviewer.
The plan is below. Find what is wrong, missing, or untestable. In particular:
1. Is the dependency order actually executable, not just acyclic? Find a concrete scenario where following the plan as written fails.
2. Is every edge condition something a stranger could test? Name any that are vague.
3. Do the stop/refusal paths cover the failures? Is any "retry" actually an identical retry?
4. Give at least one concrete COUNTEREXAMPLE: specific inputs/state under which the plan, followed exactly, produces a wrong or misleading result.
5. Anything about the two workers sharing memory/notes that the plan gets wrong.
Number your findings. For each: the problem, the scenario, and a suggested fix. Do not rewrite the plan. Do not praise it.

--- PLAN.md ---
# PLAN — Job-Search Agent 4

Riya Kapadnis · INFO 7375 · v1.0 written 2026-11-30, **before any JS4 code or run existed**.
The four design choices are mine, picked in chat on 2026-11-30: start point and boards, the two-day design, the two
workers, and the premortem failure. Claude Code wrote this wording from those choices. Lines marked *(default)* are
values Claude proposed that I had not chosen myself; I confirm or change them in §9 after the review.

**Started from:** my JS3 agent (`../js3-filter-tool-score/`, final commit `671d983`), which builds on JS2
(`../js2-loop-tools-diff/`, `6a800a2`). Reused: the JS2 board adapters and permission policy, the JS3 filter v1.1 and
evidence helpers, and the fictional persona Arya Sahni. No Lectern or Reallocation Engine code.

## 1. Steps

A run is one pass over the board list. Two **workers** split it: worker **GH** reads the Greenhouse boards and worker
**AB** reads the Ashby boards. They run at the same time and share one memory file and one notes file.

| Step | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 Load | read the config, persona, filter v1.1, and memory; record the memory **version it read** (`v_read`) | `boards.json`, `persona/`, `filters/filter-v1.1.json`, `runs/memory/state.json` | config, `v_read`, a frozen snapshot of memory at `v_read` | read inside this folder and `../js3-filter-tool-score/` only |
| S1 Fetch | GET each board's list once (one retry only for timeout/5xx) | board URLs | raw response saved (gzip) + sha256, HTTP status, fetched_at, in the trace | GET over https to the allow-list only: `boards-api.greenhouse.io`, `api.ashbyhq.com`. No other host, method, or login |
| S2 Parse | turn each raw response into postings, one common shape | raw response | postings with `board`, `id`, `title`, `location`, `content`, `url`, `published` | none (pure) |
| S3 Claims | for each posting, make the claims I'd rely on: **live**, **new**, **US location / remote**, **work authorization / sponsorship text**, **pay** (see EVIDENCE.md). Each claim gets the quote or field it rests on, or `cannot tell` | postings, memory snapshot at `v_read`, filter v1.1 | claim records | none (pure) |
| S4 Check | run the checks in the evidence matrix against the **source**, not against S3's output | claim records, raw responses, trace, per-posting lookups | one verdict per check: `pass`, `fail`, or `not run` (with why) | GET to per-posting Greenhouse URLs on the allow-list, inside the request budget |
| S5 Memory write | merge this run's observations into memory and write it **only if** memory is still at `v_read` | memory, observations, check verdicts | `state.json` at `v_read + 1` and an immutable copy `versions/state-v{N}.json`; or a **stale-write rejection** in the trace | write inside `runs/` only |
| S6 Notes write | each worker appends its notes (e.g. "gone since", "check failed") under the same version rule | notes file, the worker's notes | `notes.json` at the next version, or a rejection | write inside `runs/` only |
| S7 Report | write the summary **from the trace**, then run C-TRACE on it | trace, check verdicts | `report-<run>.md/.json`, or a withheld report with the reason | write inside `runs/` only |

## 2. Dependencies

```
S0 ──► S1 ──► S2 ──► S3 ──► S4 ──► S5 ──► S6 ──► S7
 │                    ▲      ▲
 └── memory@v_read ───┘      │ (C-NEW reads the snapshot, never the live file)
 S1 raw + trace ─────────────┘
```

Per worker the graph is a chain, so it has no cycles. The two workers share no step until S5/S6, where they touch the same
two files.

**Is this order actually executable?** Being acyclic only says no step waits on itself. It runs only if:

1. **S3 and S4 read memory at `v_read`, not the live file.** If S5 ran first (or the other worker's S5 lands between
   S0 and S3), every posting would already be "seen" and "new" would always be 0. The snapshot in S0 is what makes
   the order hold under two workers.
2. **The request budget covers S1 and S4 together.** 5 board lists + up to 5 retries + up to 10 liveness lookups =
   20 requests. A 10-request budget (JS2's) would make S4 impossible after S1, so the plan would be acyclic but not
   runnable.
3. **macOS live HTTPS needs `SSL_CERT_FILE=$(python3 -m certifi)`** (found in JS1). Without it S1 fails every board.
4. **Two workers can both pass S0 at the same `v_read`.** Only one S5 can win. The loser has to do something
   different from an identical retry (§4).

## 3. Evidence on the edges

Each condition is something a stranger could test from the files. If it fails, the next step does not run for that
board/posting.

| Edge | Condition |
|---|---|
| S0 → S1 | `state.json` parses, its `version` is an integer, and `versions/state-v{version}.json` exists with the same sha256. The board list contains only allow-listed hosts |
| S1 → S2 | HTTP 200, body sha256 recorded in the trace equals the sha256 of the saved raw file, and the body is JSON with a `jobs` list |
| S2 → S3 | number of parsed postings = `len(raw["jobs"])`; no duplicate ids; a board with 0 postings is `suspect_empty`, not "nothing new" |
| S3 → S4 | every claim has `source` (raw file + JSON field, or a quote) and `memory_version`; a quote-based claim's quote is not empty |
| S4 → S5 | every claim has a check verdict or an explicit `not run: <reason>`; a claim whose check **failed** is written to memory as `unverified`, never as true |
| S5 → S6 | the new `state.json` has `version = v_read + 1` and `parent_version = v_read`, and its sha256 matches `versions/state-v{N}.json` |
| S6 → S7 | every note has `worker`, `board`, `posting_id`, `based_on_memory_version`, and posting text only inside a `quoted_text` field |
| S7 → done | every number in the summary equals the same number recomputed from the trace (C-TRACE). Any mismatch withholds the report |

## 4. Stop conditions and refusal paths

| Situation | What the agent does | What it reports |
|---|---|---|
| Board 4xx (bad name) | no retry; board `failed`, postings `null`; **memory for that board is not changed** (a failed fetch is not evidence that postings are gone) | board, HTTP status, "escalated to Riya" |
| Timeout / 5xx | one retry after a wait; if it fails again, as above | both attempts in the trace |
| HTTP 200 with 0 postings | `suspect_empty`; memory not changed | flagged, not "0 new" |
| A check fails | the claim is downgraded (`unverified`/`gone`/`cannot tell`). **The same check is not rerun on the same input** in this run | claim, check, what it found |
| Stale write (memory or notes moved past `v_read`) | the write is **rejected**. The worker re-reads the newer version and merges its own observations on top once. That is a new input, not an identical retry. If the second write is also stale, it stops | the rejection (expected vs found version), then the merge or the stop |
| C-TRACE mismatch on the summary | the report is **withheld**; it is replaced by the mismatch list | "summary disagrees with trace: claim X, trace Y" |
| Posting text that looks like an instruction | stored as data in `quoted_text`; nothing reads the notes as commands | flagged `instruction_like_text` in the note |
| Budget exhausted | stop at once, write what was read | boards never run, checks not run |
| Anything outside the allow-list, any non-GET, any login/apply/email/message | refused before any connection | refusal in the trace. There is no code path that applies, emails, messages, or logs in |

Exit statuses (from JS2): `finished`, `incomplete`, `budget_exhausted`, `error`. A run that stops is not a run that
succeeded.

## 5. Budgets and who can change them

Per run *(default values)*: **5 boards**, **20 HTTP requests** (lists + retries + liveness lookups), **at most 10
liveness lookups**, **120 seconds**, **0 Claude calls inside the agent** (Claude reviews the plan; it does not read
postings in the run). Constants in code, no flag or config key can change them. **Only I can change a budget, by a
dated amendment to this file** (as in JS2).

## 6. Boards and days

| # | Board | System | Worker | Purpose |
|---|---|---|---|---|
| 1 | `databricks` | Greenhouse | GH | real |
| 2 | `anthropic` | Greenhouse | GH | real |
| 3 | `openai` | Ashby | AB | real |
| 4 | `notion` | Ashby | AB | real |
| 5 | `notarealco-js4` | Ashby | AB | **planted bad name** (expected 404) |

| Day | When | Kind |
|---|---|---|
| Day 0 | JS2's saved responses from 2026-11-10 19:45 UTC | **SEEDED** replay: makes the first memory version |
| Day 1 | 2026-11-30 (today) | **live** |
| Day 2 | 2026-12-01 | **live**, a second real calendar day |

Diffs: Day 0 → Day 1 (20 days apart, so some remembered postings should be gone: the "fresh is not true" case), and
Day 1 → Day 2.

## 7. Premortem (written before any run)

My prediction: **lost update.** Both workers read notes (or memory) at the same version, both write, and the second write
silently erases the first worker's entries. I'll trigger it on purpose: a naive writer (no version check, labeled
DEMONSTRATION) and the real writer, both with the two workers forced to read at the same moment. Expected: naive loses
one worker's notes; real rejects the second write as stale and the worker merges on top. Full text: `PREMORTEM.md`.

## 8. Review

Reviewer: **Claude** (a fresh headless `claude -p` session that had not seen the conversation), as a first reviewer. Raw
response saved in `review/`. I verify each criticism myself in §9 before accepting it.

## 9. Review findings, my verification, and what changed

*(filled in after the review)*

## 10. Change log

| Version | Date | What changed and why |
|---|---|---|
| v1.0 | 2026-11-30 | first version, before any code or run |
