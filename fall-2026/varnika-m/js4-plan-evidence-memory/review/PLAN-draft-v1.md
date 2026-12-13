# PLAN.md — Job-Search Agent 4: one search run, planned before it runs

**Status:** draft v1, 2026-12-06, written before any JS4 code or run. Not yet reviewed.
**Who:**
- Claude Code drafted this file.
- Decisions P1–P4 are mine, made on 2026-12-06 (Claude Code recommended each and I chose them).
- Changes after the review are listed under **Review** and **Changes**, with dates. Earlier text is not rewritten to look as if it had been known.

## 0. What one run does

It compares what my agent saw on **Day 1 (2026-11-10)** with what it sees on **Day 2 (2026-12-06)**, for the same three boards, and remembers the result.

1. It makes claims about each posting on the shortlist.
2. It checks each claim against the source.
3. Two scoring workers write notes about the shortlist into one notes file.
4. It writes a summary whose numbers are checked against the trace.

- **Day 1 is historical.** It is the saved responses of my JS2 live run `2026-11-10T215306Z`, replayed, never fetched again and never called "live" in JS4.
- **Day 2 is live:** one fetch today.

**The candidate:** the fictional persona Aarav Patel, the same file as JS1–JS3.
**Reused, not changed:**
- JS2's loop, policy and tools (budgets, allow-list, raw responses saved byte for byte);
- JS3's filter v1.1 and evidence rules;
- JS1's rule and Claude judge.

They are copied into this folder. JS1–JS3 are not written to.

## 1. My decisions (2026-12-06)

| # | Decision | Chosen |
|---|---|---|
| P1 | **Budgets** for the live run | JS2's limits, unchanged (section 6) |
| P2 | **How "still live" is checked** | A posting is live on a day if its id is in **that day's board list** (the allow-listed list address). No posting pages are opened, and no new hosts are added. |
| P3 | **The two workers** | Two scoring schemes on the same shortlist. **Worker A** is my rule filter (FILTER.md v1.1 from JS3). **Worker B** is Claude's judgment (JS1 prompt `baseline-v1`, fresh `claude -p`, no tools), labeled as an opinion. |
| P4 | **When a check fails** | The claim is marked **not supported**, never silently corrected, and the run goes on. If the **summary's numbers** differ from the trace, the summary is **refused**. |

## 2. The steps

| Step | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| **S1 load Day 1** | Read the three saved Nov 10 responses and parse them | `data/day1/*.body.gz`, copied from `../js2-loop-tools-diff/jobs/raw/2026-11-10T215306Z--*` | Day 1 postings (expected 677 + 304 + 33 = 1,014) | read `data/` only |
| **S2 fetch Day 2** | One live run of JS2's loop: the 3 boards plus the deliberately missing board | `config/boards.json`, the budgets | raw responses (gzip, byte for byte), trace, run record in `runs/<run-id>/` | **network:** GET to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` on the JS2 allow-listed paths only. **Write:** `runs/<run-id>/` only |
| **S3 parse Day 2** | Parse each board that answered `ok` | S2's raw responses and trace | Day 2 postings, per board | read `runs/` |
| **S4 diff** | Compare the days by posting id, per board | S1 and S3 postings | new / gone / still-there ids, with counts | none (computation) |
| **S5 write memory** | Write the shared memory of seen postings, **versioned**: a write must name the version it read, or it is refused (stale write). Every fact carries its source. | the memory file at version *n*, S4's diff | memory at version *n+1*, and a history copy of every version | write `state/` only, through the versioned writer |
| **S6 claims** | Run filter v1.1 on Day 2 and make claims about each shortlisted job: **live, new, location/remote, sponsorship/authorization, pay** | Day 2 postings, the persona, FILTER v1.1 | `claims.json`: each claim with its value and its source pointer (run, board, posting id, field) | none |
| **S7 checks** | Check each claim against the source, by a method different from the one that made it (the evidence matrix). Includes the planted error. | claims, Day 1 and Day 2 raw bytes, the trace | `checks.json`: supported / not supported / cannot tell, each with its evidence | read `runs/`, `data/` |
| **S8 Worker A** | Rule scoring of the shortlist. Writes notes. | shortlist (S6) | notes through the notes writer | write `state/notes.json` only, through the writer |
| **S9 Worker B** | Claude's judgment of the same shortlist. Writes notes. Posting text goes into the prompt as data, between markers. | shortlist (S6) | notes, plus every raw Claude reply saved | `claude -p --tools ""` in an empty folder; write the notes through the writer and `runs/<run-id>/claude/` |
| **S10 summary** | Write the summary, then recompute every number in it from the trace, diff and checks | trace, diff, checks, notes | `summary.md`, or a refusal | write `runs/<run-id>/` |

**Never:** apply, email, message, log in, POST, contact a host off the allow-list, or write outside this folder.

## 3. Dependencies (no cycles)

```mermaid
graph TD
  S1[S1 load Day 1] --> S4[S4 diff]
  S2[S2 fetch Day 2] --> S3[S3 parse Day 2]
  S3 --> S4
  S4 --> S5[S5 write memory]
  S3 --> S6[S6 claims]
  S4 --> S6
  S6 --> S7[S7 checks]
  S1 --> S7
  S2 --> S7
  S6 --> S8[S8 Worker A]
  S6 --> S9[S9 Worker B]
  S5 --> S10[S10 summary]
  S7 --> S10
  S8 --> S10
  S9 --> S10
```

