# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

**Smit Patel · INFO 7375 · Fall 2026 · Chapters 10–12**

## Executive summary

This layer makes the job-search agent plan before it acts, check what it claims, and remember
across days without fooling itself.

- **The plan** was written and committed before any run, then reviewed. Smit accepted 11 of the
  reviewer's 12 criticisms. The one that changed the plan most: a board that failed to load would
  have had its memory wiped by the next write.
- **The runs.** Two workers then watched four public job boards. The first day was rebuilt from the
  saved responses of a real collection on 2026-11-14. The second day ran live on 2026-11-28 and found
  79 new postings and 36 proven gone.
- **The checks.** Every claim the agent makes about a posting was checked against the source. The
  checks caught a planted wrong number in a copy of Claude's summary (99 claimed, 79 real). They also
  found sponsorship false friends (11 of 19 captured sentences are not about visas) and a "new" posting
  that had been on the board a month earlier. After an independent review, the summary check was
  rebuilt to recount everything from source, and it then failed Claude's real summary on a real agent
  bug (0 vs 3 unverifiable Linear postings).
- **The memory** turned away a stale write, and the failure Smit predicted in advance (a lost update)
  was triggered on purpose and caught.

**What it started from:** Job-Search Agent 3 (the filter, the posting parser, the fictional persona,
and the 2026-11-14 live collection, all copied unchanged); the per-posting liveness idea from
*The Reallocation Engine*.

## Language, toolchain, commands

Python 3 (tested 3.12.7, macOS), **standard library only** (uses `fcntl`, so macOS or Linux). The
`claude` command line (tested 2.1.323, signed in) is needed only for the summary and the sponsorship check.
Run everything from this folder.

Run the 19 offline tests:

```bash
python3 -m unittest discover -s tests -v
```

Run the deliberate-bug check, which writes `tests/mutation-log.md`:

```bash
python3 tests/mutation_check.py
```

Re-run every check on the saved live run (offline):

```bash
python3 src/checks.py --run-id live-20261128
```

```bash
python3 src/evidence.py plant --run-id live-20261128
```

```bash
python3 src/evidence.py claims --run-id live-20261128
```

```bash
python3 src/diff_days.py
```

The seeded demonstrations (offline, temporary folders, never the real memory):

```bash
python3 src/injection_demo.py
```

```bash
python3 src/failed_board_demo.py
```

The premortem trigger (offline; works on copies; refuses an existing name):

```bash
python3 src/trigger_lost_update.py --name trigger-try-1
```

**Network / model commands** (not needed to check anything above). A new live run (four board GETs, up to 40 lookups, one Claude call):

```bash
python3 src/agent.py --run-id live-YYYYMMDD
```

Re-check liveness of kept postings (GETs), and Claude's sponsorship reading (one call):

```bash
python3 src/evidence.py live --run-id live-20261128
```

```bash
python3 src/evidence.py sponsor --run-id live-20261128
```

## What ran

All on 2026-11-28 (US Eastern); timestamps inside files are UTC.

| What | Kind | Result | Evidence |
|---|---|---|---|
| Plan review | Claude as first reviewer, Smit's verdicts | 12 criticisms, 11 accepted, plan → v1.1; one later finding → v1.2 | `PLAN.md` §7–8, change log; `review/` |
| Endpoint checks for the review | **live**, 5 GETs | Ashby single posting → 401; a wrong board → the same 404 as a removed job | `review/endpoint-checks-2026-11-28.txt` |
| Day 1 | **replay** of the saved 2026-11-14 live responses (no requests) | memory v1 (LA), v2 (GH); 473 postings | `runs/replay-20261114/` |
| Day 2 | **live**, 4 board GETs + 40 lookups (20 per worker), 1 Claude call | 79 new, 36 gone (404 + board 200), 45 missing not checked (budget) + 3 Linear mislabeled (F6), 2 kept; memory v3 (GH), v4 (LA) | `runs/live-20261128/` |
| Evidence checks | **live** (2 lookups, 1 Claude call) and offline | planted 99 vs 79 caught; real summary fails on Linear 0 vs 3 (rebuilt check); 11 of 19 sponsorship sentences not about visas; 79/79 locations and 43/43 pay ranges match | `evidence/`, `EVIDENCE.md` |
| Premortem trigger | offline, on copies of memory v4 | rule: second write rejected, both kept; control: one update lost | `runs/trigger-20261128/`, `WORKERS.md` |
| Injection | **SEEDED** posting, temporary folder | stored as data only, flagged, never in Claude's input | `evidence/injection-SEEDED.json` |
| Failed board | **SEEDED** Figma 503, copy of memory v4 | Figma's memory unchanged; check C5 compared 3 boards | `evidence/failed-board-SEEDED.json` |
| Two failed attempts | the first replays | a crash (all checks still said PASS), then stitched quotes | `archive/`, FRICTIONAL F3–F4 |

Claude calls made by the agent: 2 (summary, $0.010; sponsorship reading, $0.012), both `claude-sonnet-5-5`.

## Documents

