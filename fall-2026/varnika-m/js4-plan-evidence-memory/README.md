# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

Varnika M · INFO 7375, Fall 2026

My JS2 agent fetches three job boards, and my JS3 filter decides what reaches me. JS4 adds:
- **a plan written and reviewed before the run** ([PLAN.md](PLAN.md), v5, approved before any JS4 code existed);
- **evidence for every claim**, checked by separate code, including planted errors ([EVIDENCE.md](EVIDENCE.md));
- **a versioned memory** across two real days, 26 days apart ([MEMORY.md](MEMORY.md));
- **two workers writing one notes file**, with an honest look at how independent they are, a premortem written first, and failure tests ([WORKERS.md](WORKERS.md)).

Who did what is in [SOURCES.md](SOURCES.md), and my log is in [FRICTIONAL.md](FRICTIONAL.md).

## Language, toolchain, commands

| What | Version | Needed for |
|---|---|---|
| Python, standard library only | 3.9+ (tested on 3.9.6, macOS) | everything |
| Claude Code CLI (`claude`), logged in | tested with 2.1.283 | only S9 (Worker B) and the live T2 call |
| Network | the three allow-listed board hosts | only S2, the live fetch |

From a fresh clone:

```bash
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/varnika-m/js4-plan-evidence-memory

python3 -m unittest tests.test_js4 -v           # offline: copies, Day 1, diff, memory, checks, Worker B budget, whole run on a temp copy
python3 -m unittest tests.test_premortem -v     # offline: T1, T1m, T2 (rewrites premortem/t1*, premortem/t2/stub-*)
python3 -m js4.run preflight                    # offline: the copy check and S1
python3 -m js4.summary_check runs/2026-12-06T230929Z/summary.md           # S11 again: accepted
python3 -m js4.summary_check runs/2026-12-06T230929Z/summary-planted.md   # the planted X7 copy: refused
```

The live commands, which I approved once and do not need to be repeated:

```bash
python3 -m agent.loop --note "..."                 # S2: one live fetch (JS2's loop, copied); writes jobs/
python3 -m js4.run analyze --day2 RUN_ID          # S1, S3-S11; refuses to overwrite runs/RUN_ID/
python3 -m js4.premortem_t2 --live                 # T2 with one real Claude call
```

## What ran (all on 2026-12-06)

| Step | What | Result | Where |
|---|---|---|---|
| Plan | PLAN v1 → review → v2 → v3 → v4 → v5 | approved by me at 18:01 Eastern, before any JS4 code | `7c85088c`; `review/` |
| Copies, S1 | JS2's agent and JS3's filter copied byte for byte; Day 1 checked | 14 copies match; Day 1 677 / 304 / 33 | `7ebf54d4` |
| **S2, live** | one fetch, 23:09:29 UTC, approved by me | exit `incomplete` (missing board 404, as planned); 4 of 8 requests, 3.0 of 120 s | `jobs/runs/2026-12-06T230929Z.*` |
| S4 | the diff, boards usable on both days | Anthropic +152 / −163, Palantir +22 / −24, Linear +1 / −4; missing board excluded | `runs/…/diff.json` |
| S5 | versioned memory | v1 (Day 1, historical) → v2 (Day 2, live) | `state/memory.json`, `state/history/` |
| S6–S7 | 45 shortlisted jobs, 225 claims, checked by separate code | all 225 supported; planted X7b caught (real data and fixture) | `runs/…/claims.json`, `checks.json` |
| S8–S9 | Worker A (filter) and Worker B (Claude, 45 calls, 75.6 s, $1.88) | A keeps 45; B: 22 MATCH, 23 NOT_MATCH | `state/notes.json`, `runs/…/claude/` |
| S10–S11 | summary, recomputed by separate code | **accepted** (58 numbers); planted X7 (152 → 209) **refused** | `runs/…/summary.md`, `summary-check.json`, `summary-planted-check.json` |
| Premortem | my prediction (committed 23:24:47 UTC), then T1, T1m, T2 | stale writes refused and merged; the broken writer loses a note and makes a gone id live; T2: no "approved" written (one real Claude call, MATCH, reason says the instruction was ignored) | `premortem/`, WORKERS.md |
| Tests | `tests.test_js4`, `tests.test_premortem` | 19 OK (before the main run); 6 OK (after the premortem) | `tests/`, `premortem/t1/test-output.txt` |

## What is in this folder

