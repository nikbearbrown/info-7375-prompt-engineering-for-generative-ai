# PLAN.md — Job-Search Agent 4: one search run, planned before it runs

**Status:** v2, 2026-12-06, revised after the first review. **No JS4 code exists and no JS4 run has happened yet.**
**Who:**
- Claude Code drafted this file.
- Decisions P1–P6 are mine (P1–P4 before the review, P5–P6 after it).
- The first draft is kept unchanged in git (`bc79d54d`) and as [review/PLAN-draft-v1.md](review/PLAN-draft-v1.md).
- The review is kept verbatim in [review/](review/), and **Changes** at the end lists what changed and why.

## 0. What one run does

It compares what my agent saw on **Day 1 (2026-11-10)** with what it sees on **Day 2 (2026-12-06)**, for the same three boards, and remembers the result.

1. It makes claims about each posting on the shortlist.
2. It checks each claim against the source.
3. Two scoring workers write notes about the shortlist into one notes file.
4. It writes a summary, and separate code checks every number in it against the trace.

- **Day 1 is historical:** the saved responses of my JS2 live run `2026-11-10T215306Z`, replayed. It is never fetched again and never called "live" in JS4.
- **Day 2 is live:** one fetch today.

**The candidate:** the fictional persona Aarav Patel.
**Reused, not changed:** JS2's loop, policy and tools; JS3's filter v1.1 and evidence rules; JS1's rule and Claude judge. They are copied into this folder. JS1–JS3 are not written to.

## 1. My decisions

| # | Decision | Chosen | When |
|---|---|---|---|
| P1 | Budgets for the live fetch | JS2's limits, unchanged (section 7) | before the review |
| P2 | How "still live" is checked | A posting is live on a day if its id is in **that day's board list** (the allow-listed list address). No posting pages, no new hosts. | before the review |
| P3 | The two workers | Two scoring schemes on the same shortlist. **Worker A:** my rule filter (FILTER.md v1.1, JS3). **Worker B:** Claude's judgment (JS1 prompt `baseline-v1`, fresh `claude -p`, no tools), labeled as an opinion. | before the review |
| P4 | When a check fails | The claim is marked **not supported**, never corrected, and the run goes on. If the summary's numbers differ from the recomputation, the summary is **refused**. | before the review |
| P5 | Worker B's budget | **at most 60 Claude calls and 15 minutes**; stop at whichever comes first. The 120-second budget is for HTTP fetching (S2) only. | after the review |
| P6 | The counterexample that changed the plan | review criticism **#2** (section 9) | after the review |

## 2. Definitions used everywhere

- **Body hash:** `raw_sha256` = SHA-256 of the **decompressed HTTP response body**. The stored file `*.body.gz` is checked by decompressing it first and hashing the result. This is JS2's rule (`../js2-loop-tools-diff/agent/loop.py`, line 247).
- **Decoded:** the body parsed as JSON. "The decoded value at path P" means the JSON value at P, for example `jobs[12].location.name`.
- **Posting text:** for one posting, its description after JSON decoding, then HTML-unescaping (twice for Greenhouse, which escapes its HTML), then removing tags and collapsing whitespace. For Lever, the description, `lists` and `additional` are joined. "Verbatim" means a substring of the posting text, computed by the checker from the body whose hash it names.
- **Posting count:** the length of the decoded top-level list of postings (`.jobs` for Greenhouse and Ashby, the top-level array for Lever). It is computed by the checker module, not by the parser, and never by searching the text for `"id":`, which matches nested ids (2,855 matches for 677 Anthropic jobs).
- **Ids:** every count in the diff counts **unique** ids. Duplicated ids are reported as a separate number.
- **Usable board:** a board whose answer on that day was `ok` with at least one posting.

## 3. The steps

