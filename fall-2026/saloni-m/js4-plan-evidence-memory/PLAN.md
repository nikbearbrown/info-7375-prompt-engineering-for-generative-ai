# PLAN — Job-Search Agent 4 (the gate)

**Version 0.1, written 2026-12-09 (UTC) before any JS4 code existed and before any JS4 run.**
Drafted by Claude Code from my JS3 agent. Review: §8. Changes after review: §9, never edited in place.

Fictional persona: Priya Nair (MS Information Systems, Dec 2025; JS1). The agent never applies,
emails, messages or logs in. Network: https GET only, two hosts (§5).

## 1. What one run does

Two watchers each look at their own boards, keep what the JS3 filter keeps, check what they can
check against the source, ask Claude to read each kept posting for five claims, check those claims
against the source, and write what they found into one shared memory with a version number.

- **W1 (greenhouse):** boards `anthropic`, `figma` on `boards-api.greenhouse.io`
- **W2 (ashby):** board `openai` on `api.ashbyhq.com`

## 2. Steps (machine-readable block below is what `js4/plan_check.py` reads)

| id | step | inputs | outputs | permissions |
|---|---|---|---|---|
| S1 | W1 collect | `config/sources.json`, budgets | `out/runs/<run>/W1/snapshot/` (raw bytes + sha256, postings, report) | GET `boards-api.greenhouse.io`; write `out/` |
| S2 | W2 collect | `config/sources.json`, budgets | `out/runs/<run>/W2/snapshot/` | GET `api.ashbyhq.com`; write `out/` |
| S3 | filter (JS3 FILTER.md v1.0, unchanged) | S1/S2 postings | `kept.jsonl` per watcher | read only; write `out/` |
| S4 | read memory | `out/state/seen.json` | the version read, remembered postings | read `out/state/` |
| S5 | liveness check | S3 kept, S4 remembered-as-live, S1/S2 reports | `liveness.jsonl` (live / gone / unknown, with source URL, HTTP status, time) | GET greenhouse per-job URL; write `out/` |
| S6 | Claude reads claims | S5 live kept postings | `claims.jsonl` (raw reply, start time, parsed claims with quotes) | `claude -p`, no tools, empty temp dir |
| S7 | verify claims | S6 claims, S1/S2 posting text and fields | `verified.jsonl` (each claim: supported / contradicted / insufficient, which check) | local only |
| S8 | write memory | S4 version, S5, S7, S1/S2 reports | `out/state/seen.json` v+1, `out/state/notes.jsonl`, rejected-write log | write `out/state/` only, compare-and-swap |
| S9 | report + trace check | S8 state, run trace | `REPORT.md`, `trace_check.json` | local only |

```json plan
{
  "plan_version": "0.1",
  "resources": ["config", "budgets", "state_file"],
  "steps": {
    "S1": {"needs": ["config", "budgets"], "makes": ["W1.snapshot"], "perms": ["net:boards-api.greenhouse.io", "write:out"]},
    "S2": {"needs": ["config", "budgets"], "makes": ["W2.snapshot"], "perms": ["net:api.ashbyhq.com", "write:out"]},
    "S3": {"needs": ["W1.snapshot", "W2.snapshot"], "makes": ["kept"], "perms": ["write:out"]},
    "S4": {"needs": ["state_file"], "makes": ["memory.read"], "perms": ["read:state"]},
    "S5": {"needs": ["kept", "memory.read", "W1.snapshot", "W2.snapshot"], "makes": ["liveness"], "perms": ["net:boards-api.greenhouse.io", "write:out"]},
    "S6": {"needs": ["liveness", "kept"], "makes": ["claims"], "perms": ["claude"]},
    "S7": {"needs": ["claims", "W1.snapshot", "W2.snapshot"], "makes": ["verified"], "perms": []},
    "S8": {"needs": ["memory.read", "liveness", "verified", "W1.snapshot", "W2.snapshot"], "makes": ["state.next", "notes"], "perms": ["write:state"]},
    "S9": {"needs": ["state.next", "verified", "liveness"], "makes": ["report"], "perms": ["write:out"]}
  },
  "granted": ["net:boards-api.greenhouse.io", "net:api.ashbyhq.com", "write:out", "read:state", "write:state", "claude"]
}
```

## 3. Dependencies, and is this order executable?

```mermaid
graph LR
  S1[S1 W1 collect] --> S3[S3 filter]
  S2[S2 W2 collect] --> S3
  S3 --> S5[S5 liveness]
  S4[S4 read memory] --> S5
  S5 --> S6[S6 Claude claims]
  S6 --> S7[S7 verify]
  S5 --> S8[S8 write memory]
  S7 --> S8
  S4 --> S8
  S8 --> S9[S9 report + trace check]
```

