# Job-Search Agent 4: The Plan, the Evidence, and the Memory

*Moved here from the repo root on 2026-12-09, when JS5's README took its place; links adjusted, text unchanged.*

INFO 7375, Prompt Engineering for Generative AI, Fall 2026. Aravind Sundaravadivelu (GitHub: AravindKumar2504).
Assignment JS4.

This is layer 4 of the job-search agent I started in JS1. Layer 3 filtered and scored postings and offered the filter
as a tool. Layer 4 plans before it acts, checks what it claims and remembers across days without fooling itself: a
written plan reviewed before any code ([PLAN.md](../PLAN.md)), an independent checker for every claim a run's summary
makes, a versioned memory that refuses a stale write, and two watchers that share one notes file. The agent never
applies, emails, messages or logs in, and no JS4 step calls a model.

**What I started from:** my JS3 agent (final commit `06fe1f7`, 2026-11-24): JS2's loop and GATE.md, FILTER.md v1.1
and the memory the earlier runs left in `state/`. No code from Lectern or the Reallocation Engine. JS3's documents are
in [js3/](../js3/), JS2's in [js2/](../js2/), JS1's in [js1/](../js1/).

**Jane Doe is fictional.** Her résumé (`persona/jane-doe.json`, unchanged since JS1) has a situation like mine (F-1
student, not a U.S. person, needs H-1B sponsorship later, earliest full-time start May 2027, 3 years of experience) but
none of my identity, an `@example.com` email and a 555-01xx phone number.

**Commit hashes** such as `dab3d60` are commits of this repository,
https://github.com/AravindKumar2504/job-search-agent; each opens at
`https://github.com/AravindKumar2504/job-search-agent/commit/<hash>`, where its date and its files can be checked.
The course folder holds a snapshot of one commit (its SNAPSHOT.md), so the hashes do not resolve there.

## Where each part of the brief is

| The brief asks for | Where it is |
|---|---|
| The plan, written before the run, with its review and a counterexample | [PLAN.md](../PLAN.md) v1.1. Version 0.1 (`4ae45c8`, 2026-11-25, 2:50 AM ET) came before any JS4 code; the review, word for word, is [js4/plan-review/REVIEW-1.md](plan-review/REVIEW-1.md) (`5f9adce`), my verification [VERIFICATION.md](plan-review/VERIFICATION.md), my approval of v1.0 `cc7c956`; the counterexample is under "The counterexample from review" |
| The code and tests | `job_agent/search.py` and `job_agent/memory.py` (steps S1 to S9), `tools/check_claims.py` (the checker), `tools/js4_demos.py` (the staged runs), `tests/` (458 tests, mine included) |
| The tool evidence matrix and the output of the checks | [js4/EVIDENCE-MATRIX.md](EVIDENCE-MATRIX.md), with my ten independence calls; each run's `evidence.json` |
| The state file's versions, the stale-write rejection and the two-day diff | [js4/MEMORY.md](MEMORY.md); `state/`; [runs/demos/js4-stale-write/](../runs/demos/js4-stale-write/README.md); day 2's `diff.json` in each run folder |
| Two workers, one notes file, and the premortem | [js4/PREMORTEM.md](PREMORTEM.md) (`dab3d60`, before the trigger) and [runs/demos/js4-premortem/](../runs/demos/js4-premortem/README.md) (`5e4b894`); the live notes collisions in [js4/MEMORY.md](MEMORY.md) |
| Posting text treated as data | [runs/demos/js4-injection/](../runs/demos/js4-injection/README.md) |
| A planted error caught | [runs/demos/js4-planted-error/](../runs/demos/js4-planted-error/README.md) |
| The sign-off and the driver's seat | [js4/SIGNOFF.md](SIGNOFF.md) |
| Sources and my log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](../FRICTIONAL.md) |

## Language and toolchain

- Python 3.9 or newer, standard library only: nothing to install. The 458 tests pass on Python 3.12.14 and on macOS's
  own 3.9.6 (2026-11-28).
- The live runs read three public job-board APIs with no login (Ashby, Greenhouse and Lever; [SOURCES.md](SOURCES.md)).
  Everything else, including the tests, the checker and the staged runs, works offline from saved answers.
- git.

## Commands (from the repo root)

```bash
python3 -m unittest discover -s tests -t .
```
458 offline tests, about a minute.

```bash
python3 -m job_agent search --worker W1 & python3 -m job_agent search --worker W2 & wait
```
One live run of both watchers at once (W1: OpenAI; W2: Verkada, Palantir and the made-up board). Each writes
`runs/<run id>/` with its trace, the saved answers, the verdicts, the diff, the summary, the checker's evidence and a
report, and then creates the next memory version of each board it read and the next notes version in `state/`. A
board's first move to versioned memory needs `--approve "<reason>"`; day 1 had my approval, and day 2 needed none.

