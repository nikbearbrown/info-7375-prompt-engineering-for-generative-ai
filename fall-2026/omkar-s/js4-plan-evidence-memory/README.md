# Job-Search Agent 4: The Plan, the Evidence, and the Memory

**Omkar Salian (omkar-s) · INFO 7375 Fall 2026 · Chapters 10–12**

My JS3 agent filters and scores postings, and offers its work as a tool. JS4 makes it:
- **plan before it acts:** `PLAN.md`, reviewed and revised before any run;
- **check what it claims:** `EVIDENCE.md`, six claim checks and a canary;
- **remember across days without fooling itself:** `MEMORY.md`, a versioned shared memory with provenance on every fact.

Two watchers, as two OS processes, write that one memory (`WORKERS.md`). The failures I predicted for it were triggered on purpose (`PREMORTEM.md` → `PREMORTEM-RESULTS.md`).

> **Status (2026-12-06).** Claude Code built, ran and documented everything here on 2026-11-28, in the order shown in `evidence/TIMELINE.md`. **Omkar's parts are done:** his own test run (2026-11-28), day 3 (LIVE), his blind hand check, his check of the review (PLAN.md §10), the plan approval (§11, 2026-11-29 23:41 EST, after the runs), the sign-off, the driver's-seat "why" column, FRICTIONAL Part 1, the day-4 comparison (`evidence/PREDICTIONS-day4-omkar.md`) and card 5 (`evidence/CARD5-omkar.md`). Every such passage is marked **[Omkar]** or sits in a column or section that is his. Committed and pushed to `main` on 2026-12-06, when Omkar said "push".

**Who "I" is.** In every document here, "I" and "my" mean **Claude Code**, the author, unless a passage is marked **[Omkar]**.

**Started from:**
- **My JS3** (`../js3-filter-tool-score/`):
  - `js3/` (scorer, textutil, and the JS2 network/policy code under `js3/js2/`), `filter/filter-v1.6.json`, `persona/` and `config/sources.json` are **byte-identical copies** (checked with `cmp`, `evidence/TIMELINE.md`).
  - JS3's saved 2026-11-17 board responses are the **seed** for day 1.
- **The Reallocation Engine:** only its *idea* of a liveness check. No code was copied. JS4's per-posting lookup is new.
- **Lectern:** not used.

Details: `SOURCES.md`.

## Toolchain

| | |
|---|---|
| Language | **Python 3**, standard library only. No `pip install`. Ran on **3.14.2** (python.org build, macOS); written for 3.10 or later |
| Claude at run time | Claude Code CLI **2.1.292** (`claude -p`, signed in), model **claude-sonnet-5-5**, one fresh session per call, no tools, no settings, no session persistence. Used only for the posting summaries (S7), the run narrative (S10) and a 1-call probe (S1). Every reply is saved with its date. 43 calls on 2026-11-28 and 2026-12-06 (33 + 10 on day 4), $0.86 in total |
| Network | HTTPS GET to `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co` only (the JS2 allow-list, unchanged). No login, no keys, no POST. The agent never applies, emails, messages or logs in |
| OS | macOS 15 (Darwin 24.6) |
| Built with | Claude Code (model claude-opus-5-5) in one session on 2026-11-28; see `SOURCES.md` |

## Commands

From a fresh clone, starting at the repository root:

```bash
cd fall-2026/omkar-s/js4-plan-evidence-memory
```

**Offline: tests, planted wrong versions, plan check, and the saved evidence**
```bash
python3 -m unittest discover -s tests -t . -v      # 63 tests, ~55 s, no network, no Claude
python3 tests/run_mutants.py                        # 13 planted wrong versions; a control must pass, each mutant must be KILLED (~12 min)
python3 -m js4.plan check                           # acyclic AND executable? prints the order and the worst-case budget
python3 -m js4.verify                               # re-checks the saved evidence from files: 33 checks, incl. 11 numbers the docs state
```