| Step | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| **S1 load Day 1** | Check and parse the three saved Nov 10 responses | `data/day1/*.body.gz`, copied from `../js2-loop-tools-diff/jobs/raw/2026-11-10T215306Z--*` | Day 1 postings and id sets per board (expected 677, 304, 33) | read `data/` |
| **S2 fetch Day 2** | One live run of JS2's loop: the 3 boards plus the deliberately missing board | `config/boards.json`, the HTTP budgets | raw bodies (gzip), trace and run record in `runs/<run-id>/` | **network:** GET to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` on the JS2 allow-listed paths only. **Write:** `runs/<run-id>/` |
| **S3 parse Day 2** | Parse each usable board | S2 bodies and trace | Day 2 postings and id sets; each posting's text and its text hash | read `runs/` |
| **S4 diff** | Compare the days by unique id, per **usable-on-both-days** board | S1 and S3 | `diff.json`: new / gone / still-there ids and counts per included board; **excluded boards with their reason**; duplicate counts | write `runs/<run-id>/` |
| **S5 write memory** | Write the shared memory of seen postings through the versioned writer (section 6) | memory at the version read, S4 diff | memory at the next version; a history copy of every version | write `state/` through the writer only |
| **S6 shortlist and claims** | Run filter v1.1 on Day 2. For each shortlisted job, make claims: **live, new, location/remote, sponsorship/authorization, pay**. | Day 2 postings and texts, persona, FILTER v1.1, diff | `shortlist.json` (ids, filter result, text hash); `claims.json` (each claim: value, kind, source pointer) | write `runs/<run-id>/` |
| **S7 checks** | Check each claim by the method its kind requires (section 5). Includes the planted claim error. | claims, Day 1 and Day 2 bodies, the trace | `checks.json`: supported / not supported / cannot tell, with the evidence | read `runs/`, `data/`; write `runs/<run-id>/` |
| **S8 Worker A** | Rule-score every shortlisted job; write one note each | `shortlist.json`, posting texts | notes through the notes writer (section 6) | write `state/notes.json` through the writer only |
| **S9 Worker B** | Claude's judgment of every shortlisted job, within P5. Posting text goes into the prompt as data, between markers. | `shortlist.json`, posting texts | one note each, or a recorded status (`rejected`, `not run: budget`, `not run: no CLI`); every raw reply saved | `claude -p --tools ""` in an empty folder; write notes through the writer, and `runs/<run-id>/claude/` |
| **S10 write summary** | Write `summary.md` | diff, checks, notes, memory history, Claude replies | `summary.md` | write `runs/<run-id>/` |
| **S11 check summary** | **Separate code** (not the summary writer) recomputes every number in the summary. It is also run once on a planted copy of the summary (section 5, X7). | `summary.md`, trace, diff, `checks.json`, notes and notes history, memory history, `claude/` replies | `summary-check.json`: every number recomputed, and the verdict **accepted** or **refused** | read; write `runs/<run-id>/` |

**Never:** apply, email, message, log in, POST, contact a host off the allow-list, or write outside this folder.

## 4. Dependencies, order, and whether it can run

```mermaid
graph TD
  S1[S1 load Day 1] --> S4[S4 diff]
  S2[S2 fetch Day 2] --> S3[S3 parse Day 2]
  S3 --> S4
  S4 --> S5[S5 write memory]
  S3 --> S6[S6 shortlist and claims]
  S4 --> S6
  S6 --> S7[S7 checks]
  S1 --> S7
  S2 --> S7
  S6 --> S8[S8 Worker A]
  S3 --> S8
  S6 --> S9[S9 Worker B]
  S3 --> S9
  S5 --> S10[S10 write summary]
  S7 --> S10
  S8 --> S10
  S9 --> S10
  S10 --> S11[S11 check summary]
  S2 --> S11
  S4 --> S11
  S5 --> S11
  S7 --> S11
  S8 --> S11
  S9 --> S11
```

**Order of execution:** S1 → S2 → S3 → S4 → S5 → S6 → S7 → S8 → S9 → S10 → S11. Every arrow points to a later step in this order, so the graph has no cycle and the order respects it.

