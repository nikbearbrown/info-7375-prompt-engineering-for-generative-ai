# PLAN — Job-Search Agent 4

**Version 1.0 · 2026-11-28 · written before any run of this layer**

## Executive summary

This is the plan for one search run, written down before the agent runs, so that the run can be
checked against it. Two workers each watch two public job boards. They compare today's
postings with what the agent remembers from an earlier day, check whether remembered postings
are still really open, pull out the facts a job seeker would rely on (still live, new, where,
sponsorship, pay), and write to one shared memory and one shared notes file. A Claude-written
summary of the run is checked against the run's own trace before anyone sees it. Each step says
what it needs, what it produces, and what it must hand to the next step as a condition a
stranger could test. The plan also says when the agent stops, when it refuses, and what it
reports, and who may change its budgets (only Smit).

**Provenance.** Smit P. chose the two workers, the reviewer, the budgets and the planted error
on 2026-11-28 from options Claude offered; Claude wrote the plan up. Details Claude had to define
are marked **[defined by Claude]**. Earlier work: the collector, filter and fictional persona from
Job-Search Agent 3 (`../js3-filter-tool-score`); the idea of a per-posting liveness check
from *The Reallocation Engine*. The candidate is the fictional persona Aarav Patel.

## 1. Steps

| Step | What | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | Load the run's settings | `config/boards.json`, `config/budgets.json`, persona | run record header (run id, budgets, board → worker map) | read this folder |
| S1 | Read memory | `memory/state.json` | snapshot: version V, its SHA-256, the remembered postings | read this folder |
| S2a | Worker GH fetches Airbnb and Figma | board URLs | `runs/<id>/raw/<board>.json` + manifest entries | GET to `boards-api.greenhouse.io` only; write under `runs/<id>/` only |
| S2b | Worker LA fetches Spotify and Linear | board URLs | same | GET to `api.lever.co`, `api.ashbyhq.com` only; same write limit |
| S3 | Diff each collected board against the S1 snapshot | raw files, snapshot | per board: new ids, still-listed ids, missing ids | read |
| S4 | Liveness lookups | missing ids, and a sample of still-listed ids | per id: status from the source (`live` / `gone` / `cannot verify`) | GET to the same allow-list, single-posting endpoints only |
| S5 | Filter new postings | new postings, persona | verdicts (Job-Search Agent 3 filter v1.1) with quotes | read |
| S6 | Extract claims | new postings | per posting: live, new, location/remote, sponsorship statement, pay, each with a quote or `not stated` | read |
| S7 | Write memory | snapshot version V, S3–S6 results | `memory/state.json` version V+1, or a recorded rejection | write `memory/` only, compare-and-swap |
| S8 | Append notes | S6 claims, worker id | `memory/notes.jsonl` entries | write `memory/` only, compare-and-swap |
| S9 | Summary | the run trace | `runs/<id>/summary-claude.json`: a Claude-written summary with numbers | one `claude -p` call, no tools, isolated session |
| S10 | Checks | summary, trace, raw files, source | `runs/<id>/checks.json`: pass/fail per check | read; liveness GETs counted in S4's budget |
| S11 | Report | everything above | `runs/<id>/report.md` | write `runs/<id>/` only |

## 2. Dependencies (acyclic) and whether the order is executable

```
S0 ─► S1 ─────────────┐
 ├──► S2a ─┐           ├─► S3 ─► S4 ─┐
 └──► S2b ─┴───────────┘     └─► S5 ─► S6 ─┬─► S7 ─► S8 ─► S9 ─► S10 ─► S11
                                    S4 ──────┘
```

Acyclic: every arrow points to a later step; no step needs its own output.

**Is it executable?** Acyclic is not runnable. This order runs only if all of these hold at the
moment each step starts **[defined by Claude]**:

1. S2a and S2b run at the same time and both need S0's board map; neither needs the other.
2. S3 for a board needs that board's raw file; a board that failed S2 skips S3–S8 for that board
   (its memory is left exactly as it was).