**The memory: read-only views** (`recheck` is the exception: it writes `runs/<run>/recheck-<version>.md`)
```bash
python3 -m js4.memory show                          # versions v1..v4, who wrote each, status counts
python3 -m js4.memory log                           # every write attempt, including the 2 stale writes rejected
python3 -m js4.memory proposals                     # the rejected writes and what happened to them
python3 -m js4.memory diff 2 4                      # the two-day diff
python3 -m js4.memory record greenhouse:toast:8334794 2 --at 2026-11-28T17:01:15Z   # "fresh is not true": memory v2, as day 2's report time would show it
python3 -m js4.memory record greenhouse:toast:8334794      # ...and as day 2's lookup left it
python3 -m js4.recheck runs/2026-11-28T16-56-52Z-day1-seeded   # re-run the current checks on day 1's saved Claude replies (writes recheck-v4.md)
```

**A run** (writes `state/` and a new `runs/<run>/`)
```bash
python3 -m js4.run --mode seeded --seed seed/2026-11-17T06-16-31Z --label day1-seeded
python3 -m js4.run --mode live --label day2-live            # network; add --no-claude to skip Claude
python3 -m js4.premortem                                     # P1-P4 on COPIES of state/; one Claude call (--no-claude to skip)
```

**Everything, on a fresh copy** (the real folder is not written)
```bash
bash evidence/test-runs/END-TO-END.sh        # add --fast to skip mutants, --claude to let the live day call Claude
```

**Exit codes of `js4.run`:**
- `0` complete
- `2` halted (with a refusal record)
- `3` incomplete or deferred: a board suspect, lookups over the cap. This was the normal outcome on both days.
- `5` a proposal needs Omkar's review

## Where each required part is

| The assignment asks for | Here |
|---|---|
| PLAN.md written before the run, reviewed, with steps, inputs/outputs/permissions, an acyclic and executable order, evidence on the edges, stop and refusal paths, budgets and their owner, and a counterexample that changed the plan | `PLAN.md` (v1). v0 is frozen in `evidence/PLAN-v0-frozen.md`. The review is in `review/REVIEW-v0-claude.md` (verbatim) and `review/VERIFY-v0.md` (each criticism checked). Order and hashes: `evidence/TIMELINE.md`. The executable check is `js4/plan.py`. The counterexample is §10, and test `test_plan_counterexample_empty_board`. **Later findings reopened earlier decisions 9 times: PLAN §9** |
| The tool evidence matrix, ≥3 checks run, one catching a planted error | `EVIDENCE.md` §1–§2. All 6 checks ran on real data (both days). The planted "42 → 99" error was run on both days' real narratives (`runs/*/c6-planted.json`), plus a canary in every run |
| Memory: versioned, a stale write rejected, a two-day diff, "fresh is not true", sources labelled | `MEMORY.md`; `state/` (`versions/`, `writes.jsonl`, `proposals/`); `evidence/outputs/memory-*.txt` |
| Two workers, one notes file, independence, a premortem predicted then triggered, injection as data | `WORKERS.md`; `PREMORTEM.md` (frozen before the trigger) → `PREMORTEM-RESULTS.md`; `runs/premortem-2026-11-28T17-04-52Z/results.json` |
| Sign-off and driver's seat | below |
| SOURCES.md, FRICTIONAL.md | here, in this folder |

## What ran

All on **2026-11-28**, by **Claude Code**, from this folder. Times are UTC, from `date -u` or file mtimes (`evidence/TIMELINE.md` has every row).
- **SEEDED** means the agent ran on 2026-11-28 against board responses saved on 2026-11-17.
- **LIVE** means the boards and Claude were really called that day.
- **CONSTRUCTED** marks a made-up transport or fixture.

