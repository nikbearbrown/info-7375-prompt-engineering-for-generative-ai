# PLAN — Job-Search Agent 4 (the gate)

**Version 0.2, 2026-12-09 (UTC).** v0.1 was written before any JS4 code or run (commit `da091f76`,
kept unchanged in `review/PLAN-v0.1-as-reviewed.md`). It was reviewed by Claude at 03:18 UTC (§8);
every change since then is logged in §9 with its reason. No JS4 run happened before this version.
Drafted by Claude Code from my JS3 agent; the review criticisms were checked as §8 says.

Fictional persona: Priya Nair (MS Information Systems, Dec 2025; JS1). The agent never applies,
emails, messages or logs in. Network: https GET only, two hosts.

## 1. What one run does

Two watchers run at the same time as two processes. Each collects its boards, keeps what the
JS3 filter keeps, checks liveness against the source, asks Claude to read up to 5 kept live
postings for four claims, checks those claims against the source, and writes into one shared
memory with a version number. A report step then checks every number it prints against the
trace on disk.

- **W1 (greenhouse):** boards `anthropic`, `figma` on `boards-api.greenhouse.io`
- **W2 (ashby):** board `openai` on `api.ashbyhq.com`

## 2. Steps

| id        | step                                          | inputs                                                               | outputs                                                                                       | permissions                                                                                                                                |
| --------- | --------------------------------------------- | -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| S1 / S2   | W1 / W2 collect                               | `config/sources.json`, budgets, last complete counts from memory     | `out/runs/<run>/Wx/`: raw bytes + sha256, `boards.json` (one report per board), postings      | GET its own host; write `out/`                                                                                                             |
| S3a / S3b | filter (JS3 FILTER.md v1.0, copied unchanged) | that watcher's postings                                              | `kept.jsonl`                                                                                  | write `out/`                                                                                                                               |
| S4a / S4b | read memory                                   | `out/state/seen.json` (absent = empty state, version 0)              | version and sha256 read                                                                       | read `out/state/`                                                                                                                          |
| S5a       | W1 liveness                                   | kept, remembered-as-live kept postings not listed now, board reports | `liveness.jsonl`                                                                              | GET `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>` (API host, never `absolute_url`)                                        |
| S5b       | W2 liveness                                   | same                                                                 | `liveness.jsonl`                                                                              | none: Ashby's public API has no per-job endpoint; presence in this run's complete list (**not independent** of discovery, see EVIDENCE.md) |
| S6a / S6b | Claude reads claims                           | live kept postings, ordered by score then uid, at most 5             | `claims.jsonl` (raw reply, start time, parsed claims with quotes)                             | `claude -p`, no tools, no MCP, empty temp dir                                                                                              |
| S7a / S7b | verify claims                                 | claims, the posting's text and API fields                            | `verified.jsonl`                                                                              | local only                                                                                                                                 |
| S8a / S8b | write memory                                  | version read, reports, liveness, verified                            | `out/state/seen.json` v+1, `versions/`, `notes.jsonl`, rejected-write log                     | write `out/state/` only, compare-and-swap                                                                                                  |
| S9        | report + trace check                          | both watchers' write results and trace files                         | `REPORT.md`, `trace_check.json`, `diff.json`; optional Claude summary and its own trace check | write `out/`; one `claude -p`                                                                                                              |

The block below is what `js4/plan_check.py` reads. `on_failure_makes` says what a step still
hands on when it fails (review item 1).