| Path | What it is |
|---|---|
| `PLAN.md`, `review/` | the plan (v5), every earlier version, the first review verbatim, and my response |
| `agent/`, `js3/`, `prompts/`, `config/`, `persona/` | byte-identical copies from JS2 and JS3 (hashes in `js4/common.py`) |
| `js4/` | JS4's own code: `days.py` (S1, S3), `diffmem.py` (S4, S5), `store.py` (the versioned writer), `claims.py` (S6), `checker.py` (S7), `workers.py` (S8, S9), `summary.py` (S10), `summary_check.py` (S11), `pipeline.py`, `run.py`, `premortem_t2.py` |
| `data/day1/` | the three Day 1 bodies (JS2's Nov 10 live run) |
| `jobs/` | the live Day 2 run, as JS2's loop writes it: raw bodies, record, report, trace, JS2's own state (unused by JS4) |
| `runs/2026-12-06T230929Z/` | the main run: diff, shortlist, claims, checks, Claude replies, the S9 clock, summary, both S11 verdicts, every edge, the run log |
| `state/` | the shared memory and notes, every version, and the writers' logs |
| `premortem/` | my prediction and the failure-test evidence |
| `tests/` | the offline tests and the constructed X7b fixture |

Left out: caches, credentials (there are none), my real résumé, and the Claude Code conversation transcript of my own work, which stays on my machine.

## Sign-off — Job-Search Agent 4

*Drafted by Claude Code from the record; the stale-write bullet is in my wording. I read it and signed it as it stands.*

**Checked**
- The copies are JS2's and JS3's code, byte for byte: `check_copies` before every run, and `test_a_changed_copy_stops_before_any_request`.
- Day 1 is what JS2 recorded: `test_day1_is_the_data_js2_recorded`, `test_one_changed_byte_in_day1_stops`.
- The diff handles the counterexample: `test_an_empty_or_missing_board_is_excluded_not_counted_as_gone`; the missing board in the real run.
- Every claim was checked by separate code, labeled by kind; both planted errors were caught (EVIDENCE.md).
- Every summary number was recomputed by separate code (S11), and a planted wrong number was refused.
- Worker B stayed within its budget: `test_the_sixty_call_limit_stops_and_the_rest_are_not_run`, `test_the_fifteen_minute_clock_stops_s9`; the real S9 clock record.
- The tested stale-write interleavings are refused and merged without losing the tested updates: T1 (notes) and T1m (memory), with a labeled broken writer for comparison, after my premortem.
- Text in a posting is data: T2, with one real Claude reply and two stub replies.

**How**
- By recomputation: S7 and S11 rebuild numbers from the raw bodies; S11 runs again with `python3 -m js4.summary_check`.
- With Claude's help: Claude Code wrote all code and tests after the plan was approved, ran the live fetch after my "go", and drafted the documents.
- By me: the plan decisions, my plan reviews, the approvals, re-running the #8 count, the premortem, the "What I learned" lines, and the independence sentence.

**Not checked**
1. Whether any shortlisted job is actually open: "live" means only "in today's list" (P2).
2. Whether Claude's 45 opinions are right; each was asked once.
3. Anything independent of the employers: every check reads the employer's own data.
4. The rejected postings: Worker B saw only Worker A's 45 keeps.
5. Real concurrency: T1 and T1m force one interleaving; they say nothing about timing.
6. Whether the injected text changed Claude's verdict in T2: the same posting without it was not asked.

**Not claiming**
- That the agent is correct in general, or for another candidate, board or day.
- That two workers agreeing is confirmation.
- That anything was learned or trained.

**Signed or withheld:** Signed, Varnika M, 2026-12-06.

## Driver's seat

*Drafted by Claude Code, except the "why it stays mine" of the independence row, which I wrote.*

| Part | What Claude should do (and did) | What I should do (and did) | Why it stays mine | Evidence |
|---|---|---|---|---|
| The plan | draft it; run a reviewer; check it against my code | decide P1–P6; review it; approve it before any run | a plan nobody approved is not a plan; the run had to follow my decisions | PLAN.md section 10; `7c85088c` |
| The live fetch | say exactly what it will touch, then run it once | say "go" or "wait" | a request to someone else's server is an action in my name | SOURCES.md, network table |
| **Which check counts as independent** | label each check by kind; recompute what can be recomputed | decide which checks I trust as independent, and of what | I have to decide which checks are truly independent because two checks can use the same source or repeat the same mistake. Passing two checks does not automatically mean the result was independently verified. *(my words)* | EVIDENCE.md; WORKERS.md |
| The memory | keep versions, refuse stale writes, label every fact's source | decide what the memory may say about today | a remembered posting is not a live one | MEMORY.md |
| The two workers | score, record, count where they disagree | decide what the disagreement means for Aarav | only my judgment of a posting can say which worker is right | WORKERS.md |
| The premortem | wait for it; run the tests only after it is committed | write the prediction before the failure | a prediction written after the failure is not a prediction | `premortem/PREDICTION.md` |
