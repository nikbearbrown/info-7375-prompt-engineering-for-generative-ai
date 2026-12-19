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

---

# v1.1 — changes after review (2026-11-29, still before any run)

Review: a fresh Claude subagent, verbatim in `review/claude-review-2026-11-29.md`. How I checked each criticism and what I took from it: `REVIEW.md`. Where this section and v1.0 above disagree, **this section wins**. v1.0 is left as written.

## The counterexample that changed the plan

**A board that fails on Day 2 would make the agent remember every one of its postings as gone.** If Affirm returns 503 twice (or 200 with zero jobs, or is skipped by the budget), S3 has no Affirm postings, so v1.0's S4 puts all ~218 remembered Affirm postings in `not_listed`, every v1.0 edge check still passes (`not_listed ⊆ remembered` is true), and S9 writes 218 false "no longer listed" facts. A failed request is not evidence that a posting is gone.

**Change:** S4 computes `new`, `still_listed` and `not_listed` **per board, only for boards whose S2 status is `ok`**. Remembered postings on any other board go in `unobserved` and keep their old facts unchanged. The S4 edge condition (below) checks this, and `tests/test_run.py` will include a test where one board fails.

## Other changes (details and reasons in `REVIEW.md`)

1. **S2 runs the JS3 loop with `seen=None`** and never writes `out/seen.json`. The only "new" in a run is S4's, computed from the versioned memory. (Review #3: the JS3 loop's own `new` count would have said all 400 were new on Day 2.)
2. **`observed_at` is when the source was captured**, not when the agent ran. Day 1 facts get `2026-11-23T18:54:25Z` (the seed run's id) and `seeded: true`. Day 2 reports the gap between the two observations. (Review #4.)
3. **Liveness URLs are built from the uid** (`/v1/boards/{board}/jobs/{id}`, `/v0/postings/{board}/{id}`), never from the stored public URL, which is on hosts outside the allow-list. `200` with a matching id → `live`; `404` → `gone`; anything else → `unknown`, never `gone`. A posting not in today's list whose page returns 200 is recorded with both facts (`listed: false`, `live: true`) and reported as a conflict, not resolved silently. (Review #5.)
4. **Permissions fixed:** S3, S4, S8 get `write-out`. The policy change that lets the agent write `state/` and `notes/` is a code change made and tested before any run (`agent/policy.py`), not a run step. On Day 1, S5 writes `liveness.jsonl` with `{"skipped": "seeded"}` and zero rows, so S7–S9 always get a liveness input. (Review #6.)
5. **S5 has its own time budget** (`max_liveness_seconds`) and a 5 s per-request timeout, and the new keys go into `budget.json` before the run. (Review #7.)
6. **Stale write on memory (S9): exit `stale-write`. No retry.** A new run starts again from S1. **Stale write on the notes file (S6) is different:** each worker owns only its own entries, so a worker whose write is rejected re-reads the newer notes, rebuilds *its own entries* on top of them, and writes once more. That is a new write on a new base, not the same write resent. If the second write is also rejected, the worker stops and reports. (Review #8.)
7. **Facts behind a failed claim are stored with `verified: false`** and the failing check named. They are not dropped, since the observation happened, but they are not presented as checked. (Review #2.)
8. **S3 parses the last 2xx attempt per board.** (Review #10. The JS3 loader already skips non-200 files, and the JS3 loop retries only on 5xx/timeout, so two 200s for one board cannot happen. The rule is now written down.)
9. **Crash and lock recovery:** the store writes the history file first, then atomically renames the current file. If S1 finds `version ≠ history count`, or a lock file is present, it **stops and reports**. It does not repair or delete anything; I resolve it by hand. (Review #11.)
10. **Edges are derived from `plan.json`**, not listed by hand. v1.0's hand list had 17 edges; the derived list has 27. `agent/plan_check.py` found the mismatch independently of the review. (Review #12.)
11. **Budget ownership:** this file controls the budget. Only I pass `--approve`. `max_claude_calls` is a key in `budget.json` and the code enforces it. (Review #13.)

## Steps (v1.1)

Same steps as v1.0, with these inputs and permissions (exactly as in `plan.json` v1.1):

| Step | Needs | Makes | Permissions |
| :--- | :--- | :--- | :--- |
| S0 load | `boards.json`, `budget.json`, persona, `agent/policy.py` | config | read |
| S1 recall | config | base_version, memory | read |
| S2 collect | config | raw, report, trace | GET allow-listed, write-out |
| S3 parse | raw, report | postings | read, write-out |
| S4 diff | memory, postings, report | diff | write-out |
| S5 liveness | memory, diff, config | liveness | GET allow-listed, write-out |
| S6 workers | postings, config | notes | write-notes-cas |
| S7 claims | postings, memory, diff, liveness, notes, report | claims | write-out |
| S8 verify | claims, raw, report, trace, liveness, memory | verdict | read, write-out |
| S9 commit | base_version, memory, postings, diff, liveness, notes, verdict | memory_next | write-state-cas |

`python3 -m agent.plan_check` → 10 steps, 27 edges, acyclic, executable in the listed order.

**Is it executable, beyond acyclic?** `plan_check` shows every input exists before the step that needs it and every permission is granted. Three things it cannot model are handled at run time: (1) budgets: S2 and S5 each have their own request and time limits; (2) the first run: S1 returns an empty v0 without writing; (3) another writer: S9's compare-and-swap.

## Evidence on every edge (v1.1)

Each derived edge carries one or more artifacts. The receiving step checks the artifact's condition before using it (`agent/edges.py`). `edges.py` refuses to start if any derived edge carries an artifact with no condition.

| Artifact | Edges that carry it | Condition |
| :--- | :--- | :--- |
| **config** | S0→S1, S0→S2, S0→S5, S0→S6 | every board URL passes `Policy.check_request`; `budget.json` has all of `max_boards`, `max_requests`, `max_seconds`, `max_liveness_requests`, `max_liveness_seconds`, `liveness_pause_seconds`, `max_claude_calls`; persona has ≥ 1 skill |
| **base_version, memory** | S1→S4, S1→S5, S1→S7, S1→S8, S1→S9 | no lock file present; stored `version` = number of history files; the newest history file's data equals the current file's data; every fact has `source` and `observed_at` |
| **raw, report, trace** | S2→S3, S2→S4, S2→S7, S2→S8 | every board in `boards.json` appears once in `report.json`, status in {ok, failed, flagged, skipped, repeat-skipped}; for each `ok` board, `len(jobs)` counted straight from that board's last 2xx raw body equals the report's `jobs`; the trace's last event is `exit` with the report's status |
| **postings** | S3→S4, S3→S6, S3→S7, S3→S9 | for each `ok` board, the count from `agent/postings.load_run` (a separate parser from the loop's `extract_jobs`) equals the report's `jobs`; uids unique; no posting from a board that is not `ok` |
| **diff** | S4→S5, S4→S7, S4→S9 | for each `ok` board: remembered = still_listed ∪ not_listed (disjoint), today = still_listed ∪ new (disjoint); for every other board: nothing in new or not_listed, and all its remembered uids are in `unobserved` |
| **liveness** | S5→S7, S5→S8, S5→S9 | rows ≤ `max_liveness_requests`; every URL is built from its uid and passes `check_request`; `gone` only with HTTP 404; on Day 1 the file says `skipped: seeded` and has 0 rows |
| **notes** | S6→S7, S6→S9 | exactly one accepted write per worker for this run in the notes history; every note has `worker`, `run_id`, `source`; posting text appears only in fields named `quoted_*` |
| **claims** | S7→S8 | every claim has `kind`, `value` and `evidence: {file, path}`, and the pointer resolves to an existing file and key |
| **verdict** | S8→S9 | one row per claim, each `pass` or `fail`; summary `verified` iff all pass; every fact behind a failed claim is marked `verified: false` before S9 writes |

## Stop conditions and refusals (v1.1 replaces the v1.0 table)

| When | What the agent does | Reported as |
| :--- | :--- | :--- |
| Policy check fails | stop at once; nothing written to `state/` or `notes/` | `exit: error` + the blocked action |
| S2 board budget, request budget or time spent | stop collecting; unreached boards `skipped`; their postings `unobserved` | `exit: budget-exhausted` |
| A board fails or is flagged | continue; that board's postings `unobserved`, never `not_listed` | `exit: incomplete` + board + reason |
| S5 budget spent | stop checking; remaining targets listed as `not checked` | count not checked |
| Liveness timeout / 5xx / id mismatch | `unknown`, never `gone`; not retried | count unknown |
| An edge condition fails | stop at that edge; later steps do not run; memory not written | edge, condition, both numbers |
| S1 finds a lock file or version ≠ history count | stop before S2; nothing repaired | `exit: memory-inconsistent` |
| A claim fails S8 | summary marked **WITHHELD** with the failing claims; facts behind it stored `verified: false`; memory is written | each failing claim, its value, the re-derived value |
| S9 stale write | reject, log in `state/rejections.jsonl`, exit. No retry. | `exit: stale-write`, both versions |
| S6 notes stale write | the worker rebuilds only its own entries on the newer notes and writes once more; second rejection stops it | rejection lines in `notes/rejections.jsonl` |
| Claude call budget spent | the optional Claude summary is skipped | `claude: skipped (budget)` |

## Budgets (v1.1)

| Key in `budget.json` | Value | Notes |
| :--- | :--- | :--- |
| `max_boards` / `max_requests` / `max_seconds` | 5 / 15 / 60 | S2 only, inherited |
| `max_liveness_requests` | 20 | S5 |
| `max_liveness_seconds` | 30 | S5, separate from S2's 60 s |
| `liveness_pause_seconds` | 0.5 | between liveness requests |
| `max_claude_calls` | 1 | the optional Claude summary writer |

Who changes them: I do, by a dated committed edit to this file and then `budget.json`. Only I pass `--approve`. Claude proposes and does not decide.

## Changelog

- **v1.0 (2026-11-29):** first version, before review and before any run.
- **v1.1 (2026-11-29):** after the Claude review (`REVIEW.md`), before any run. The counterexample about failed boards changed S4. Ten other changes are listed above. `plan.json` was regenerated, and edges are now derived. `budget.json` gained four keys: Claude proposed them, and I accept or reject them at sign-off.
- **v1.2 (2026-11-30 UTC, written AFTER the runs: decisions reopened by later findings)**
  1. **Run ids must be unique.** v1.1 did not say this. The first end-to-end test replayed the same seed twice; both runs got id `day1-seeded-…`, and the second would have overwritten the first run's folder. The S6 notes edge check (one accepted write per worker per run) caught it: `worker-A has 2 accepted writes`. Ids now carry the wall-clock time, and a run refuses to start if its folder already exists (`1efc79b`).
  2. **Every replay skips live liveness, not only seeded ones.** v1.1 change 4 skipped S5 only on Day 1. The deliberate stale-write rerun (`rerun-20261130-044342Z-…`) replayed Day 2's board lists, but its S5 made **20 live GETs** I had not planned (allow-listed, within budget, same 20 targets as Day 2). I fixed this after the fact (`6f87cda`); that rerun's liveness rows are still live data from 04:43 UTC.
  3. **The Claude summary test did not run.** Its one budgeted call failed on authentication (`out/run-20261130-044309Z/claude/response.txt`). Following §5, it was skipped, not retried. Rerunning it would need me to reset the call budget.
  4. **Injection finding (PREMORTEM.md results):** posting text is stored as data, but it still influences scores. Not changed in code. Recorded as unresolved.
- **v1.3 (2026-11-30, AFTER the runs and after my own check of `affirm:8017340003`): pay claims list every tier.** Reading that posting by hand, I found that its first `$` range ($130,000–$180,000) applies only to CA/WA/NY/NJ/CT, and that a second range ($115,000–$165,000) covers all other US states. The v1.2 rule claimed only the first range, and `check_pay` passed it because the quote was real. Checking the saved Day 2 data showed this was not one posting: **12 of the 16 shortlisted postings** list 2 (Affirm) or 3 (Robinhood zone) ranges. Change: `claims.extract_pay_tiers` claims every range with the label that names it, and `verify.check_pay_tiers` counts the `$` ranges in the raw text with its own regex, so a claim must account for all of them, each under the nearest label before it. Tests first: `a333a03`, then the code in `40fbc73`. The committed Day 1/Day 2 outputs are **not** re-run or edited. `python3 -m agent.paytiers out/run-20261130-044309Z` rebuilds the pay claims from that run's saved files into `v1.3-pay-tiers/` (v1.2: 12/16 fail the tier check; v1.3: 0/16), and `agent.verify --strict-pay` shows the original Day 2 summary would have been WITHHELD (111/123).