```json plan
{
  "plan_version": "0.2",
  "resources": ["config", "budgets", "state_file"],
  "steps": {
    "S1": {
      "label": "W1 collect",
      "needs": ["config", "budgets"],
      "makes": ["W1.report", "W1.postings", "W1.raw"],
      "on_failure_makes": ["W1.report", "W1.postings"],
      "perms": ["net:boards-api.greenhouse.io", "write:out"],
      "cost": {
        "board_gets": 2
      }
    },
    "S2": {
      "label": "W2 collect",
      "needs": ["config", "budgets"],
      "makes": ["W2.report", "W2.postings", "W2.raw"],
      "on_failure_makes": ["W2.report", "W2.postings"],
      "perms": ["net:api.ashbyhq.com", "write:out"],
      "cost": {
        "board_gets": 1
      }
    },
    "S3a": {
      "label": "W1 filter",
      "needs": ["W1.postings"],
      "makes": ["W1.kept"],
      "perms": ["write:out"]
    },
    "S3b": {
      "label": "W2 filter",
      "needs": ["W2.postings"],
      "makes": ["W2.kept"],
      "perms": ["write:out"]
    },
    "S4a": {
      "label": "W1 read memory",
      "needs": ["state_file"],
      "makes": ["W1.memory_read"],
      "perms": ["read:state"]
    },
    "S4b": {
      "label": "W2 read memory",
      "needs": ["state_file"],
      "makes": ["W2.memory_read"],
      "perms": ["read:state"]
    },
    "S5a": {
      "label": "W1 liveness",
      "needs": ["W1.kept", "W1.memory_read", "W1.report"],
      "makes": ["W1.liveness"],
      "perms": ["net:boards-api.greenhouse.io", "write:out"],
      "cost": {
        "liveness_gets": 40
      }
    },
    "S5b": {
      "label": "W2 liveness",
      "needs": ["W2.kept", "W2.memory_read", "W2.report"],
      "makes": ["W2.liveness"],
      "perms": ["write:out"],
      "cost": {
        "liveness_gets": 0
      }
    },
    "S6a": {
      "label": "W1 Claude claims",
      "needs": ["W1.liveness", "W1.kept"],
      "makes": ["W1.claims"],
      "on_failure_makes": ["W1.claims"],
      "perms": ["claude"],
      "cost": {
        "claude_calls": 5
      }
    },
    "S6b": {
      "label": "W2 Claude claims",
      "needs": ["W2.liveness", "W2.kept"],
      "makes": ["W2.claims"],
      "on_failure_makes": ["W2.claims"],
      "perms": ["claude"],
      "cost": {
        "claude_calls": 5
      }
    },
    "S7a": {
      "label": "W1 verify",
      "needs": ["W1.claims", "W1.postings"],
      "makes": ["W1.verified"],
      "perms": ["write:out"]
    },
    "S7b": {
      "label": "W2 verify",
      "needs": ["W2.claims", "W2.postings"],
      "makes": ["W2.verified"],
      "perms": ["write:out"]
    },
    "S8a": {
      "label": "W1 write memory",
      "needs": ["W1.memory_read", "W1.report", "W1.liveness", "W1.verified"],
      "makes": ["W1.write_result", "W1.state_written"],
      "on_failure_makes": ["W1.write_result"],
      "perms": ["write:state"]
    },
    "S8b": {
      "label": "W2 write memory",
      "needs": ["W2.memory_read", "W2.report", "W2.liveness", "W2.verified"],
      "makes": ["W2.write_result", "W2.state_written"],
      "on_failure_makes": ["W2.write_result"],
      "perms": ["write:state"]
    },
    "S9": {
      "label": "report + trace check",
      "needs": [
        "W1.write_result",
        "W2.write_result",
        "W1.report",
        "W2.report",
        "W1.liveness",
        "W2.liveness",
        "W1.verified",
        "W2.verified"
      ],
      "makes": ["report"],
      "perms": ["write:out", "claude"],
      "cost": {
        "claude_calls": 1
      }
    }
  },
  "stops_run": [],
  "granted": [
    "net:boards-api.greenhouse.io",
    "net:api.ashbyhq.com",
    "write:out",
    "read:state",
    "write:state",
    "claude"
  ]
}
```

## 3. Dependencies, and is this order executable?

Generated from the block by `python3 -m js4.plan_check --mermaid`; a test fails if this copy differs
(review item 7).

```mermaid
graph LR
  S1[S1 W1 collect] --> S3a[S3a W1 filter]
  S1[S1 W1 collect] --> S5a[S5a W1 liveness]
  S1[S1 W1 collect] --> S7a[S7a W1 verify]
  S1[S1 W1 collect] --> S8a[S8a W1 write memory]
  S1[S1 W1 collect] --> S9[S9 report + trace check]
  S2[S2 W2 collect] --> S3b[S3b W2 filter]
  S2[S2 W2 collect] --> S5b[S5b W2 liveness]
  S2[S2 W2 collect] --> S7b[S7b W2 verify]
  S2[S2 W2 collect] --> S8b[S8b W2 write memory]
  S2[S2 W2 collect] --> S9[S9 report + trace check]
  S3a[S3a W1 filter] --> S5a[S5a W1 liveness]
  S3a[S3a W1 filter] --> S6a[S6a W1 Claude claims]
  S3b[S3b W2 filter] --> S5b[S5b W2 liveness]
  S3b[S3b W2 filter] --> S6b[S6b W2 Claude claims]
  S4a[S4a W1 read memory] --> S5a[S5a W1 liveness]
  S4a[S4a W1 read memory] --> S8a[S8a W1 write memory]
  S4b[S4b W2 read memory] --> S5b[S5b W2 liveness]
  S4b[S4b W2 read memory] --> S8b[S8b W2 write memory]
  S5a[S5a W1 liveness] --> S6a[S6a W1 Claude claims]
  S5a[S5a W1 liveness] --> S8a[S8a W1 write memory]
  S5a[S5a W1 liveness] --> S9[S9 report + trace check]
  S5b[S5b W2 liveness] --> S6b[S6b W2 Claude claims]
  S5b[S5b W2 liveness] --> S8b[S8b W2 write memory]
  S5b[S5b W2 liveness] --> S9[S9 report + trace check]
  S6a[S6a W1 Claude claims] --> S7a[S7a W1 verify]
  S6b[S6b W2 Claude claims] --> S7b[S7b W2 verify]
  S7a[S7a W1 verify] --> S8a[S8a W1 write memory]
  S7a[S7a W1 verify] --> S9[S9 report + trace check]
  S7b[S7b W2 verify] --> S8b[S8b W2 write memory]
  S7b[S7b W2 verify] --> S9[S9 report + trace check]
  S8a[S8a W1 write memory] --> S9[S9 report + trace check]
  S8b[S8b W2 write memory] --> S9[S9 report + trace check]
```