| UTC | What | Result | Evidence |
|---|---|---|---|
| 16:37:43 | PLAN.md **v0** written and frozen. **No code in the folder** | — | `evidence/PLAN-v0-frozen.md`; TIMELINE row 1 lists the files present |
| 16:38–16:41 | **Review** of v0 by a fresh Claude subagent (read-only) | 10 criticisms and a counterexample (empty Datadog → 382 "gone") | `review/REVIEW-v0-claude.md` |
| 16:41–16:42 | Each criticism checked against the code and data | 10/10 confirmed. One suggested fix rejected (automatic retry of a stale write) | `review/VERIFY-v0.md` |
| 16:44:20 | PLAN.md **v1** frozen. Still no run | — | `evidence/PLAN-v1-frozen.md` |
| 16:50:20 | **PREMORTEM.md** frozen, before any run or trigger | — | `evidence/PREMORTEM-frozen.md` |
| 16:50–16:53 | Smoke runs on a throwaway copy (not this folder) | found 2 bugs: posting records never written; first look counted as "new" | FRICTIONAL |
| ~16:53–16:56 | Tests written: 48 | they found 2 more bugs (the halt path crashed; plan check crashed on an unknown ATS) | FRICTIONAL |
| **16:56:52** | **Day 1, SEEDED** (2026-11-17 bytes), live Claude | 1,142 postings, 7 kept, memory **v0 → v2**. G's write rejected as stale, then rebased. Canary caught; C6 verified; planted C6 copy caught | `runs/2026-11-28T16-56-52Z-day1-seeded/REPORT.md` |
| 16:58–16:59 | Hand reading of day 1 → **checks v1 wrong twice** | checks v2; recheck of day 1: 6/21 verdicts change | PLAN §9; EVIDENCE §4 |
| 16:59:26 | Day 2 LIVE, attempt 1 | **HALTED at S2**: the provenance gate refused memory v2. Cause: the gate did not understand claim groups (a bug in Claude Code's code). Nothing fetched or written | `runs/2026-11-28T16-59-26Z-day2-live/REPORT.md` |
| **17:01:10** | **Day 2, LIVE** | 1,113 postings, 8 kept, **60 lookups: 53 × 404, 7 × 200**, memory **v2 → v4**, G's write rejected as stale, then rebased. **Toast 8334794 → 404, as predicted** | `runs/2026-11-28T17-01-10Z-day2-live/REPORT.md` |
| 17:03 | Hand check of a day-2 pay contradiction → **checks v2 wrong** (C5) | checks v3; recheck of day 2: 1/24 changes | PLAN §9 |
| **17:04:52** | **Premortem triggered** (copies; constructed transports; 1 live Claude call) | P1 naive lost 5/5 of G's records, the CAS design kept 8/8 · P2 0 records changed · P3 data only, `injection_seen: true` · P4 needs_review, the plan refuses a shared board | `PREMORTEM-RESULTS.md` |
| ~17:10 (right after `js4/verify.py` was written, mtime 17:09:48) | `python3 -m js4.verify` | 18/18 PASS | rerun any time; also step 4 of the end-to-end check |
| 17:14:37 | **End-to-end on a fresh copy** (`--fast`) | **9 PASS, 2 FAIL**: the premortem crashed (it looked only for a run *labelled* `day2-live`) | `evidence/test-runs/2026-11-28T17-14-37Z-…` (kept as it failed) |
| 17:15:07 | wrong versions on the code as of 17:04 | control passed, **11/11 KILLED** | `evidence/test-runs/mutants-2026-11-28T17-15-07Z.txt` |
| 17:16:17 | end-to-end again, after the premortem fix | **10 PASS, 1 FAIL**: the privacy step found a copy of the (fictional) persona inside `runs/premortem…/P4-plan/` | `evidence/test-runs/2026-11-28T17-16-17Z-…` |
| 17:18:28 | end-to-end again, after moving that copy to a temp dir | **11 PASS, 0 FAIL** | `evidence/test-runs/2026-11-28T17-18-28Z-…` |
| 17:15–17:20 | **TA-style grading** by a fresh Claude subagent (read-only) | **61/100 as it stands, ~88 with Omkar's parts and the posting**. It found 4 overclaims in the docs, a 4th checker error, an unimplemented expiry rule and a tautological edge check | FRICTIONAL Part 2, 17:20 |
| 17:20–17:30 | Fixes for every finding the author can fix (PLAN §9 rows 5–7) | checks **v4**; 72 h expiry implemented; S5→S6 edge rewritten; `verify` checks doc numbers; blind hand-check sheet; 58 tests | PLAN §9, EVIDENCE §4 |
| **17:23:43** | **Premortem re-run** with the code now in the folder (1 real Claude call) | same outcomes as 17:04:52 on all four; Claude flagged the injection again (2 of 2 trials) | `runs/premortem-2026-11-28T17-23-43Z/` |
| 17:27:20 | Full end-to-end (with mutants) | **12 PASS, 1 FAIL**: the mutant runner's *control* failed in its temp copies (a new test reads `runs/`, which the runner did not copy), and a failed control printed no reason | `evidence/test-runs/2026-11-28T17-27-20Z-…` (kept as it failed) |
| 17:27–17:31 | **Second TA-style grading** (fresh subagent) | **68 now, ~92** with Omkar's parts. It found leftovers: stale numbers (Claude calls 22→23), first-person lines, an S5→S6 check still weaker than claimed, plan output names that don't match the files, and that the run-time planted error was caught only as "undeclared" | FRICTIONAL, 17:31 |
| 17:31–17:36 | Fixes (PLAN §9 row 8) | `diff_consistent()` + test; plant #2 (declared value too) on the real narratives; `verify` 29 checks; "I" = Claude Code note; mutant runner fixed | |
| **17:34:39** | End-to-end on a fresh copy (code as of 17:34, before day 3), with mutants and a live network day (no Claude) | **13 PASS, 0 FAIL**: 59 tests; control passed, **11/11 mutants KILLED** on the final code; `verify`; hand-check build; seeded and live day from scratch; premortem P1–P4; privacy | `evidence/test-runs/2026-11-28T17-34-39Z-END-TO-END-fresh-copy.txt` |
| 18:28–18:52 (13:28–13:52 EST) | **Omkar's own checks**, in his terminal: 59 tests OK; 11/11 mutants KILLED; `js4.verify` 29/29 | as listed | his terminal; his sign-off |
| **18:34:29** | **Day 3, LIVE, run by Omkar** (before he signed PLAN §11; 93 minutes after day 2, same date) | 1,113 postings, **0 changes on any board** (memory v4 → v6, 0 status changes); G's write rejected as stale, then rebased. **Found a gap:** 0 of the 159 unverified postings were looked up again | `runs/2026-11-28T18-34-29Z-day3-live/REPORT.md` |
| ~18:40–18:52 | **Omkar's blind hand check**: 10 of 24 cards, by hand | agrees with the checker (v4) on 7/10. Cards 8–9: **C5 verified a pay range merged from two zones; he disagreed** | `runs/handcheck/RESULTS-checks-v4.md` |
| ~18:53–19:05 | Fixes: **checks v5** (C5 single range; his decision); S6 re-checks unverified postings; mutants M12–M13; 62 tests | PLAN §9 rows 9–10 | |
| **18:58:15** | **Final end-to-end, full** (fresh copy, mutants, live network day, no Claude), on the final code | **12 PASS, 1 FAIL**: tests OK; control passed and **13/13 mutants KILLED**; the one FAIL was the script's own stale expectation ("day 1 recheck: 6 changes"; under checks v5 it is 7) | `evidence/test-runs/2026-11-28T18-58-14Z-END-TO-END-fresh-copy.txt` |
| **19:24:07** | the same, with the expectation fixed and `--fast` (mutants already passed at 18:58) | **12 PASS, 0 FAIL** | `evidence/test-runs/2026-11-28T19-24-06Z-END-TO-END-fresh-copy.txt` |
| 2026-11-28/29 EST, before his approval | **Omkar's check of the review**, in his terminal: `test_plan_counterexample_empty_board` (OK, ~21 s); `js4.memory proposals` (3 stale writes, 3 rebased); he read criticism #1 and redid its arithmetic | his verdicts in PLAN §10 | his terminal; PLAN §10 |
| **2026-11-29 23:41 EST** (2026-11-30 04:41 UTC) | **Omkar approved the plan** (PLAN §11), after days 1–3 had run; then he signed the README sign-off and wrote FRICTIONAL Part 1 | approved | PLAN §11, README sign-off |
| 2026-12-06 08:07:12 UTC | Omkar's day-4 pre-run notes frozen (sha256 in TIMELINE) | 1 prediction: COMPLETE | `evidence/PREDICTIONS-day4-omkar.md` |
| **2026-12-06 08:07:19 UTC** | **Day 4, LIVE** (8 days after day 3; the first run after approval and after the re-check fix), run by Claude Code at Omkar's request | **INCOMPLETE**: 1,053 postings, 116 new, 106 not listed, 48 lookups (41 gone, 7 live), 208 over the cap; HubSpot shrank 141 → 65, marked suspect, 0 of its records changed; G's write stale, rebased as v8; 10 Claude calls | `runs/2026-12-06T08-07-19Z-day4-live/REPORT.md`, MEMORY.md §4 |

## The predictions (PLAN §7, written before the run) against what happened

| # | Prediction | What happened |
|---|---|---|
| 1 | Toast 8334794, listed in memory from the seeded day, returns 404 on day 2 | **Held** (HTTP 404, 2026-11-28 17:01:28). 52 others too, including day 1's top-scoring kept posting |
| 2 | The filter keeps fewer than 15 postings per day | **Held**: 7 and 8 |
| 3 | The second watcher's write is rejected as stale and S9b rebases it | **Held** on both days (MEMORY §3) |
| 4 | At least one Claude claim contradicted by the source check | **Held as written, but misleading.** Of day 2's 6 contradictions, at most 2 are Claude misreadings (Toast 8386144 "hybrid" from company boilerplate; arguably Spotify ced2c220 "hybrid"). The rest were checker errors (C5 regex, C3 multi-option, C2's Lever clock) or the employer disagreeing with itself (Klaviyo 7792539003) |
| 5 | No board suspect on day 2 | **Failed as written**: `greenhouse:webflow` was suspect (200 with 0 postings) on both days. It is empty on purpose since JS3, and the prediction should have excluded it. None of the 7 real boards was suspect (lowest still-listed ratio: Toast 68%) |

