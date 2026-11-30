# PLAN.md — Job-Search Agent 4 run plan

**Version:** v1.0 · **Written:** 2026-11-29, before any JS4 code ran and before any JS4 network request.
**Drafted by:** Claude (Opus 5.5, Claude Code desktop) from my JS3 code and the assignment text; to be reviewed (see `REVIEW.md`) and then accepted, changed or rejected by me.
**Rule for later edits:** this v1.0 text is not rewritten. Changes go in the changelog at the bottom as new versions, with the date and the finding that caused them.

Persona: Sam Rivera (fictional, `examples/persona.example.json`). The agent never applies, emails, messages or logs in.

## 1. What one run is

A run watches three public job boards (Robinhood and Affirm on Greenhouse, Wealthfront on Lever), compares what they list today with what the agent remembers, checks the claims it would rely on against the source, and writes a new version of its memory. Two runs are planned:

- **Day 1 (seeded):** a replay of the responses saved on Nov 23, 2026 (`seed/run-20261123-185425Z`, copied from JS3). No network. Labeled *seeded* everywhere it appears.
- **Day 2 (live):** a live run on Nov 29 or 30, 2026 against the same three boards.

## 2. Steps

| Step | What it does | Inputs | Outputs | Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **S0 load** | Read config and persona | `boards.json`, `budget.json`, `examples/persona.example.json` | config in memory | read project folder |
| **S1 recall** | Read the current memory and remember its version number | `state/seen.json` (or an empty v0 if absent) | `base_version`, remembered postings | read `state/` |
| **S2 collect** | GET each board list once (JS3 loop: 1 retry on 5xx/timeout, no retry on 4xx) | boards, budget | `out/<run>/raw/*.json`, `report.json`, `trace.jsonl` | GET, allow-listed hosts only (`boards-api.greenhouse.io`, `api.lever.co`); write `out/` |
| **S3 parse** | Turn raw responses into one list of postings | S2 raw files | `out/<run>/postings.jsonl` | read `out/` |
| **S4 diff** | Compare today's list with remembered postings | S1 memory, S3 postings | `diff.json`: `new`, `still_listed`, `not_listed` | none (pure) |
| **S5 liveness** | GET each posting's own API page for a bounded set: remembered shortlist postings first, then a sample of `not_listed` | S1 memory, S4 diff, budget | `liveness.jsonl` (uid, URL, HTTP status, time) | GET, same allow-list; separate liveness budget |
| **S6 workers** | Worker A (JS3 rules v1.2) and worker B (title + location only) score today's postings and write to one shared notes file | S3 postings, persona | `notes/notes.json` (versioned) | write `notes/` through compare-and-swap only |
| **S7 claims** | Build the summary: run counts and, per shortlisted posting, claims about live / new / location / remote / sponsorship / pay, each with an evidence pointer | S2–S6 outputs | `claims.json`, `summary.md` | write `out/` |
| **S8 verify** | Re-derive every claim from the raw files and trace (not from S7's code path) | `claims.json`, raw files, trace, liveness | `verify.json`; summary marked `verified` or `withheld` | read `out/` |
| **S9 commit memory** | Write memory version `base_version + 1` with every fact labeled by source; rejected if the stored version is no longer `base_version` | S1 `base_version`, S4, S5, S6 | `state/seen.json`, `state/history/v000N.json`, or a line in `state/rejections.jsonl` | write `state/` through compare-and-swap only |

## 3. Dependencies

```
S0 ──► S1 ──────────────┐
 │                      ▼
 └──► S2 ──► S3 ──► S4 ──► S5 ──┐
                    │           ▼
                    └──► S6 ──► S7 ──► S8 ──► S9
```

Edges: S0→S1, S0→S2, S2→S3, S1→S4, S3→S4, S4→S5, S1→S5, S3→S6, S0→S6, S4→S7, S5→S7, S6→S7, S7→S8, S8→S9, S1→S9, S4→S9, S5→S9.

**Acyclic:** every edge goes from a lower step number to a higher one, so a topological order exists (S0…S9). `agent/plan_check.py` will check this from `plan.json` instead of trusting my reading.

**Is this order actually executable?** Acyclic only says *some* order exists. It is runnable only if, at each step, (a) every input is produced by an earlier step or already on disk, (b) the step's permission is granted, and (c) the budget it needs has not been spent. Known risks:

1. S1 on the very first run: `state/seen.json` does not exist. Rule: S1 creates an in-memory empty v0; nothing is written until S9.
2. S5 needs liveness budget left after S2. S2 and S5 have separate request budgets so S2's retries cannot starve S5.
3. S9 compares against the version read in S1, which can be many seconds old. If another writer (the other worker, a second run) wrote in between, S9 must fail, not overwrite.
4. Day 1 is a replay: S5 cannot reach Nov 23 pages, so S5 is skipped on Day 1 and every Day 1 posting is labeled `listed` (seen in a board list), never `live`.

`plan_check.py` will check (a) and (b) from `plan.json`; (c) is checked while running.

## 4. Evidence on the edges

Each condition is checked in code (`agent/edges.py`) between steps. A failed condition stops the run at that edge (see section 5).

| Edge | Condition a stranger could test |
| :--- | :--- |
| S0→S2 | every board URL in `boards.json` passes `Policy.check_request` (GET, https, allow-listed host, no port/credentials) |
| S2→S3 | every board in `boards.json` appears exactly once in `report.json` with status `ok` or `failed`; the number of raw files equals the number of `request` events in `trace.jsonl` |
| S3→S4 | for each `ok` board, the number of parsed postings equals that board's `jobs` count in `report.json`; every `uid` (`board:id`) is unique |
| S1→S4 | memory file's `version` equals the number of files in `state/history/` (0 on first run) |
| S4→S5 / S4→S9 | `new ∪ still_listed` equals today's uids; `new ∩ remembered = ∅`; `not_listed ⊆ remembered` |
| S5→S7 | every liveness row has a URL on an allow-listed host and either an HTTP status or `timeout`; liveness requests ≤ liveness budget |
| S6→S7 | notes version after S6 equals notes version before S6 + number of accepted worker writes; every note has a `worker` and a `source` |
| S7→S8 | every claim has `kind`, `value` and an `evidence` pointer naming a file in this run's folder |
| S8→S9 | `verify.json` has one row per claim, each `pass` or `fail`; the summary is `verified` only if all rows pass |
| S1→S9 | stored memory version at write time equals `base_version` from S1 |

## 5. Stop conditions and refusal paths

| When | What the agent does | What it reports |
| :--- | :--- | :--- |
| A policy check fails (host, method, write outside `out/`, `state/`, `notes/`) | stops the run at once, writes nothing to `state/` | `exit: error`, the blocked action |
| Request budget or time budget spent | stops collecting; boards not reached are `skipped` | `exit: budget-exhausted`, which boards were not reached |
| A board fails (4xx, 5xx twice, not JSON, wrong shape) | continues with other boards | `exit: incomplete`, board and reason |
| An edge condition fails | stops at that edge; later steps do not run; memory is not written | the edge, the condition, the numbers on both sides |
| S8 finds any claim that fails | **declines to publish the summary**: `summary.md` is marked `WITHHELD`, the failing claims are listed; memory is still written (the failure is about the summary, not about what was seen) | each failing claim with its value and the re-derived value |
| S9 stale write (stored version ≠ `base_version`) | rejects the write, logs it in `state/rejections.jsonl` | `exit: stale-write`, both version numbers |
| A liveness GET times out or returns 5xx | records `unknown`, never `gone` | count of `unknown` |

**A failed check is not an identical retry.** The only automatic retry is the one-time HTTP retry inherited from JS2/JS3 (a transport failure, not a check). After a stale write the agent does not resend the same write: it re-reads memory, recomputes S4 on the new base, and writes again only if the recomputed diff is still consistent. After a failed claim it does not regenerate the summary hoping for a pass.

## 6. Budgets and who can change them

| Budget | Value | Where |
| :--- | :--- | :--- |
| boards per run | 5 | `budget.json` (inherited from JS2) |
| board-list requests per run | 15 | `budget.json` |
| seconds per run | 60 | `budget.json` |
| liveness requests per run | 20 | `budget.json` (new key `max_liveness_requests`) |
| pause between liveness requests | 0.5 s | `budget.json` (new key) |
| Claude calls per run | 1 (optional summary-writer test in S7) | this plan |

Only I change a budget, by a dated, committed edit to this file first and then to `budget.json`. The agent reads `budget.json` and can write it only with `--approve` (inherited protected-file rule). Claude may propose a budget change; it does not make one.

## 7. Memory and the revision rule (summary; details in `MEMORY.md` once built)

- One JSON file with an integer `version`. Each accepted write increments it and keeps an immutable copy in `state/history/`.
- A writer must say which version it read. If the stored version differs, the write is rejected and logged (compare-and-swap under a lock file).
- Every remembered fact carries `source` (which file or request) and `observed_at`. `listed` (seen in a board list) and `live` (the posting's own page returned 200) are different facts.

## 8. Two workers and the premortem

Worker A uses my JS3 rules (v1.2); worker B uses title and location only. They write to one notes file. They are **not** independent opinions: same author, same posting text, overlapping rules. I will measure how often they make the same mistake on my 45 dev labels instead of asserting independence.

**Premortem (written now, before the failure is triggered):** I predict the shared notes will fail by a **lost update**: worker A and worker B both read notes version N, A writes N+1, then B writes its copy built on N and erases A's notes. I will trigger this on purpose by interleaving the two workers (A read, B read, A write, B write), once with the compare-and-swap rule and once with it switched off in a test-only path, and show what happened in each case.

Posting text that reaches the notes file (titles, quotes) is stored as a string field and is never parsed or followed. A planted posting whose title contains instructions will be used to show this.

## 9. What this plan does not cover

Boards other than these three; whether the rules find good jobs (JS3's job); any login, application or message (never).

## Changelog

- **v1.0 (2026-11-29):** first version, before review and before any run.