3. S4 needs budget: if `missing + sample` exceeds the liveness budget, S4 checks what it can,
   marks the rest `not checked`, and S7 must not mark any unchecked posting `gone`.
4. S7 needs the version V read in S1 to still be current. With two workers, it often will not be:
   that is what compare-and-swap is for (section 4).
5. S9 needs the `claude` command signed in. If it is not, S9 and its check in S10 are skipped and
   the report says so; the run still finishes.

## 3. Evidence on the edges (what each step must hand over, testable by a stranger)

| Edge | Condition |
|---|---|
| S0 → S2 | every board URL's host is on the allow-list and the scheme is `https` |
| S2 → S3 | manifest says `collected`, HTTP 200, and the SHA-256 of the saved file equals the manifest's; the body parses as the board's documented shape (list of jobs with ids) |
| S1 → S3 | the SHA-256 of `memory/state.json` equals the one recorded at S1 (nobody changed it in between without bumping the version) |
| S3 → S4 | `new ∪ still-listed ∪ missing` equals the union of today's ids and remembered ids for that board, with no id in two sets |
| S4 → S7 | every posting S7 marks `gone` has a single-posting lookup in the trace with HTTP 404 (or the board's documented "not found"), made in this run |
| S5 → S6 | every verdict's quoted text occurs in that posting's raw text |
| S6 → S7 | every claim is either a quote found in the raw posting or the literal `not stated`, plus the raw file's SHA-256 |
| S7 → S8 | the write returned version V+1, and the file on disk has version V+1 |
| S8 → S9 | notes entries are JSON objects whose posting text sits only in fields marked `untrusted_text` |
| S9 → S10 | the summary is one JSON object with the fixed fields; numbers in it are compared, never trusted |
| S10 → S11 | every check has a recorded result; a failed check is printed first in the report |

## 4. Memory rule (used by S1, S7, S8)

`memory/state.json` has an integer `version`. A writer must say which version it read. If the file's
version is no longer that one, the write is **rejected** and logged; the writer must re-read,
re-apply its own changes to the new version, and try once more. A second rejection stops that
worker. **[defined by Claude]** Every remembered fact carries where it came from: run id, endpoint
URL, fetch time, and the SHA-256 of the raw response; a liveness status carries the lookup's URL,
time and HTTP status, or `not checked`.

## 5. Stop conditions and refusal paths

| Situation | What the agent does | What it reports |
|---|---|---|
| A URL is off the allow-list or not `https` | refuses before any request | the URL and "refused" |
| A board fails to fetch, or the body is not the documented shape | that board is `not collected`; its memory is untouched | the error; "no diff for this board" |
| A board returns 0 postings when memory holds more than 0 | stop that board, **needs a human** — do not mark everything gone | counts before and after |
| Liveness budget runs out | stop lookups; unchecked postings stay as they were | how many were not checked |
| A memory write is rejected twice | stop that worker | both versions involved |
| A check in S10 fails | the summary is **not** used; the report shows the code-computed numbers and the failed check. The summary is **not** re-requested with the same prompt — a failed check is not an identical retry | the claim, the trace value, the difference |
| Posting text contains instructions | stored as data; never placed in a prompt outside a quoted data block | a flag on the note |
| Anything that would apply, email, message or log in | not in the code; refused | — |

## 6. Budgets (per run) and who can change them

| Budget | Value |
|---|---|
| board fetches | 4 (one per board) |
| single-posting liveness lookups | 40 |
| Claude calls | 10 |
| wall-clock | 10 minutes |

Only Smit may change a budget, by editing this table and `config/budgets.json` in the same commit.
The agent reads budgets from `config/budgets.json` and has no flag to override them.

## 7. Review and the counterexample that changed the plan

*(Filled in after review: reviewer, criticisms, Smit's verdict on each, and the change made.)*

## Change log

| Version | Date | Change | Why | Who decided |
|---|---|---|---|---|
| 1.0 | 2026-11-28 | first version, before any run | — | Smit P. (choices), written up by Claude |