Acyclic is not the same as runnable. `python3 -m js4.plan_check` checks five things, and the tests
run each one on a broken plan:

1. **Acyclic:** a topological order exists.
2. **Every input exists when its step runs:** each `needs` is a starting resource or was `made`
   by an earlier step. (An acyclic plan can need something no step makes.)
3. **Every permission is granted.** (An acyclic plan can need a host not on the allow-list.)
4. **The budget covers the plan:** summed maximum `cost` fits `config/budgets.json`.
5. **Degraded paths:** for each step that can fail, its `makes` is replaced by `on_failure_makes`
   and checks 2–4 run again. A step that needed something only a successful step makes is caught.

## 4. Evidence on the edges (each is a condition a stranger can test)

| edge        | what must be handed over                                                                                                                                                                                                                                | test                                                               |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| S1/S2 → S3  | per board: `seen`, `status`; when seen, the raw file, its sha256, and a **complete** list: Greenhouse `meta.total == len(jobs)`; any board, not below 50% of the last complete count                                                                    | recompute sha256 of the gunzipped raw file; compare the two counts |
| S3 → S5     | every kept uid is in that watcher's postings; `filter_version` equals FILTER.md's block                                                                                                                                                                 | set difference empty; string equality                              |
| S4 → S5, S8 | version and sha256 of the bytes read                                                                                                                                                                                                                    | stored in `trace.json`                                             |
| S5 → S6     | every checked uid has exactly one record, `status` in {live, gone, unknown}, URL, HTTP status, UTC time; **live = HTTP 200 and the body's `id` equals the posting id**; budget exhaustion is a record `unknown` with the reason, never a missing record | count and field check                                              |
| S6 → S7     | every reply saved raw with `started_utc`; parsed claims have `kind`, `value`, `quote`                                                                                                                                                                   | JSON parse; field check                                            |
| S7 → S8     | every claim has a label in {supported, contradicted, insufficient} and the name of the check (named in EVIDENCE.md per claim kind)                                                                                                                      | field check                                                        |
| S8 → S9     | new version = read version + 1 and sha256 unchanged since the read; every remembered fact has `source` and `observed_utc`; every rejected write is logged                                                                                               | recompute from the version files                                   |
| S9 → done   | every number in REPORT.md equals the number recomputed from the files on disk; posting counts are recomputed from the raw bytes with plain `json`, not through the watcher's parser; any mismatch **blocks** the report (heading "BLOCKED")             | `js4/trace_check.py`                                               |

## 5. Stop conditions and refusal paths