S8 and S9 run one after the other, so the **order** of notes is fixed. Worker B's **content** is not deterministic (Claude), so it can be reproduced only from the saved replies. Running S8 and S9 at the same time is the premortem test, not the main run.

**Is the order actually executable?** Acyclic is not runnable. Each step runs only if what it needs exists when it starts:

| Step | Needs, when it starts | If missing (the report is in section 8) |
|---|---|---|
| S1 | the three Day 1 files, with body hashes equal to JS2's record | stop before any network request |
| S2 | network; every URL allowed by the policy; HTTP budgets above zero | policy refusal: stop. A failed board goes on as "not usable" (JS2 rules). |
| S3–S4 | at least one board usable on **both** days | no board usable: stop before S5 |
| S5 | the memory file and its version | stale write: section 6 |
| S8–S9 | each shortlisted job's text, with its hash | that job is not scored and is reported |
| S9 | the Claude Code CLI installed and logged in; P5 budget left | `not run: no CLI` or `not run: budget` for each job left |
| S11 | every input listed for S11 | S11 cannot accept the summary, so the summary is refused |

## 5. The evidence matrix: how each claim kind is checked, and whether the check is independent

A check is **independent** only if it can fail in a way the thing that made the claim cannot. A **consistency** check reads the same source in the same way again. It catches bugs in copying or code, but not a wrong source. Each check says which it is.

| Claim kind | Made by | Evidence form | Check | Kind of check |
|---|---|---|---|---|
| **live** (Day 2) | S6, from the Day 2 id set | the posting id equals a decoded top-level `id` in the Day 2 body (named by its hash) | exact equality on decoded ids, never a text search (`40123456` must not match `4012345`) | **consistency**: same list, same day. It cannot catch a list that still shows a closed job. |
| **gone** (in memory, not live on Day 2) | S4, from the memory and the Day 2 id set | the id is absent from the full decoded Day 2 id set of a usable board; the set's size and body hash are recorded | absence in the complete id set | **consistency**, same source |
| **new** | S6, from the diff | the id is absent from the full decoded Day 1 id set (size and body hash recorded) and present on Day 2 | recomputed from the **two raw bodies**, not from memory or the diff | **independent of the memory**: it catches a memory or diff bug, but not a source error |
| **location / remote** | S6, from one field | the decoded value at a named path (e.g. `jobs[i].location.name`, Lever `workplaceType`, Ashby `isRemote` and `workplaceType`) | lookup of the named path in the body. Where a board has **two** fields for remote status, both are read, and if they disagree the claim is **cannot tell** | lookup against the source. The two-field comparison is **independent of the field S6 used** |
| **sponsorship / authorization** | S6, from a pattern in the posting text | a verbatim quote from the posting text; or, for "not stated", the fields searched, the pattern and the body hash | the quote is found in the posting text recomputed from the body | lookup against the source (not a model reading itself) |
| **pay** | S6, from a pattern in the posting text | a verbatim quote containing the amount(s); or "not stated" with the fields searched | the quote is found, and the amounts in the claim equal the amounts in the quote | lookup against the source |
| **Worker B's verdict** | Claude | the saved raw reply | the JS1 validator (format only) | **not** a check of correctness. Claude reading the same text twice is not two opinions. |
| **summary numbers** | S10 | trace, diff, `checks.json`, notes, memory history, replies | S11, separate code, recomputes each number | **independent of the summary writer** |

**Planted errors, named now:**

| # | Where | The planted error | Expected result |
|---|---|---|---|
| **X7** | the summary | a copy `summary-planted.md` in which **the Day-2 count of new Anthropic postings is replaced by the true count + 57** (the "42 in the trace, 99 in the claim" case) | S11 **refuses** it and names that number. If S11 accepts it, the run stops: the checker is broken. |
| **X7b** | one claim | a copy of one shortlisted job's **pay** claim with its upper amount changed by +$10,000 | S7 marks it **not supported**. If it is marked supported, the run stops. |

## 6. Versioned writes (memory and notes)