| File | What |
|---|---|
| [PLAN.md](PLAN.md) | the plan (v1.0 before any run), the review, v1.1, the v1.2 change |
| [review/](review/) | the reviewer's report as received, Smit's verdicts, the endpoint checks |
| [PREMORTEM.md](PREMORTEM.md) | Smit's prediction, committed before the trigger |
| [EVIDENCE.md](EVIDENCE.md) | the tool evidence matrix and the output of every check run |
| [MEMORY.md](MEMORY.md) | versions, the stale-write rejection, the two-day diff, fresh-not-true, provenance |
| [WORKERS.md](WORKERS.md) | the two workers, independence, the triggered failure, injection as data |
| [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) | who did what; the honest log |

## Sign-off — Job-Search Agent 4

> **Reviewed and signed by Smit Patel on 2026-11-28.**
> I confirm that I read README.md, PLAN.md, EVIDENCE.md, MEMORY.md, and WORKERS.md,
> reviewed the checks below, and can explain the project's design and limitations.

**Checked**

| Property | Test or check |
|---|---|
| A stale write is rejected; versions count up and are kept; a retry re-applies to the new version; two real processes racing → one accepted, one rejected | `tests/test_memory.py` (5 tests) |
| Every number field in the summary, and digits in its headline, are caught when wrong; the counts are recounted from source | `tests/test_checks.py` (re-runs all checks on the saved run); planted 99 vs 79 caught (C2); real summary caught on 0 vs 3 (C1) |
| "Gone" only with a 404 on the posting and a 200 on its board list in the same run | check C4 on the live run (36/36) |
| A failed board's memory is not erased | SEEDED Figma failure, check C5 |
| Posting text is stored as data, flagged, never in Claude's input | C7; SEEDED injection demo; `test_instruction_like_text_is_flagged` |
| Ashby postings do not depend on the lookup budget; quotes do not span fields; sponsorship direction | `tests/test_agent_parts.py` |
| The tests notice deliberate bugs | `tests/mutation-log.md`: 10 of 10 caught |
| The plan's criticisms | the 12 verdicts recorded in `review/REVIEW-claude-2026-11-28.md` |
| Which checks count as independent; whether the workers are independent | the decisions recorded in `EVIDENCE.md` and `WORKERS.md` |

**How:** I read the five project documents and reviewed the plan choices, review verdicts,
premortem prediction, Q1 change, and independence decisions against their supporting
files. I checked the test and run evidence, including the 19 passing offline tests,
the 10 caught mutants, the planted 99-versus-79 error, the real Linear 0-versus-3
summary defect, and the forced lost-update control. I confirmed the reflection and
sign-off on November 28, 2026.

Claude wrote the code and tests and drafted the original documents. The memory tests
were committed before the first run by Claude, not by me. My review and sign-off do
not change that contribution record. The reports use recomputation through checks.py
and diff_days.py; the preserved live summary still fails C1 on the documented defect.

**Not checked**

1. The 48 postings marked "missing, not checked" (45 for budget, 3 Linear mislabeled): they may be gone or may be live.
2. Whether "new" is new for any posting other than 8274152; memory only reaches back one earlier day.
3. Whether Claude's sponsorship readings are right where they agree with the word-matching (19 sentences, read once).
4. A natural race between the two workers on a live run: it did not happen (they wrote 9 seconds apart); the race was forced.
5. Rewording an injected instruction so the flag misses it.
6. A second live day after the Ashby fix: the fix is tested, not seen in a live run.

**Not claiming:** that the agent finds good jobs; that "missing" means gone; that "new" means never
seen before; that two workers running the same code are two opinions; that Claude's readings are
facts; that the budget rule stops someone with write access (it is a social control, PLAN rule B2).

**Signed:** Smit Patel — November 28, 2026.

I authorize this sign-off with the evidence and limitations above. It is not a claim
that the saved summary is entirely correct: C1 fails on the documented Linear count,
and that summary must remain withheld.

## Driver's seat

| Part of the task | Claude should | I should | Why it stays mine | Evidence the split happened |
|---|---|---|---|---|
| The plan | offer options, write it up, and review it cold as a separate agent | choose the workers, budgets and planted error; accept or reject each criticism | the plan decides what the agent is allowed to do on my behalf | PLAN provenance; `review/` verdict table, incl. #5 rejected and #3/#6 changed on a second look |
| The checks | build each check, run it, report what it caught and missed | decide which checks count as **independent** of what made the claim | a check that shares a source or code with the producer can agree with it while both are wrong (the Linear label); only I decide what I will rely on | EVIDENCE.md, last table |
| Memory and workers | build the revision rule, trigger failures on copies | predict the failure **before** it is triggered; judge whether the workers are independent | a premortem written after the failure is not a premortem | PREMORTEM.md commit `253f48a5` before trigger `2dccbd7a` |
| Reopening a decision | flag the finding, do not edit the plan to hide it | decide the change | the plan is my commitment | PLAN change log v1.2 (Q1) |
| Is a posting worth applying to? | list, cite, and say "missing, not checked" | decide | my time and my OPT clock; a "new, kept, US, $162k" posting can still be one I saw a month ago | MEMORY.md, "New is not new" |