| when                                                                                                                                            | the agent                                                                                                                                                                                                                                            | it reports                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| a board GET fails, times out, returns 0 jobs, or an **incomplete** list (`meta.total` mismatch, or a drop below 50% of the last complete count) | marks the board **not seen**; folds none of that board's postings into memory; marks nothing gone; the other watcher continues                                                                                                                       | "board X not seen: <reason>", never "nothing new" |
| the policy refuses a URL (host, scheme, method, credentials, off-host redirect)                                                                 | stops that request; never retries it                                                                                                                                                                                                                 | the refused URL and reason                        |
| a liveness GET fails, or returns 200 for a different id                                                                                         | records `unknown`, never `gone`                                                                                                                                                                                                                      | count of unknown                                  |
| the liveness budget runs out                                                                                                                    | the rest get `unknown` records ("budget used up"). Order: remembered-as-live postings first (they are where memory may be wrong), then kept postings by score                                                                                        | count unchecked                                   |
| a Claude reply does not parse, or the claims budget is used                                                                                     | records the posting as **unverified**; no identical retry. A retry only after a logged change (prompt version, input)                                                                                                                                | which postings were not read                      |
| a claim check fails                                                                                                                             | labels the claim; never re-asks Claude the same question to get a different answer                                                                                                                                                                   | label and check                                   |
| a memory write is stale (version or sha moved)                                                                                                  | rejects it, logs it, re-reads, re-applies its own observations once (merge rule §7), tries once more; on a second failure stops and keeps `unwritten_update.json`; S9 still runs and reports it                                                      | both versions                                     |
| the wall clock (15 min) runs out                                                                                                                | kills the watchers, keeps what was written, S9 reports                                                                                                                                                                                               | which watcher was killed                          |
| a trace-check mismatch                                                                                                                          | report is written but headed **BLOCKED**                                                                                                                                                                                                             | the mismatched numbers                            |
| posting text contains instructions                                                                                                              | data only: escaped inside `<posting_data>` (a closing tag in the text is escaped); flagged by a fixed pattern list (not by Claude); a quote that lies in instruction-like text supports nothing; nothing in a posting can choose a tool, URL or file | the uid, flagged in notes                         |
| anything needs login, POST, apply, email                                                                                                        | refuses; there is no tool for it                                                                                                                                                                                                                     | —                                                 |

## 6. Budgets and who can change them

`config/budgets.json`: per run at most **3 board GETs** (exactly one per board, so no retry of a
board GET within a run), **40 liveness GETs**, **12 Claude calls** (5 per watcher + 1 summary),
**15 minutes** wall clock, **20 s** per request. Only Saloni changes them, by editing the file in a
commit. The agent reads it and cannot write it (`js4/policy.py` refuses writes outside `out/`).

## 7. Memory rule and premortem