The memory (`state/memory.json`) and the notes (`state/notes.json`) use the **same writer**.
- **Every write names the version it read.** If the file's version is still that version, the write is stored as version + 1, and a copy goes to the history.
- **If the version has moved (a stale write):** the write is **refused**, never stored over the newer version, and **never resent unchanged**. The writer re-reads the newer version, **merges** its own change into it, and writes once more, naming the newer version:
  - memory: the union of seen ids; a board's live set is replaced only by that board's own usable observation; facts written by others are kept;
  - notes: appended, never replacing another worker's note.
- **If that second write is also stale:** stop, and report both versions.
- **Every fact and every note carries `source`:** the run id, the board, the body hash and, for a note, the worker. Day 1 facts are labeled `historical: JS2 live run 2026-11-10T215306Z`. Day 2 facts are labeled `live: JS4 run <run-id>`.

## 7. Budgets, and who can change them

| Budget | Limit | Covers | Source |
|---|---:|---|---|
| Boards | 5 | S2 | JS2 (P1) |
| HTTP requests | 8 | S2 | JS2 (P1) |
| HTTP seconds | 120 | **S2 only** | JS2 (P1, P5) |
| Seconds per HTTP request | 30, or the seconds left | S2 | JS2 (P1) |
| Bytes per response | 20,000,000 | S2 | JS2 (P1) |
| Claude calls | **60** | S9 | P5 |
| Claude time | **15 minutes** | S9 | P5 |

- A rejected Claude reply is **not** re-asked: one call per job.
- The other steps are local computation, with no network, and have no time budget.
- **Who can change a budget:** only me, by a dated entry under **Changes**. No flag can raise a budget; flags may only lower one.

## 8. Stop conditions and refusal paths: one row per edge

| Edge or event | Condition, testable by a stranger | If it fails, the agent… | …and reports |
|---|---|---|---|
| **S1 →** S4, S7 | each Day 1 body hash equals JS2's record (`ff2a4167…`, `68278bad…`, `ac2e3421…`), and the posting counts are 677, 304, 33 | **stops** before any network request | "Day 1 is not the data JS2 recorded: <file>, <expected>, <found>" |
| **S2 →** S3, S7, S11 | for each board the trace calls `ok`, the stored body hashes to the trace's `raw_sha256`; the exit is `finished` or `incomplete` | hash mismatch: **stops** (the evidence is corrupt). `error` or `budget_exhausted`: **stops**. | the board, the two hashes, or the exit and its reason |
| S2: one board 404 / error / bad JSON | the trace's status for that board | goes on; the board is **not usable** | "<board>: not checked (<reason>)", never "no postings" |
| S2: a board with **zero** postings | posting count 0 | goes on; the board is **not usable**; its memory is **not** changed | "<board>: empty, cannot tell; memory unchanged" |
| **S3 →** S4 | for each usable board, the parser's posting count equals the checker's posting count (section 2) | goes on **without that board**: it is excluded from S4 and S5 | "<board>: count mismatch <parser> vs <checker>, excluded" |
| **S4 →** S5, S6 | for each **included** board: new + still-there = Day 2 unique ids, and gone + still-there = Day 1 unique ids; every excluded board is listed with a reason | **stops** before S5, because the memory would be wrong | the board and the four numbers |
| **S5 →** S10, S11 | the final version = the version last read + 1; the history holds every version in between; every fact has a non-empty `source` naming a run and a body hash | **stops** | the versions, or the facts without a source |
| S5: stale write | section 6 | merges and writes once more; if stale again, **stops** | "stale write: read v<a>, found v<b>; merged and wrote v<b+1>", or "stale twice: stopped" |
| **S6 →** S7 | every claim's source pointer resolves to a posting in a body with the named hash | that claim is marked **unresolvable** and is not checked | the claim and its pointer |
| **S3 →** S8, S9 | every shortlisted id has its posting text, and the text's SHA-256 equals the one in `shortlist.json` | that job is **not scored** by either worker | "<id>: text missing or changed, not scored" |
| **S7 →** S10, S11 | every claim has a verdict, and every "supported" verdict has evidence of the form section 5 requires | **stops** before S10 | the claims without a verdict or evidence |
| S7: planted claim X7b | it is marked **not supported** | if marked supported: **stops** (the check is broken) | the claim, both values, the verdict |
| **S8, S9 →** S10, S11 | every shortlisted id has exactly one Worker A note, and either one Worker B note or a recorded status; the notes version rose by exactly the number of accepted writes | the summary is **refused** in S11 | the ids missing a note or status, or the version numbers |
| S9: Claude budget used up | 60 calls made, or 15 minutes passed | stops S9; every job left gets `not run: budget` | how many were scored, and how many not run |
| S9: a reply fails the JS1 validator | the validator's verdict | records `rejected` and does not re-ask | the raw reply |
| **S10 → S11** | every number in `summary.md` equals S11's recomputation | the summary is **refused** | each number, as written and as recomputed |
| S11: planted summary X7 | S11 refuses `summary-planted.md` | if accepted: **stops** (the checker is broken) | the planted number and the true one |
| Text in a posting that looks like an instruction | nothing in the agent executes text from postings or notes | stored as data, as a JSON string; given to Claude only between markers, and its reply must pass the validator | — |

