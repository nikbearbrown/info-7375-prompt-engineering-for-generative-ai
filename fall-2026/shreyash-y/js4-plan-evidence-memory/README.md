# Job-Search Agent 4: The Plan, the Evidence, and the Memory

**Student:** Shreyash Yadav (`shreyash-y`) · INFO 7375 Prompt Engineering & Agentic AI, Fall 2026 · Professor Nik Bear Brown
**Assignment:** JS4, Chapters 10–12. Due 2026-12-01; moved to 2026-12-06 (Shreyash, in the session on 2026-12-06). Built 2026-11-30, checked by Shreyash 2026-12-01.

**Starting point:** Shreyash's own JS3 agent (`fall-2026/shreyash-y/js3-filter-tool-score` at
`4e40a2b0`), copied unchanged in `137aa4b`. The instructor's Lectern was read, and its
two-consecutive-misses rule is the second path to "gone". The Reallocation Engine was not used.
Details are in SOURCES.md.

**Who wrote what:**
- **Shreyash's own words and decisions:**
  - the six plan decisions (PLAN.md section 0, pasted at 15:16 EST);
  - the four review decisions and the approval of PLAN v2 (dialog choices, with Claude Code's option
    wording);
  - his first independence judgment;
  - the sections marked as his in this file, WATCHERS.md and FRICTIONAL.md.

  `evidence/shreyash-inputs-2026-11-30.md` says how and when each was given.
- **Drafted by Claude Code** (the desktop app, `claude-opus-5-5`), and checked against the files:
  everything else, including all code and tests.
- **A separate Claude session reviewed PLAN v1** (`plan/`).

## Start here (about five minutes)

