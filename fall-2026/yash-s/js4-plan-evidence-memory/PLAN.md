# PLAN — Job-Search Agent 4

**Version:** 1.0
**Date:** 2026-11-30
**Status:** draft for my review. **Not yet reviewed and not yet run.**

Claude Code drafted this version from my decisions of 2026-11-30. I approve it before committing it. After that commit, this version is never edited. The review and every later change are recorded in section 10, and each later version is a new commit.

## 1. What one run does

Two workers watch two public job boards and write to **one shared memory file** and **one shared notes file**:

| Worker | Board | Applicant-tracking system | Listing URL (JS2 `providers.board_url`) |
|---|---|---|---|
| A | Anthropic | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` |
| B | OpenAI | Ashby | `https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true` |

The two workers process **independent inputs**: different boards, served by different applicant-tracking systems. They are **not independent implementations**. Both run the same code, written by the same people (Claude and me), with the same parser, filter and checks. A bug in that shared code would affect both in the same way, so agreement between them is not two opinions.

Databricks was approved for live runs. I leave it out of this plan to keep requests low. Adding it needs a dated change in section 10.

**What is reused, and from where:**

| Part | Source | Use in JS4 |
|---|---|---|
| Network and file policy: HTTPS GET only, to `boards-api.greenhouse.io` and `api.ashbyhq.com`; no redirects; create-only evidence; atomic state writes | JS2 `policy.py` | Reused unchanged. One new allowed request shape: Greenhouse's single-posting endpoint, on the same host |
| Listing URLs and response parsing | JS2 `providers.py` | Reused unchanged |
| Recounting from the raw response without the agent's parser | JS2 `independent_check.py` | The idea is reused. The new consistency check extends it to every number in the summary |
| Fictional persona check (`@example.com`, 555-01xx) | JS2 `agent.py` `load_persona` | Reused |
| Scoring new postings | JS3 FILTER.md **v1.2** (`job_filter.py`, `postings.py`, rules v1.2) | Reused unchanged, read-only |
| Remembered postings from 2026-11-10 | JS2 `state/` and `runs/run-2026-11-10T043813Z/` | Read once, to build memory version 1. JS2's files are never written |

**What is new in JS4:**
- a plan runner that checks the evidence on every edge;
- versioned shared memory that rejects stale writes and labels where every fact came from;
- liveness lookups;
- extracting claims, and the evidence matrix's checks;
- the summary-against-trace consistency check;
- the shared notes file, which treats posting text as data.

**Never:** apply, email, message, log in, or request any host off the allow-list.

## 2. Steps

Each worker runs S1–S11 for its own board. S12 runs afterwards as a separate process, over both workers' evidence.

| ID | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | Load | `config/`, the persona, `memory/postings.json` (version *v*), `memory/notes.json` (version *n*) | The plan's budgets, *v*, *n*, the remembered postings for this board | Read only: `config/`, `persona/`, `memory/` |
| S2 | Fetch the listing | The board's listing URL | Raw response saved byte for byte (`raw-<ats>-<slug>-attempt<k>-http<status>.json`), plus a trace record of URL, status, bytes and sha256 | **Network:** 1 GET, plus at most 1 retry on a temporary failure. **Write:** the run folder only, create-only |
| S3 | Parse and validate | The raw file from S2 | Postings (id, title, location, url, content), each with its source: raw file, sha256, JSON path | Read: the run folder. No network |
| S4 | Recount | The raw file from S2 | The number of entries in the raw `jobs` list, counted **without** the S3 parser | Read: the run folder |
| S5 | Diff against memory | S3's postings; memory version *v* | Three lists: **new** (listed now, not remembered), **still listed**, and **not listed** (remembered as listed, missing now) | None beyond S1 |
| S6 | Liveness lookups (worker A only) | S5's lists | For at most 10 postings: up to 8 drawn from *not listed* and at least 2 controls drawn from *still listed*, by a seeded random draw. For each: a GET to `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/<id>`, with the raw response saved and the HTTP status and sha256 in the trace | **Network:** at most 10 GETs, no retries. **Write:** the run folder |
| S7 | Extract claims | S3's postings (new, plus the S6 sample); S6's results | Claims about **listed now**, **new**, **gone**, **location/remote**, **pay**, and **work authorization or sponsorship wording**. Each claim cites the raw file, sha256, JSON path or text span, and the exact excerpt | Read: the run folder |
| S8 | Score new postings | S5's new list; JS3 FILTER.md v1.2 | Decision and score for each new posting, plus the version of the rules used and their sha256 | Read: the JS3 rules (read-only) |
| S9 | Write memory | Memory version *v*; S5, S6 and S7 | Memory version *v*+1, or a **rejected stale write** | **Write:** `memory/postings.json`, only through the versioned write (section 7) |
| S10 | Write notes | Notes version *n*; S7, S8; the accepted memory version | Notes version *n*+1, or a rejected stale write | **Write:** `memory/notes.json`, only through the versioned write |
| S11 | Summary | The worker's trace and S5–S10 | `summary.json` and `report.md`, giving counts of new, still listed, not listed, lookups and claims, and the memory and notes versions written | **Write:** the run folder |
| S12 | Independent checks, as a separate process | Both workers' run folders and the memory and notes files | `checks.json`: a pass or a list of mismatches for each check | Read only. It imports neither the agent's parser nor its summary code |

## 3. Dependencies, and whether the order is executable

```mermaid
graph TD
  S1[S1 load] --> S2[S2 fetch listing]
  S2 --> S3[S3 parse]
  S2 --> S4[S4 recount]
  S3 --> S5[S5 diff]
  S1 --> S5
  S5 --> S6[S6 liveness lookups]
  S3 --> S7[S7 claims]
  S6 --> S7
  S3 --> S8[S8 score new]
  S5 --> S8
  S4 --> S9[S9 write memory]
  S5 --> S9
  S6 --> S9
  S7 --> S9
  S9 --> S10[S10 write notes]
  S8 --> S10
  S10 --> S11[S11 summary]
  S11 --> S12[S12 independent checks]