## The blind hand check (Omkar's)

**Rule for a blind check: do it before reading EVIDENCE.md §4, the REPORTs or `recheck-*.md`. They discuss some of these claims' verdicts, and reading them first makes the check less blind.** `python3 -m js4.handcheck cards` built `runs/handcheck/cards.md`: 24 cards, one day-2 claim each, with the posting context and the employer's form fields and **no checker verdict**. Omkar fills `runs/handcheck/omkar-verdicts.csv` by hand. Then `python3 -m js4.handcheck report` compares his answers with the checker (`runs/handcheck/RESULTS.md`). It is the only check in this folder that is not Claude. **[Omkar: not done yet.]**

## Sign-off — Job-Search Agent 4

**[Omkar] — written by Omkar in his own words** (the sign-off block below). The facts and the list of candidate gaps just below were drafted by Claude Code from the record; they are not his sign-off.

*Facts Omkar can check himself (drafted by Claude Code, 2026-11-28):*
- **Tests:** 63 tests pass (62 + `tests/test_card5.py`, added 2026-12-06); 13 of 13 planted wrong versions are killed (see the newest `evidence/test-runs/` file). **Omkar ran, on 2026-11-28 ~13:30–13:52 EST, on the code as of then:** 59 tests OK, 11/11 mutants KILLED, `js4.verify` 29/29 PASS (seen in his terminal).
- **Verify:** `python3 -m js4.verify` passes 33/33. It recomputes counts, hashes, both planted-error kinds on the real narratives, and 11 numbers the docs state, from the files.
- **Hand checks:** of the five checker errors (EVIDENCE §4), Claude Code found three by reading the posting text, the TA-style review subagent found one, and **Omkar's blind hand check found one** (cards 8–9: C5 passed a pay range merged from two Toast pay zones). His hand check: 10 of 24 cards, agreeing with the checker on 7 of 10 under checks v4 (`runs/handcheck/RESULTS-checks-v4.md`) and 9 of 10 under v5, after his cards 8–9 led to the C5 fix (`runs/handcheck/RESULTS.md`). The one card where he and the checker still differ is **card 5** (Klaviyo 8199437003, location): he agrees with Claude's claim (the posting says onsite in Boston, 5 days); the checker says `not_checkable`, because the board gives no workplace field.