**What happened, in brief** (Claude Code's summary; every number is in the files named below):
- **The plan:** PLAN.md was written and reviewed before anything ran. A fresh Claude session found 12
  problems; one of them was that the seeded day could never write its notes.
- **Three days, one notes file:** two watchers wrote to the same notes on three days. Day 1 replayed
  the responses saved on 2026-11-25. Day 2 was live on 2026-11-30, and Day 3 was live on 2026-12-06.
- **Day 3, predicted:** before Day 3, Shreyash made four predictions. Three held. The fourth was that a
  new posting would be kept; none was.
- **The forced race:** Shreyash predicted that one watcher would overwrite the other. When the race
  was forced, the store rejected the stale write and kept both updates.
- **Fresh is not true:** on Day 2, 13 postings that the notes still listed answered 404 on their own
  endpoints.
- **The planted errors:** a fetched count of 99 where the trace says 178, and a pay figure of $99,000
  where the posting says $148,000. Both were caught.

Run these from this folder; they need no network:

```bash
python3 -m unittest discover -s tests -t .
```

```bash
python3 -m js4 notes verify && python3 -m js4 notes diff 2 4 | head -25
```

```bash
python3 -m js4 check-report runs/20261130-day2-LIVE && python3 -m js4 check-report runs/20261130-day2-LIVE --report-json runs/planted/20261130-day2-LIVE/report-pay-planted.json --report-md runs/planted/20261130-day2-LIVE/report-pay-planted.md
```

The first command should print 274 tests, OK. The second should print the seven versions and the
two-day diff. The third should pass on the real report, then print FAILED CHECK on the planted copy.
To see what Alex would get, read `runs/20261130-day2-LIVE/report.md`.

## For the grader: each rubric item, where it is, and one command that checks it

Run every command from this folder.

| Rubric item | Where | Check it |
|---|---|---|
| **The plan**: written before the run, acyclic *and* executable, evidence on every edge, stop and refusal paths, budgets and their owner, a counterexample from review | [PLAN.md](PLAN.md) (v2.2); v1 frozen in `plan/PLAN-v1.md`; the review in `plan/`; the approval in `plan/APPROVED.json` | `git log --reverse --format='%h %ad %s' --date=iso -- PLAN.md js4/` shows PLAN v1 (`ef600c7`) and v2 (`91e1255`) before any `js4/` code. `python3 -m js4 check-plan` checks the plan. `python3 -m unittest tests.test_js4_plan` includes the counterexample F1 run on the frozen v1. |
| **Tool evidence matrix**: every claim, checks that fail differently, three or more run, one planted error | [EVIDENCE.md](EVIDENCE.md) | `python3 -m js4 check-report runs/20261130-day1-SEEDED --report-json evidence/planted/20261130-day1-SEEDED/report-json-planted.json --report-md evidence/planted/20261130-day1-SEEDED/report-json-planted.md` exits 1 ("the report says 99, the saved files give 178"). A pay number planted inside a claim: `python3 -m js4 check-report runs/20261130-day2-LIVE --report-json runs/planted/20261130-day2-LIVE/report-pay-planted.json --report-md runs/planted/20261130-day2-LIVE/report-pay-planted.md` exits 1 |
| **Memory**: versioned, a stale write rejected, a two-day diff, fresh-is-not-true, sources labeled | [MEMORY.md](MEMORY.md); `runs/memory/` | `python3 -m js4 notes verify`, then `python3 -m js4 notes diff 2 4` |
| **Two workers and the premortem**: independence, a failure predicted then triggered, injection treated as data | [WATCHERS.md](WATCHERS.md) | `python3 -m unittest tests.test_js4_store` (T1–T3 as real two-process races) and `python3 -m unittest tests.test_js4_pipeline` |
| **Sign-off and driver's seat** | the end of this file | — |
| **Frictional** | [FRICTIONAL.md](FRICTIONAL.md) | — |
| **All tests** | `tests/` | `python3 -m unittest discover -s tests -t .`, then `shasum -a 256 -c tests.frozen.sha256` |

## Language and toolchain

- **Language:** Python 3, standard library only, nothing to install. Tested on Python 3.14.6
  (macOS). The code uses 3.9+ syntax.
- **Tests:** `unittest`. **274 tests**, with 1 expected failure (JS2's Physician Reviewer test). 71
  of them are JS4's own (`tests/test_js4_*.py`); the rest are inherited. A full run takes about 30
  seconds, because the pipeline tests run whole SEEDED runs on a temporary copy of this folder.
- **When the JS4 tests were written:**
  - 33 came before the code they test: the store, the plan check and the decoder;
  - 24 came after the code, as regression tests: the checks and the pipeline;
  - 14 were written after the independent review and before its fixes. 12 of those failed first.
- **No language model runs in the agent.** The plan review used the Claude Code CLI 2.1.332
  (`claude -p --model opus`) once, outside the agent.
- **Network:** a LIVE run makes GET requests to three hosts only:
  - the list endpoints, through JS2's `jsagent/policy.py`;
  - two single-posting paths, through `js4/lookup.py`.

  SEEDED runs, the tests and the checks make no network requests.
- **The sites' terms:** these are the providers' documented public job-board APIs, read with GET
  only. A LIVE run makes at most 12 list requests and 25 lookups, with a User-Agent that names the
  course. Each provider's terms of use were not re-read for this assignment.

## Commands, from a fresh clone

```bash
git clone -b shreyash-y/js4-plan-evidence-memory https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai.git
```

```bash
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/shreyash-y/js4-plan-evidence-memory
```

These commands run offline and only read files:

```bash
python3 -m unittest discover -s tests -t .
```

```bash
python3 -m js4 check-plan --seeded seed/replay-map-20261125.json
```

```bash
python3 -m js4 notes verify && python3 -m js4 notes diff 2 4
```

```bash
python3 -m js4 check-report runs/20261130-day2-LIVE
```

```bash
python3 -m js4 edge runs/20261130-day2-LIVE E4 --watcher A
```

The next commands write new files under `runs/`. The first replays the 2026-11-25 bytes into the
notes, so run it on a copy of this folder unless you mean to add versions:

```bash
python3 -m js4 run --seeded seed/replay-map-20261125.json --barrier
```

```bash
python3 -m js4 premortem T2 --upto 0 && python3 -m js4 premortem T3 --upto 2 && python3 -m js4 demo-injection
```

A live run needs the network, and Shreyash's go-ahead:

```bash
python3 -m js4 run
```

**Exit codes:** 0 finished, 2 incomplete or deferred, 3 budget exhausted, 4 halted.

## What ran (2026-11-30, EST)

| When | What | Result | Evidence |
|---|---|---|---|
| 15:16 | **Shreyash's six plan decisions** | PLAN.md section 0 | `evidence/shreyash-inputs-2026-11-30.md` |
| 15:21 | **PLAN.md v1**, before any JS4 code or run | `ef600c7` | `plan/PLAN-v1.md` |
| 15:21–15:24 | **The review**: a fresh `claude -p` session, Opus 5.5 | 12 findings. Claude Code checked all 12 against the code and every one held (F6 only for whole sentences) | `plan/` |
| 15:27–15:41 | **Shreyash's review decisions** | he accepted all 12, put the notes inside `runs/`, set 300 s per watcher, and named F1 as the counterexample | PLAN.md sections 0 and 12 |
| 15:45 | **PLAN.md v2** | `91e1255` | PLAN.md section 13 |
| by 17:05 | **Shreyash approved v2** | the sha256 of the parts the code executes are recorded | `plan/APPROVED.json` |
| 17:09–17:27 | **33 tests, then the code**; the checks' and pipeline tests after it | the 33 failed on import before the code existed; 258 tests passed before any real run | `evidence/js4-tests-*`, `evidence/all-tests-before-real-runs-2026-11-30.txt` |
| 17:21–17:26 | **Three smoke runs**, SEEDED, on scratch copies outside the repo (only the first one's output is kept) | three checks changed before any real run; Linear's false friend 4 found | `evidence/smoke-run-1/` |
| 17:28 | **Day 1, SEEDED**, with the premortem barrier (T1) on the real notes | `incomplete`, as predicted. 637 postings, all new to the notes. B's stale write was rejected, and v0002 holds both watchers' updates | `runs/20261130-day1-SEEDED/`, `evidence/day1-edges-and-checks.txt` |
| 17:29 | **The planted error** (oscar fetched 178 → 99) | caught in the JSON and in the Markdown | `evidence/planted/` |
| 17:29 | **Premortem T2** (the wrong store) and **T3** (watcher A twice), SEEDED, on scratch copies | T2 lost 302 postings, and E9 halted the run. T3 withdrew | `evidence/premortem-T2-T3-output.txt` |
| 17:29 | **The injection test** (PLANTED) | stored as data; nothing else changed | `evidence/injection/` |
| 17:30–17:31 | **Day 2, LIVE** | `incomplete`. 12 postings new to the notes; 13 of the 14 no longer listed answered 404 (fresh is not true); the 4 kept Klaviyo postings were served by their own endpoints | `runs/20261130-day2-LIVE/`, `evidence/day2-edges-and-checks.txt`, `evidence/diff-day1-v0002-day2-v0004.md` |
| 17:31–17:36 | **Two bugs found while writing up**, both fixed test-first | no Day 1 or Day 2 result changed | `evidence/new-wording-*`, `evidence/clock-*` |
| 17:41–18:02 | **An independent review** of commit `ee1ce0b`, by a Claude Code helper agent grading as a strict TA | 15 findings, among them: revision rule 3 not enforced; a lost update invisible afterwards; check-report covering less than claimed; a location hole | `evidence/ta-review-2026-11-30.md` |
| 18:03–18:10 | **The fixes, test-first**, and a read-only recheck of both days | 12 of 14 new tests failed first, then all passed; no Day 1 or Day 2 claim result changed; all 32 edges held. The T2 notes now fail `notes verify` | `evidence/review-fix-tests-*`, `evidence/recheck-after-review-fixes-2026-11-30.txt` |
| 18:09 | **Planted copies of Day 2's report** (fetched 181 → 99; a pay claim's $148,000 → $99,000) | all three caught | `evidence/planted-day2-check-report-output.txt` |
| Dec 1 | **Shreyash's own checks** (16 runs) | F1, F2, the planted pay, all 274 tests, and both Klaviyo endpoints all matched the report | `evidence/commands-run-by-shreyash-2026-11-30.txt` |
| Dec 6, 19:22:28 | **Shreyash's four Day 3 predictions**, committed before the run | — | `evidence/day3-predictions-by-shreyash-2026-12-06.md` (`a63b7d5`) |
| Dec 6, 19:22:35–19:22:50 | **Day 3, LIVE** | `incomplete`, as always (the 404 test board, the empty whoop). It raced without the barrier: one stale write, and both updates kept. 15 more fresh-is-not-true; the same 5 kept postings. Three of his four predictions held | `runs/20261206-day3-LIVE/`, `evidence/day3-edges-and-checks.txt`, `evidence/diff-day2-v0004-day3-v0006.md` |
| Dec 6, 19:27–19:28 | **Shreyash re-ran five checks on the final code** (commit `40ecc5c`): the suite, check-plan, notes verify and the diff, check-report on Day 3, the planted pay | all as expected: 274 OK; plan ok; 7 versions OK; Day 3 passed; the planted copy failed | `evidence/commands-run-by-shreyash-2026-11-30.txt`, runs 17–22 |

## Folder map

- **Write-ups:** `PLAN.md`, `EVIDENCE.md`, `MEMORY.md`, `WATCHERS.md`, `SOURCES.md` and
  `FRICTIONAL.md`. `plan/` holds v1, the review prompt and answer, the verification and the approval.
- **`js4/`:**
  - `plan.py`: P0, the plan check.
  - `store.py`: the notes.
  - `watcher.py`: one watcher, P1–P8b.
  - `claims.py`: the producing side.
  - `checks.py` and `sourcetext.py`: the independent checks.
  - `lookup.py`: single-posting requests.
  - `edges.py`: E2–E9.
  - `report.py` and `check_report.py`: P9 and P10.
  - `injection.py` and `__main__.py`.
- **`jsagent/`, `js3/`, `GATE.md`, `FILTER.md`, `filter-v1*.json`, `persona/`, `demo/`, `data/`:**
  inherited from JS3 and unchanged, except one dated row in GATE.md's budget table. FILTER.md's links
  to `FILTER-NOTES.md`, `results/`, `labels/` and `js3/whatif.py` point to files that stay in JS3's
  folder (`fall-2026/shreyash-y/js3-filter-tool-score` at `4e40a2b0`).
- **`runs/`:**
  - `20261125T220655Z/`: JS3's live run, the Day 1 source.
  - `20261130-day1-SEEDED/`, `20261130-day2-LIVE/` and `20261206-day3-LIVE/`: Day 1 (SEEDED), Day 2 and
    Day 3 (LIVE).
  - `planted/`: the PLANTED copies of reports, for the planted-error checks.
  - `memory/`: the real notes.
  - `premortem-*` and `injection-*`: scratch copies and their runs.
- **`seed/`:** the replay map for the 2026-11-25 bytes, and the PLANTED injection fixture.
- **`evidence/`:**
  - test runs before and after each fix, and the edge-check outputs;
  - the diff;
  - the first planted copies (the newer ones are in `runs/planted/`);
  - the premortem and injection results;
  - the independent review and the recheck;
  - Shreyash's inputs.
- **Size:** the folder is about 85 MB. Most of it is raw responses: every run saves its own copy, and
  the SEEDED runs save byte-identical copies of the 2026-11-25 files (git stores those once). They
  stay, because the run checks (E3, check-report) read them.

## Known limitations

These are discussed in EVIDENCE.md section 5, MEMORY.md section 8 and WATCHERS.md section 3.

- **A change that is declared, well-formed and wrong** (such as a fact from a wrong parse) passes
  every check of the notes. Undeclared and lost changes are caught now. Until the 18:10 fix they were
  not: T2's lost update passed `notes verify`.
- **The second proposal after a stale write is automatic** when no key overlaps. Chapter 12 asks for a
  review. A conflict in meaning across different keys would not be seen.
- **"Still listed" means the board served the posting**, not that the employer is hiring. Ashby
  postings are list only.
- **The location and sponsorship checks are term lists.** They find sentences; they do not understand
  them.
- **The producers, the checks and most tests share one author.** The only independent reader is
  Shreyash.
- **Only three days.** Day 1 replayed 2026-11-25; Days 2 and 3 were live (2026-11-30, 2026-12-06).

## Sign-off — Job-Search Agent 4

*Drafted by Claude Code from the files, for Shreyash to sign or withhold. He withheld it on
2026-11-30 at 19:15 EST, ran his own checks on 2026-12-01 (all six matched the report), and **signed**
it on 2026-12-06 at 19:18 EST. After Day 3 changed two of its lines, he re-signed it at 19:25 (the last
line).*

```text
Checked:      By Shreyash himself:
              - Review finding F1: he ran python3 -m unittest -v tests.test_js4_plan (12 OK, including
                the counterexample on the frozen v1; evidence/commands-run-by-shreyash-2026-11-30.txt,
                run 1). The test is Claude Code's.
              - Review finding F2: he printed jsagent/loop.py lines 43-45, where every trace line is
                stamped with datetime.now() (same file, run 2).
              - Review finding F8: in a scratch copy he changed one saved 2026-11-25 file, and
                check-plan --seeded refused it: "does not match the sha256 the original trace
                recorded" (run 23).
              - The planted error: he ran check-report on the planted copy of Day 2's report, and it
                failed: "says [99000.0, 222000.0], the check recomputed [148000.0, 222000.0]" (run 5).
              - The whole suite: he ran it, and got 274 tests, OK, with 1 expected failure (run 8; and
                run 24 on commit ee31775, the code being submitted, after the flaky-test fix).
              - Fresh is not true: he asked the endpoint of greenhouse:klaviyo:7985568003 (Head of Sales,
                ANZ) himself on 2026-12-01 and got 404, as the agent had on 2026-11-30 (run 11).
              - One kept posting's claims: he asked greenhouse:klaviyo:7696724003 himself on 2026-12-01
                and got its title and "$148,000 — $222,000", the pay the Day 2 report states as
                verified (run 15).
              - Day 3, predicted: four predictions committed before the run; three held, and one did
                not (no new posting was kept): evidence/day3-predictions-by-shreyash-2026-12-06.md.
              By Claude Code's tests and checks (the suite among them, which he also ran himself,
              runs 8-10 and 17):
              - The plan is acyclic and runnable in LIVE and SEEDED, and the review's counterexample F1
                fails on the frozen v1: tests/test_js4_plan.py (written before js4/plan.py,
                evidence/js4-tests-before-code-2026-11-30.txt).
              - The notes: versions, stale-write rejection, owner rule, source labels, and the three
                premortem triggers as two-process races: tests/test_js4_store.py (written before
                js4/store.py); T1 on the real notes on Day 1 (runs/memory/attempts/).
              - The claims: 5 kept postings x 5 claims checked on two days against the source
                (EVIDENCE.md section 2), including 18 lookups on Day 2; the planted 99 caught in JSON
                and in Markdown (evidence/planted/).
              - Fresh is not true: 13 postings the notes listed answered 404 on Day 2 (MEMORY.md 7).
              - Injection: the PLANTED posting changed nothing but itself (evidence/injection/).
How:          Claude Code wrote the code and the tests; the store, plan and decoder tests were
              committed before the code they test. The counts are recomputations by check-report from
              the saved bytes. Shreyash checked review findings F1 (by running the plan tests), F2 (by
              reading the trace code) and F8 (by editing a saved file in a scratch copy) himself. He also ran the planted-pay check and the whole suite
              himself. He asked both Klaviyo endpoints himself, with curl, on 2026-12-01.
Not checked:  - Whether a job is open: the lookups show what each board served, not whether the
                employer is hiring; Ashby postings have no second check.
              - A notes change that is declared, well-formed and wrong: undeclared and lost
                changes are caught since the review fix, declared wrong ones are not.
              - Each site's terms of use: not re-read for this assignment.
              - os.link's atomicity on a network file system or across machines.
              - Whether a quote supports its claim beyond the rules coded (e.g. the sponsorship
                sentences are found, not understood).
              - Any day other than 2026-11-25 (replayed), 2026-11-30 and 2026-12-06.
Not claiming: That the agent finds good jobs; that the two watchers are two opinions; that a
              board's 200 means a job is open; that the checks are independent of their author.
Signed or withheld: Signed. Shreyash Yadav, 2026-12-06, 19:18 EST, answering "Sign it" to
              Claude Code's question "Sign the sign-off now, or keep it withheld?". On 2026-11-30
              at 19:15 EST he had withheld it: "I am withholding my final sign-off until I finish
              my own checks and confirm that the results match the report." Those checks are
              runs 1-16 in evidence/commands-run-by-shreyash-2026-11-30.txt.
              After Day 3 (19:22) the text above changed: Checked gained the Day 3 line, and
              Not checked now names 2026-12-06. He re-signed that text at 19:25 EST, answering
              "Sign it" to Claude Code's question "Sign the updated sign-off?".
              On 2026-12-06 the text changed again: the Checked heading's "not yet re-run" was out
              of date, F8 and run 24 were added, and How names F8. He re-signed it at 20:52 EST,
              after running the whole suite himself on commit ee31775 (run 24), answering "Sign it".
```

## Driver's seat

| Part | Claude should | Shreyash should | Where the split shows |
|---|---|---|---|
| The plan | turn his decisions into steps, edges and conditions; run a fresh review; check each criticism against the code | make the six decisions; decide which criticisms hold; approve or reject each version | PLAN.md section 0; the review decisions; `plan/APPROVED.json` |
| The checks | write a check for every claim that reads something other than the producer does; run it; plant an error and show it is caught | decide which checks count as independent, and what each pass is allowed to claim | **his five independence calls, below**; EVIDENCE.md's "establishes" column |
| The memory | build the store so the race cannot lose an update; trigger the failure on purpose | predict how it would fail (his premortem); decide what happens when a write is withdrawn (R3) | WATCHERS.md section 3 |
| Whether a posting reaches Alex | rank it, quote it, and say "not verified" or "not checked" plainly | decide | the report's VERIFIED / NOT VERIFIED lines |

**Which checks I count as independent, claim by claim** (*Shreyash's words, pasted at 20:13 EST on 2026-12-06*):

- **Still listed:** Independent check: It checks the posting's own endpoint again instead of trusting the earlier list, but it still depends on the same employer's system.
- **New:** Partly independent: It counts the posting IDs again using separate code and saved memory, but both checks depend on the same source data.
- **Location:** Partly independent: It reads the whole posting using different rules, but it can still misunderstand what the employer means.
- **Sponsorship:** Partly independent: It checks more fields and keywords, but finding no sponsorship information does not mean the employer provides sponsorship.
- **Pay:** Partly independent: It reads and calculates the salary again using separate code, but both checks use the same posting.

**Why deciding which check counts as independent stays mine** (*Shreyash's words, pasted into the
session at 19:15 EST on 2026-11-30*):

I should decide which check is independent, not Claude. Just because two watchers agree does not mean the result is correct. I need to understand how both checks work before trusting their results.