```bash
python3 -I tools/check_claims.py runs/<run id>
```
The independent checker on one saved run. It prints the run's evidence and exits 0 when every blocking claim passes.

```bash
python3 -m job_agent search --worker W2 --state <dir>/state --runs <dir>/runs --label "<what it is>" --replay <dir>/runs/<saved run>
```
A replay of saved answers in folders of its own; the live `state/` is never touched.

```bash
python3 tools/js4_demos.py stale-write|planted-error|injection|premortem
```
The staged runs, each in its own sandbox under `runs/demos/`. Each is made once: the tool refuses a folder that
already exists, so the committed ones stay as they ran.

```bash
python3 -m unittest tests.test_aravind_fake_board -v
```
My own test, written from my plan and my own prediction before reading the agent's code.

```bash
for r in W1 W2; do python3 -I tools/check_claims.py runs/2026-11-28T235430.917309Z-$r | cmp - runs/2026-11-28T235430.917309Z-$r/evidence.json && echo "$r: same as the saved check output"; done
```
My recomputation of day 2's checks.

## What ran

- **2026-11-25:** PLAN.md v0.1 (2:50 AM ET), its review (3:16 AM), my verification and v1.0 (4:06 AM) and my approval
  (4:48 AM); the search run, the checker and their tests (5:07 to 5:46 AM); the staged stale write, planted error and
  injection (5:49 AM); my premortem (11:27 PM), committed before its trigger ran at 11:28 PM; v1.1 at my approval
  (11:49 PM).
- **2026-11-26:** the first live attempt at 12:11 AM ET, with no network: every board unverified and nothing written.
  Live day 1 at 12:45 AM, which moved the memory to versions at my approval.
- **2026-11-28:** live day 2 at 6:54 PM ET; my ten independence calls; my own test (8:14 PM) and my recomputation
  (8:26 PM); my sign-off (8:36 PM).

## Results

- **The plan review:** twelve real problems in v0.1, the worst a lost update between the two watchers. I accepted all
  twelve, with my qualification of item 3, and every change is logged in PLAN.md.
- **The checks:** 229 on the six live runs, all passed (207 on day 1, 18 on day 2 and 4 on the outage attempt). The
  planted error, a summary claiming 99 new postings where the answers had 0, failed two blocking checks, and the run
  was refused with nothing written.
- **The memory:** versions 1 and 2 of each board and notes versions 0 to 4. A stale write was refused (exit 6), and
  on both live days the watchers collided on the notes: the second write was re-read and retried, and nothing was
  lost.
- **The two-day diff:** OpenAI 1 new and 1 gone, Verkada 1 gone, Palantir no change. Fresh is not true: two postings
  listed on 2026-11-26 were gone by 2026-11-28, and on day 1, 156 postings listed on 2026-11-09 or 2026-11-20 were gone.
- **The premortem:** all four parts of my prediction held, and it exposed a leftover temporary file, which v1.1 now
  reports. A run that stops between the notes and the memory leaves them out of sync until the next run, and for good
  if the posting disappears first; that is not fixed.
- **Independence:** by my calls, 2 of the 10 checks are independent, 6 partly and 2 not, and the two watchers are not
  independent of each other.
- **My own test:** the made-up board leaves the run incomplete and its memory unchanged while the real boards are read.

## Known limits

The sign-off's "Not checked" lists them ([js4/SIGNOFF.md](SIGNOFF.md)): a job reposted under a new id, a posting
missing for a day, a closed job still listed, the filter's own verdicts, wording in neither pattern, pay outside the
posting text, the watchers' shared program, laptop and connection, the out-of-sync case above, and only three real
boards over two live days.

## Contents

| Path | What it is |
|---|---|
| [PLAN.md](../PLAN.md), [js4/plan-review/](plan-review/) | The plan (v1.1) and its review |
| [js4/]() | `FORMATS.md` (the files a run writes, the checker's spec), the evidence matrix, the memory, the premortem and the sign-off |
| `job_agent/` | The agent: JS1's watch, JS2's loop, JS3's filter and MCP server, and JS4's `search.py` and `memory.py` |
| `tools/` | `check_claims.py`, `js4_demos.py` and the earlier assignments' tools |
| `tests/` | 458 tests |
| `state/` | The live memory: every version of each board and of the notes |
| `runs/` | Every run's folder: the live JS4 runs, the earlier saved answers, and the staged runs in `runs/demos/` |
| `boards/` | The two watchers' board lists |
| GATE.md, FILTER.md, CONTRACT.md, BOUNDARY-TESTS.md, LABELING-RULE.md, `boards.json`, `persona/`, `prompts/`, `labels/`, `experiment/` | From JS1 to JS3, still read by the code |
| [js1/](../js1/), [js2/](../js2/), [js3/](../js3/) | The earlier assignments' documents |