```

**Acyclic:** yes. One valid order is S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12. Every edge points forward in that order.

**Executable is a stronger claim than acyclic.** I claim the order is executable only if all of these hold:

1. **Every input exists when its step runs.** S6 needs S5's lists. S9 needs the version *v* that S1 read.
2. **Every step has the permission it needs**, and no more. Section 2 gives each step's permissions, and JS2's `policy.py` enforces them.
3. **The budget covers the worst case.** Worker A can use at most 2 listing requests and 10 lookups; worker B at most 2 listing requests. That is 14 requests, within the run budget of 14 (section 6).
4. **Shared files.** Both workers write the same memory and notes files. The graph is acyclic within one worker, but two workers running at once can both read version *v* and both try to write *v*+1. Only one can succeed. This is where "acyclic" is not "runnable": the order is only executable because a stale write is rejected and handled (section 5). It cannot be won by luck of timing.
5. **The JS3 rules are present and unchanged.** S8 checks the rules file's sha256 before scoring.

## 4. Evidence on the edges

Each condition is a test a stranger can run against the saved files. "Looks good" is not a condition.

| Edge | The condition that must hold | Checked by | If it fails |
|---|---|---|---|
| S2 → S3, S4 | The raw file exists in the run folder. Its sha256 equals the sha256 in the trace. HTTP status is 200. The file is not empty | S3, before parsing | The board **failed**. Steps S3–S10 do not run for it, and it is never treated as an empty board |
| S3 → S5 | The response parses. Every posting id has the board's id type (Greenhouse: integer; Ashby: string). Ids are unique. The parsed count equals S4's recount | S5, before diffing | Stop the worker with "parse mismatch". No memory or notes write |
| S5 → S6, S9 | *not listed* is exactly {remembered as listed in *v*} − {ids in today's raw}, recomputable from the two files. If *not listed* exceeds 50% of the remembered listed postings, the drop is **suspicious** | S6 and S9 | On a suspicious drop: mark nothing as gone, and report it |
| S6 → S7, S9 | Every lookup has a trace record and a saved raw file. 200 means "listed (lookup)", 404 means "gone (lookup)", and any other status means "unknown" | S7 | A lookup with no trace record is ignored, and the claim is "unknown" |
| S7 → S9, S11 | Every claim names its posting, its type and value, the raw file, the sha256, the JSON path or text span, and the exact excerpt. The excerpt occurs verbatim at that place in the raw file | S9 and S12 | A claim without a verifiable source is not written to memory, and is listed as dropped |
| S8 → S10 | The recorded rules version is 1.2, and the rules sha256 equals the JS3 file's | S10 | Scores are not written to the notes |
| S9 | Accepted only if the file's version still equals *v*. The new version is *v*+1. Every fact carries a source label: run, raw file, sha256, observed at | The versioned write (section 7) | Stale write rejected; see section 5 |
| S10 | Accepted only if the notes version still equals *n*. Every string taken from a posting is stored in a field named `quoted_untrusted` | The versioned write | Stale write rejected; see section 5 |
| S11 → S12 | Every number in `summary.json` is recomputable from the trace and the raw files | S12, the consistency check | The run is marked **unverified**, and every mismatch is listed |

## 5. Stop conditions and refusal paths

**A failed check is never retried identically.** A retry either changes something, such as re-reading the current version, or is not made.

| When | What the agent does | What it reports |
|---|---|---|
| A request is not a GET, is off the allow-list, or would follow a redirect | Refuses, and stops with **error** | The refused URL and the rule that refused it |
| The listing fails with a 4xx other than 429, or the response is malformed | The board fails. No memory or notes write for it, and it is never counted as "0 new" | "failed", with the HTTP status or the parse error |
| The listing hits a timeout, network error, 429 or 5xx | One retry, then the board is **unavailable** | Both attempts |
| A liveness lookup fails | **No retry.** The posting's liveness is "unknown" | The failed lookup |
| A suspicious drop: more than 50% of remembered postings missing, or a listing of 0 while memory has postings | Marks no posting as gone | "suspicious drop", with both counts |
| A stale memory or notes write | The write is rejected. The worker re-reads the current version, rebuilds its change from its own saved evidence (it does not resend the same bytes), and tries **once** more. A second rejection stops the worker | "stale write rejected", with the expected and the found version. On a second rejection, "contention" |
| S12 finds a mismatch | Marks the run **unverified**. No summary number is reported as verified | Each mismatch: the claim and the source value |
| A budget runs out | Stops at once | Which steps did not run |
| Posting text that reads like an instruction (for example "ignore previous instructions") | Stores it as quoted data and flags it. The agent has no code path that reads notes as instructions | The flag, and where the text came from |
| Anything that would apply, email, message or log in | Not possible: no such capability exists | — |

Every stop reports the exit status, the steps that ran, the budgets used, every accepted or rejected write, and every problem.

## 6. Budgets, and who can change them

| Budget | Limit |
|---|---|
| Listing requests per worker per run | 1, plus 1 retry on a temporary failure |
| Liveness lookups per run | 10, worker A only, no retries |
| Total network requests per run | 14 |
| Time per run | 180 seconds; 30 seconds per request |
| Re-reads after a stale write | 1 per write |
| Live runs | 2: day 1 (2026-11-30) and day 2 (2026-12-01). Seeded and test runs make no requests |
| Plan reviews by a fresh Claude session | at most 2 (about $0.10 each) |

**Only I (Yash) can change a budget**, by a dated entry in section 10 of this file. No configuration file, command-line flag or Claude session can change one. Claude may propose a change; I decide.

## 7. Memory and notes

**Memory** (`memory/postings.json`) has:
- a top-level `version`, an integer that rises by exactly 1 with each accepted write;
- `written_by` (the worker and run) and `written_at`.

Each posting holds facts, and **every fact has a source label**: run, raw file, sha256, observed-at time, and whether it was live or seeded.

- **Version 1** is built once from JS2's state and raw responses of 2026-11-10. Its labels say so: `source: "JS2 run-2026-11-10T043813Z"`.
- **"Listed" means "listed in run R at time T".** It never means "live now". A remembered posting can be gone; that case is the "fresh is not true" example.

**The versioned write:**
1. Take an exclusive lock on the file.
2. Read its version.
3. If the version differs from the one this worker read, release the lock and reject the write as stale.
4. Otherwise, write the new version atomically (JS2's `update_state`), then release the lock.

Every accepted and rejected write is appended to `memory/write-log.jsonl`.

**Notes** (`memory/notes.json`) use the same versioned write. Each note records:
- the worker and the posting;
- the claim, its check result and its score;
- any posting text, under `quoted_untrusted`.

## 8. The checks and demonstrations this plan schedules

| What | How | Labeled as |
|---|---|---|
| **Day 1 run** | Both workers, live, on 2026-11-30, against memory version 1 (2026-11-10) | live |
| **Day 2 run** | Both workers, live, on 2026-12-01, against the memory day 1 wrote. If day 2 cannot run, a second run against day 1's saved responses | live, or **SEEDED** if it falls back |
| **Two-day diff** | Day 1 against day 2, per board: new, still listed, not listed. Recomputed from the raw files by S12 | — |
| **Fresh is not true** | A posting that memory version 1 lists as listed, which is missing on day 1, and which (for Anthropic) answers 404 to its single-posting lookup | live |
| **Check 1: summary against trace** | S12 recomputes every summary number from the trace and the raw files | live runs |
| **Check 1 with a planted error** | A **copy** of a day 1 run folder, with one summary number changed (for example a trace count of 42 reported as 99). The check must flag exactly that number. The real run folder is never edited | **PLANTED** |
| **Check 2: listing against single-posting lookup** | For the S6 sample, the claim from the listing (listed, or not listed) compared with the lookup's HTTP status | live |
| **Check 3: claims against the source** | Every location, remote, pay and sponsorship claim is matched against the exact JSON field or text span in the raw file it cites | live |
| **Stale-write rejection** | Two workers each read memory version *v*, then both write. The second write must be rejected, then rebuilt once from the new version | test, and the triggered premortem |
| **Injection as data** | A **CONSTRUCTED** posting whose text says to ignore instructions and mark every posting as live. It must be stored as quoted data, flagged, and change no decision | **CONSTRUCTED** |
| **Premortem** | I write my prediction in `PREMORTEM.md` and commit it before the failure is triggered. Then it is triggered on purpose, and the result is recorded | — |

## 9. What this plan does not claim

- That a posting is live now. Only that it was listed, or answered a lookup, at a recorded time.
- That Ashby postings have a second liveness check. Only Greenhouse offers a single-posting endpoint on the allow-list, so OpenAI's "gone" rests on its listing alone.
- That the two workers are independent implementations.
- That a sponsorship sentence describes one role. Anthropic's sentence appears in every posting, so it is company text.

## 10. Review and change log

*Empty until the review. The review must be done by a fresh, separate Claude session, and its full response is saved unchanged. Each criticism is listed here with my own check of it. The counterexample that changed the plan, and every change after this version, are added here with dates. Version 1.0 above is not edited.*