*Candidates for "Not checked" (true gaps; at least three must be kept, in his words):*
1. Truth in the world: a `verified` claim only agrees with the employer's published text or fields.
2. Old verdicts in memory are not re-verified when the checks change, and none of the 30 verdicts in memory records which checks version made it. Day 2's `checks.jsonl` records v2; for memory verdicts the version is known only from the run (day 1 = v1, day 2 = v2). Toast's day-1 "hybrid" is still stored as verified.
3. 154 not-listed postings on day 2 were over the lookup cap: they are `not_listed_unverified`, neither confirmed nor ruled gone.
4. Ashby liveness is never checked independently (no per-posting endpoint).
5. Lever's `createdAt` is probably the wrong clock for "new" (Spotify ced2c220).
6. Concurrency beyond 2 processes on 1 machine; a crash that leaves `.lock` behind in a real run.
7. Prompt injection: 1 Claude trial; Markdown emphasis in titles is not escaped.
8. A second live day on a later date. Days 1–3 ran on 2026-11-28 (day 1 seeded). *Update: day 4 ran live on 2026-12-06, so this gap is now partly closed: one later day, not a series.*

```text
Sign-off — Job-Search Agent 4
Checked:      - tests (59 OK, Nov 28): Ran the test suite across `tests/` (`test_checks.py`, `test_memory.py`, `test_plan.py`, `test_watcher.py`), confirming all 59 tests passed on November 28
              - run_mutants (11/11, Nov 28): Ran `tests/run_mutants.py`, showing all 11/11 mutants killed on November 28
              - test_plan_counterexample_empty_board (OK, ~21 s): Ran `test_plan_counterexample_empty_board` in `tests/test_watcher.py` (~21 s), passing and confirming the empty-board counterexample handling in planning
              - js4.memory proposals (3 stale writes): Checked proposal handling in `js4.memory` / `evidence/outputs/memory-proposals.txt`, showing 3 stale writes detected/handled against versioned state
How:          Here is how I split up the work:
                - By hand: Going through the 10 cards and doing the math myself.
                - By running commands: Running the tests and the verify script.
                - With Claude's help: Putting together the explanations.
Not checked:  1. The fresh-copy end-to-end runs (END-TO-END.sh in evidence/test-runs/)
              2. The pre-mortem runs (runs/premortem-*)
              3. The other seeded and live runs (day1-seeded, day2-live, and day4-live in runs/)
              4. The checker cannot verify whether card 5 is onsite because Greenhouse lacks a workplace
                 field, so it has to abstain.
Not claiming: Calling something "verified" doesn't mean the job is real or a good fit for Aarav—it just means it matches what the employer posted.
Signed or withheld: Omkar Salian, Dec 6 (first signed Nov 29; Checked and Not checked rewritten Dec 6)
```