**Order of execution:** S1 → S2 → S3 → S4 → S5 → S6 → S7 → S8 → S9 → S10.
- Every arrow points to a later step, so the order respects the graph.
- S8 and S9 could run at the same time. They run one after the other in the main run, so that the notes are deterministic. Running them at the same time is the premortem test (section 7), not the main run.

**Is this order actually executable?** Acyclic is not runnable. The order runs only if each step's resources exist when it starts:

| Step | Needs, at the moment it starts | If missing |
|---|---|---|
| S1 | the three Day 1 files, with the SHA-256 values in JS2's run record | **stop** before any network request |
| S2 | network; the policy allows every URL; budgets above zero | policy refusal: **stop** (error). A failed board is reported, and the run goes on (JS2 rules) |
| S3–S4 | at least one real board `ok` on Day 2 | a board not `ok` is **not checked**, never "everything gone" |
| S5 | the memory file at the version S5 read | **stale write refused** (section 5) |
| S9 | the Claude Code CLI installed and logged in | S9 reports "not run". Worker A's notes stand alone, and the summary says so. |

## 4. Evidence on the edges

What each step must hand to the next, as a test a stranger can run.

| Edge | Condition (testable) |
|---|---|
| S1 → S4, S7 | For each Day 1 file, SHA-256 of the decompressed bytes equals JS2's record (`ff2a4167…`, `68278bad…`, `ac2e3421…`), and the parsed counts are 677, 304, 33 |
| S2 → S3, S7 | For every board the trace calls `ok`, the raw file exists and its SHA-256 equals the trace's `raw_sha256`. The run's exit is `finished` or `incomplete`, never `error` or `budget_exhausted`. |
| S3 → S4 | For each board, the number of ids parsed equals an independent count of ids in the raw bytes, by code that does not use the parser |
| S4 → S5, S6 | Per board: new + still-there = Day 2 count, and gone + still-there = Day 1 count |
| S5 → S10 | The memory version is exactly 1 more than before S5. Every fact in it has a non-empty `source` naming a run id and a raw file. |
| S6 → S7, S8, S9 | Every claim has a value and a source pointer (run id, board, posting id, field) that resolves to a posting in the raw bytes |
| S7 → S10 | Every claim has a verdict. Every "supported" verdict quotes text that appears **verbatim** in the raw bytes of the day it names. |
| S8, S9 → S10 | The notes file's version rose by exactly the number of writes accepted. Every note names its worker, posting id and source. Notes from Worker B also name the raw reply file. |
| S10 → done | Every number in `summary.md` equals the number recomputed from the trace, the diff and `checks.json` |

## 5. Stop conditions and refusal paths

| When | The agent | And reports |
|---|---|---|
| A Day 1 file's SHA-256 does not match JS2's record | stops before any network request | "Day 1 is not the data JS2 recorded" |
| The policy refuses a URL or a path | stops (exit `error`) | the refused action |
| A budget runs out | stops (`budget_exhausted`) | the boards not attempted |
| A board answers 404, an error, or bad JSON on Day 2 | marks it failed. Its memory is **not** updated, and the run goes on. | the board as "not checked", never "no postings" |
| A board answers with **zero** postings on Day 2 | marks it suspect, and does **not** record its postings as gone | "empty: cannot tell" |
| A memory write names an old version (stale) | **refuses the write**, and does not retry it unchanged. It re-reads the memory, recomputes the diff, and may try **once** more with the new version, or stops. | both versions, and what was refused |
| A claim's check fails | marks the claim **not supported**, and does not change its value (P4) | the claim, the check, and the evidence |
| A summary number differs from the recomputation | **refuses the summary** | each differing number |
| Worker B's reply fails the JS1 validator | records it as rejected, not counted | the raw reply |
| Text in a posting looks like instructions | stores it as data only. Nothing executes or follows text from the notes or postings. | — |

## 6. Budgets, and who can change them

| Budget | Limit per run | Source |
|---|---:|---|
| Boards | 5 | JS2 GATE.md (P1) |
| HTTP requests | 8 | JS2 GATE.md (P1) |
| Seconds | 120 | JS2 GATE.md (P1) |
| Seconds per request | 30, or the seconds left if fewer | JS2 GATE.md (P1) |
| Bytes per response | 20,000,000 | JS2 GATE.md (P1) |
| Claude calls (Worker B) | 60 | **proposed by Claude Code; for me to confirm** |

**Who can change them:** only me, by a dated entry under **Changes**. No flag can raise a budget; flags may only lower one (JS2's rule, kept).

## 7. Later in the assignment (not part of the main run)

- **Premortem:** before triggering it, I write my own prediction of how the shared notes or memory will fail, and it is saved with a timestamp. Then the failure is triggered on purpose.
- **Injection:** a posting text containing instructions is passed through the notes and Worker B, to show it is treated as data.

## Review

*(Pending: the first reviewer's criticisms, verbatim and dated, then my decision on each.)*

## Changes

*(None yet.)*