The graph is acyclic. Acyclic is not the same as runnable, so `js4/plan_check.py` checks four
things and the test suite runs it on this block and on broken plans:

1. **Acyclic:** a topological order exists.
2. **Every input exists when its step runs:** each `needs` is a starting resource or was `made` by
   an earlier step in that order. (An acyclic plan can need something no step makes.)
3. **Every permission is granted:** each step's `perms` is in `granted`. (An acyclic plan can need
   a host that is not on the allow-list.)
4. **The budget covers the plan:** the GETs and Claude calls the plan needs at its maximum fit the
   budget (§6). (An acyclic plan can need 60 calls when 12 are allowed.)

## 4. Evidence on the edges (each is a condition a stranger can test)

| edge | what must be handed over | test |
|---|---|---|
| S1/S2 → S3 | board report `status == "ok"`, `seen == true`, `postings > 0`; sha256 of the saved raw file equals the recorded `raw_sha256` | recompute sha256 of `raw/*.json.gz` after gunzip |
| S3 → S5 | every kept uid exists in that watcher's snapshot; `filter_version` equals the version in FILTER.md's block | set difference is empty; string equality |
| S4 → S5, S8 | the version number read, and the file's sha256 at read time | stored in the run trace |
| S5 → S6 | every kept uid has exactly one liveness record with `status` in {live, gone, unknown}, a URL, an HTTP status or error, and a UTC time; only `live` goes on | count and field check |
| S6 → S7 | every Claude reply saved raw with `started_utc`; parsed claims each have `kind`, `value`, `quote` | JSON parse; field check |
| S7 → S8 | every claim has a label in {supported, contradicted, insufficient} and the name of the check that gave it | field check |
| S8 → S9 | new version = read version + 1; every remembered fact has `source` and `observed_utc`; every rejected write is in the log | recompute from the file |
| S9 → done | every number in REPORT.md equals the same number recomputed from the trace files | `js4/trace_check.py` |

## 5. Stop conditions and refusal paths

| when | the agent | it reports |
|---|---|---|
| a board GET fails, times out, or returns 0 jobs | marks the board **not seen**; does **not** mark its remembered postings gone; the other watcher continues | "board X not seen" — never "nothing new" |
| the policy refuses a URL (host, scheme, method, credentials) | stops that request; never retries it | the refused URL and the reason |
| a liveness GET fails (timeout, 5xx) | records `unknown`, not `gone` | count of unknown |
| a Claude reply does not parse, or the budget is used up | records the posting as **unverified**; no identical retry. A retry is allowed only after a logged change (prompt version, input) | which postings were not read |
| a claim check fails | labels the claim; never re-asks Claude the same question to get a different answer | the label and the check |
| a memory write is stale (version moved) | rejects the write, re-reads, merges once, tries once more; if that fails too, stops and keeps its result in the run folder | the rejected write and both versions |
| posting text contains instructions | treats it as data: it is stored quoted and passed to Claude inside a data tag; nothing in a posting can choose a tool, URL or file | the uid, flagged |
| anything needs login, POST, apply, email | refuses; there is no tool for it | — |

## 6. Budgets and who can change them

`config/budgets.json`: per run at most **3 board GETs**, **40 liveness GETs**, **12 Claude calls**,
**15 minutes**. Only Saloni changes them, by editing the file in a commit. The agent reads the file
and never writes it; `js4/policy.py` refuses writes outside `out/`.

## 7. Memory rule and premortem (written before the code)

**Revision rule.** `out/state/seen.json` has `version`. A writer reads version *v* and may write
only if the file is still at *v* (compare-and-swap under an exclusive lock file); the write makes
*v+1*. Otherwise the write is **stale** and is rejected. Every remembered fact carries `source`
(the URL or check that produced it) and `observed_utc`. "Live" in memory means "was live when
last observed", never "is live".

**Premortem — predicted 2026-12-09, before the code and before the failure was triggered.**
*Prediction:* the shared memory will fail when one watcher's board fetch fails: the update rule
"gone = remembered − seen now" will mark every posting of that board as gone, and the next
report will show a mass disappearance that never happened. *Trigger on purpose:* run W2 with its
board GET forced to fail, after a good run. *What the design should do:* treat absence as evidence
only after a complete, successful fetch of that board (§5 row 1). Whatever the design actually
does is recorded in PREMORTEM.md, including if it fails.

## 8. Review

_Pending: Claude (a fresh `claude -p` call with no project context) is the first reviewer.
Saloni verifies each criticism._

## 9. Changes after review and later findings

_None yet. A later finding that reopens a decision is logged here with what changed and why._