## 9. Review

**The first reviewer:**
- Claude, model `claude-opus-5-5` (its usage record also lists `claude-haiku-4-5-20251001`).
- A fresh `claude -p` session with no tools, no settings and an empty folder, started 2026-12-06 22:23:27 UTC.
- It was given only the plan draft v1 and the assignment's requirements for a plan.
- Files: the prompt [review/review-prompt.txt](review/review-prompt.txt), the raw reply [review/review-raw.json](review/review-raw.json), and the review as text [review/review-claude-2026-12-06.md](review/review-claude-2026-12-06.md).

It made **10 criticisms**. Claude Code checked the factual ones against the data and code. **I accepted all 10.** How each was addressed: [review/RESPONSE.md](review/RESPONSE.md).

**The counterexample that changed the plan (criticism #2, P6):**
- Draft v1 had a safety rule: if a board answers with **zero postings** on Day 2, mark it suspect and **do not** record its postings as gone. An empty answer can be an outage, not 33 closed jobs.
- Draft v1 also had a count rule on the S4 edge: for every board, **gone + still-there = the Day 1 count**.
- Take Linear (Ashby), with 33 postings on Day 1. If it answers `ok` with an empty list on Day 2, the safety rule correctly records gone = 0 and still-there = 0. The count rule then demands 0 + 0 = 33, and fails.
- **The plan's own correct behavior broke its own check.** The same happens for a board that answers 404, which has no Day 2 count at all.
- Draft v1 also gave no action for some failed edges, so nobody could tell whether to stop, refuse or go on.
- **The change:**
  - the count rule now applies only to boards **usable on both days**;
  - excluded boards are listed with their reason (S4);
  - every edge now has its own row in section 8, saying what happens and what is reported.

## Changes

- **2026-12-06, v1 → v2, after the first review (decided by me):** all 10 criticisms accepted. P5 and P6 added.
  - section 2 is new (definitions: body hash, decoded values, posting text, counts, unique ids, usable board);
  - S6 now also outputs `shortlist.json`;
  - S11 is new: separate code checks the summary;
  - edges S3 → S8, S9 and S2/S4/S5/S7/S8/S9 → S11 are added;
  - section 5 gives every claim kind its own evidence form, and says whether each check is independent or a consistency check;
  - the planted errors X7 and X7b are named;
  - section 6 gives one versioned writer for memory and notes, with a merge rule;
  - section 7 states what each budget covers;
  - section 8 has one row per edge;
  - "deterministic notes" is corrected to "fixed order; Worker B content reproducible only from the saved replies".

  The first draft is unchanged in `bc79d54d` and in `review/PLAN-draft-v1.md`.