**Revision rule.** `out/state/seen.json` has `version`. A missing file is the empty state at
version 0. A writer reads version _v_ (and the bytes' sha256) and may write only if, under an
exclusive lock file, the file is still at _v_ with the same sha256; the write makes _v+1_ and a
copy `versions/seen.v<N>.json`. Otherwise the write is **stale**: rejected and logged. A lock older
than 120 s is treated as left by a crashed writer, broken, and the break logged.

**Merge rule** (review item 6). A remembered fact is replaced only by an observation whose
`observed_utc` is at least as new. Every fact carries `value`, `source`, `observed_utc`, `by`.
"Live" in memory means "was live when last observed by that source", never "is live".

**Premortem — v0.1 text, predicted 2026-12-09 before the code and before the failure was triggered.**
_Prediction:_ the shared memory will fail when one watcher's board fetch fails: the update rule
"gone = remembered − seen now" will mark every posting of that board as gone, and the next
report will show a mass disappearance that never happened. _Trigger on purpose:_ run W2 with its
board GET forced to fail, after a good run. _What the design should do:_ treat absence as evidence
only after a complete, successful fetch of that board. Whatever the design actually does is
recorded in PREMORTEM.md, including if it fails.

_Added after review (item 4), still before any run:_ the same failure through a **200 with a
truncated list**, which v0.1's "successful fetch" rule would have accepted. Second trigger: W1's
and W2's board lists cut to 10% (simulated), after a good run.

## 8. Review

**Reviewer:** Claude (`claude-sonnet-5-5`), a fresh `claude -p` call with no project files and no
tools, 2026-12-09 03:18:42 UTC, prompt `prompts/review_plan_v1.md`, reply saved unedited in
`review/claude-review-plan-v0.1.json`. An earlier attempt at 03:01 failed (CLI login expired) and
is kept as `review/attempt1-failed-auth-2026-12-09T030109Z.json`.

**Checked by:** Claude Code (against the code, the v0.1 text, and JS3's saved raw responses).
**Saloni confirms each row in the last column before signing.**

| #   | criticism (short)                                                                   | how it was checked                                                                         | outcome                                                                                                                                                                                         | Saloni       |
| --- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| 1   | a failed board leaves downstream inputs unmade; plan_check sees only the happy path | v0.1 S3 needed both snapshots; plan_check had no failure case                              | **adopted**: per-watcher chains, `on_failure_makes`, degraded-path check                                                                                                                        | ✓ agree — SM |
| 2   | Ashby has no liveness path; a 200 may not be this job                               | v0.1 granted S5 greenhouse only; code used list presence for Ashby without saying so       | **adopted**: S5b stated as list presence (not independent); live = 200 + id in body. Redirect concern: fetch is policy-gated, off-host redirect refused → `unknown`                             | ✓ agree — SM |
| 3   | the budget cannot be summed; kept is unbounded vs 40 GETs                           | v0.1 block had no costs; W1 kept 32 on 2026-11-26 plus remembered ones can exceed 40       | **adopted**: costs in the block, check 4, ordering rule, `unknown` records on exhaustion, wall-clock stop                                                                                       | ✓ agree — SM |
| 4   | "complete fetch" is undefined: a truncated 200 recreates the premortem failure      | JS3's saved Greenhouse responses carry `meta.total` (634/634, 141/141); Ashby's does not   | **adopted — the counterexample that changed the plan** (§9 C1)                                                                                                                                  | ✓ agree — SM |
| 5   | some checks fail the same way as what they check                                    | true for the trace check (same run) and the sha check (catches corruption, not truncation) | **partly**: raw-byte recount through a different path; report BLOCKED on mismatch; S7 checks named per kind. **Not adopted:** a hand-labelled set of real postings (would need Saloni's labels) | ✓ agree — SM |
| 6   | first run, sha unused, no merge rule, no lock expiry, S9 after a failed S8          | code already treated a missing file as v0; the rest were missing                           | **adopted**                                                                                                                                                                                     | ✓ agree — SM |
| 7   | table, Mermaid and JSON can disagree; policy fields unchecked                       | v0.1's Mermaid lacked S1/S2 → S8                                                           | **adopted** for the graph (generated + test). **Not adopted:** "no tools / empty dir" as checkable plan fields (enforced in `js4/claude.py`, not by plan_check)                                 | ✓ agree — SM |
| 8   | injection defence assumes undefined detection and quoting                           | code already escaped the closing tag and used a pattern list, but v0.1 did not say so      | **adopted**: stated; quotes from flagged spans support nothing; fixture tests                                                                                                                   | ✓ agree — SM |

## 9. Changes after review and later findings

| id  | when                                     | what changed                                                                                                                                 | why                                                                                                                                                                                                  |
| --- | ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C1  | 2026-12-09, after review, before any run | completeness rule (Greenhouse `meta.total`, 50% drop rule for any board); incomplete = not seen; a second premortem trigger (truncated list) | review item 4: under v0.1 a truncated 200 would have marked hundreds of postings gone — the exact failure the premortem predicted, through a door the premortem did not test. This changed the plan. |
| C2  | same                                     | per-watcher chains; `on_failure_makes`; degraded-path check                                                                                  | item 1                                                                                                                                                                                               |
| C3  | same                                     | live needs the id in the body; Ashby liveness stated as not independent                                                                      | item 2                                                                                                                                                                                               |
| C4  | same                                     | per-step costs; liveness order; wall clock and per-request timeout                                                                           | item 3                                                                                                                                                                                               |
| C5  | same                                     | merge rule, sha in CAS, lock expiry, S9 after a failed S8                                                                                    | item 6                                                                                                                                                                                               |
| C6  | same                                     | raw-byte recount in the trace check; BLOCKED report                                                                                          | item 5                                                                                                                                                                                               |
| C7  | same                                     | Mermaid generated from the block; test                                                                                                       | item 7                                                                                                                                                                                               |
| C8  | same                                     | quotes from flagged spans support nothing                                                                                                    | item 8                                                                                                                                                                                               |

| C9 | 2026-12-09, **after the day-2 run** (later finding) | remote claims are checked against Ashby's `workplaceType`, not `isRemote` | `isRemote` was `True` on OpenAI postings whose own `workplaceType` is `Hybrid` and whose text says "3 days in the office". The check I had chosen as the independent one was wrong; Claude's reading was right. 3 of its "contradicted" labels were false. This reopens the decision in EVIDENCE.md about which check counts. |
| C10 | same | "office" added to the work-arrangement terms; a value that starts "not stated" counts as not stated | 3 correct quotes ("in one of our offices at least 25% of the time") were labelled insufficient because the list had "in office" only |
| C11 | same | saved replies may be re-read leniently (first JSON object; trailing text counted and reported) | one reply was valid JSON followed by stray non-JSON text; by rule it was not retried. Re-reading the saved bytes is not a new call. |

The original labels from the run are kept (`verified.jsonl`); the re-check of the same saved replies
under C9–C11 is `verified-recheck.jsonl` (`scripts/recheck_claims.py`, no network, no Claude call).
Memory still holds the original labels.

Later findings that reopen a decision will be added here, with the date.