## Driver's seat

The "What Claude should do", "What Omkar should do" and "Evidence" columns were written by Claude Code from the record. **The "why" column is Omkar's to write, in the first person.**

| Part | What Claude should do | What Omkar should do | Why that part stays Omkar's (his words) | Evidence |
|---|---|---|---|---|
| **The plan** | draft it before any code; get it reviewed; check every criticism against the code; log every reopening | approve or withhold it (PLAN §11); decide whether a reopening is acceptable | Approved PLAN v1 (§11, Nov 29) after the runs | PLAN.md §9–§11, `review/` |
| **Which check counts as independent** | build checks that enter from a different route than the generator; write down what each shares with the claim; never let Claude grade Claude | decide whether "a lookup against the same employer's data" is independent *enough* to call a claim verified, and which disagreements I read myself | No, I don't think checking the same ATS is really enough to say a job is still "live." Even though C1 makes a separate request (like pinging Greenhouse `/jobs/<id>`) after a posting disappears from the main board, it's still asking the exact same company server. If their system has a bug or is out of date, both answers are going to be wrong together. Plus, getting a 200 response just proves the link still works, not that anyone is actually hiring—companies leave old job posts up after filling a role all the time. | EVIDENCE.md §1, §3 |
| **The checks' own mistakes** | recheck from saved replies; never edit a past run to match the new checks | read the postings where the checker and Claude disagree, as Claude Code did for the 3 bugs, and decide whether a check is wrong | Inspected the postings and recorded my own verdicts on cards 8–9 in `runs/handcheck/` (`cards.md`, `omkar-verdicts.csv`, `RESULTS.md`) | EVIDENCE.md §4, `recheck-v3.md` |
| **The memory's rebase rule** | apply only the rule decided in advance (keys disjoint); send any overlap to a person | resolve `needs_review` proposals, with a reason | Reviewed the proposals output (`memory-proposals.txt`) and stale-write rebase behavior | MEMORY.md §3, PREMORTEM P4 |
| **Budgets and the allow-list** | stay inside them; report what was not checked because of them | change them (by hand, in `config/`), or not | I think a person has to decide the budgets instead of Claude because I'm the one actually paying the API bill (around $0.66 so far) and taking responsibility if we spam an employer's server with requests. Setting the limit—like capping lookups at 12 per board, which meant 154 postings got skipped—is a balance between cost, server load, and data coverage. An AI shouldn't be making calls where real money or external server etiquette is on the line. | PLAN.md §6, `config/budgets.json` |
| **Whether a posting reaches Aarav** | nothing beyond the evidence: "verified" means "agrees with the employer's bytes" | read the posting and decide | A real person should be the one deciding what jobs are actually worth applying to. | REPORT.md per run |
