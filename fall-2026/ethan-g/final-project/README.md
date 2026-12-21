# DataSentry: does an AI's data-quality check actually catch bad data?

Ethan Gomes · INFO 7375 final project · December 2026 · Python 3.11

DataSentry tests data-quality checks written by an AI. One Claude agent (the **planner**) reads a table's schema,
column profiles and documentation, works out what each column means, and sets an exam: which defects to plant, and
where. Plain code plants them and writes the answer key. A second Claude agent (the **writer**) writes
[pandera](https://pandera.readthedocs.io) checks without ever seeing the exam. An independent scorer marks the checks
against the answer key, and **a person decides at a gate** whether the checks are approved. Approved checks are then
scored once on a month nobody has looked at.

It works on public NYC taxi trip records (yellow and green). Getting a new table ready is still a manual step.
[CONTRACT.md](CONTRACT.md) is the specification: what each agent may see and do, the pass line, the budget, the gate,
and what the system must never do.

## What ran

Every number below comes from a recorded file. [results/run-report.md](results/run-report.md) lists every run and
names the file each number is read from.

**Version 2** (2026-12-18, the current version; decisions in [packet/version-2-decisions.md](packet/version-2-decisions.md)):

| Run | Development (seeds 25 and 99) | Yellow October 2026, before the gate | Gate decision | After approval |
|---|---|---|---|---|
| yellow-v2-1 | 18/18 caught, 0 good rows flagged | 5/5 caught, 0 flagged | defer | – |
| yellow-v2-2 | 18/18, 0 flagged | 5/5, 0 flagged | **approve** | **June 2026, never opened before: 5/5 caught, 0 good rows flagged** |
| yellow-v2-3 | 18/18, 0 flagged | 5/5, 0 flagged | defer | – |
| no-categories (experiment) | 17/18, duplicate rows missed | 4/5, 2 good rows flagged (scored after the run) | not gated | – |
| green-v2 | 18/18, 0 flagged | (green: nothing held out before its gate) | refuse | green October never scored |

Ethan made all four version 2 gate decisions in his own terminal (the experiment wasn't gated), under criteria he wrote before the runs
([packet/predictions-v2.md](packet/predictions-v2.md)). The two deferrals and the refusal turned on whether each upper
limit's size was reasoned or just fitted to the rule.

Every run scored on a held-out month caught 5/5 planted defect types, except the experiment (4/5), so the planted
defects barely separate runs; the runs differ in how many good rows they flag. June's 0 flagged was also likely: in
September, 29 of the 2,671,501 trips left after version 1's rules were over 100 miles, about 0.1 per 10,000-row
sample ([counts.json](results/2026-12-18-v2-cleaning-evidence/counts.json)).

**Version 1** (2026-12-17; git tag `final-project-v1`):
- The controlled failure was caught in development, at 14/18: the writer's fare rule allowed negative fares, and it
  wrote no uniqueness rule and no upper limits on distance or fare. It didn't fail the way the premortem predicted (see
  "How it is evaluated").
- Its rerun passed and Ethan approved it.
- February 2025, scored once after that approval, caught 5/5 but flagged one good row: a 1,702-mile trip that version
  1's cleaning rules let through.
- final-2 met the pass line, but its September date window flagged all 10,000 good October rows. Ethan refused it.
- Green missed its pass line. A real duplicate in its clean copy pushed the writer to drop its uniqueness rule.

Version 1's failures (February's 1,702-mile trip and green's real duplicate) showed that its cleaning rules let bad
rows count as good, which is why version 2 has stricter ones. The thresholds themselves were set from September's
counts and Ethan's judgment, not tuned to make version 1's checks pass. June, version 2's unseen month, was never
opened before it was scored.

**What did not run, or doesn't show:**
- **Green October was never scored** in either version, because no green checks were approved.
- **The planner's extras** ran in version 1 only.
- **One unseen month is one result.** June shows the approved checks held on that month, not on every month.
- **Both agents are Claude,** so they may share blind spots. [CONTRACT.md](CONTRACT.md) section 16 lists what a pass
  does not prove.

## Setup (from a fresh clone)

**Toolchain:**
- **macOS 12 (Monterey) or later,** on Apple Silicon or Intel, **or Linux**, with Python 3.11. Every pinned package has a
  ready-made install for both kinds of Mac from macOS 12 on; on macOS 11 or older, `pip install` fails (pyarrow 26.0.0).
  Check with `python3.11 --version`. If it's missing: on macOS, `brew install python@3.11` (or from python.org); on
  Ubuntu, `sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt update && sudo apt install python3.11 python3.11-venv`.
  Newer Ubuntu releases don't include 3.11 (26.04 ships 3.14), so this step is needed there; it works on 26.04.
- **Windows: use WSL** (Windows Subsystem for Linux). In PowerShell run `wsl --install` (or `wsl --install -d Ubuntu`
  if WSL is on but has no Linux yet), restart if asked, and open Ubuntu. The first time it opens, it asks you to create
  a Linux username and password; you have to do that step yourself. Then follow the Linux steps below inside Ubuntu,
  including installing git and Python 3.11 there.
  - **For live runs, install Claude Code inside Ubuntu too,** and log in there. WSL also sees your Windows programs, so
    `claude` inside Ubuntu may start the Windows Claude Code, which the live run can't use. Check with
    `command -v claude`: it should show a Linux path such as `~/.local/bin/claude`, not one starting `/mnt/c/`. If it
    shows `/mnt/c/...`, install Claude Code in Ubuntu (see its documentation) and open a new Ubuntu window.
  Native Windows isn't supported: the commands below are for macOS and Linux, `run_tests.sh` and `run_demo.sh` are
  bash scripts, and the live run's stop-point pause reads the keyboard in a way only macOS and Linux allow.
- **Tested on:** macOS on Apple Silicon (three fresh clones), and Windows 11 with WSL 2 and Ubuntu 26.04 (by a stranger,
  2026-12-20: setup, tests, demo, a live run and the gate; see [STRANGER-RUN.md](STRANGER-RUN.md)). Linux without WSL is
  expected to work the same way but hasn't been tested; native Windows isn't supported.
- The packages pinned in [requirements.txt](requirements.txt): pandas 2.3.3, numpy 2.4.6, pyarrow 26.0.0, pandera
  0.29.0, mcp 2.3.0, rank_bm25 0.2.2, snowballstemmer 3.0.1 and pypdf 7.4.1. duckdb, dbt-core, dbt-duckdb and
  great_expectations are there only for the October comparison.
- **For live runs only:** [Claude Code](https://docs.claude.com/en/docs/claude-code) (the runs from the controlled-failure rerun onwards used version 2.1.351; the wiring check and the first two
  controlled-failure runs used 2.1.346),
  logged in, with access to claude-sonnet-5-5 and claude-opus-5-5. Nothing else needs an account or a key.

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/ethan-g/final-project
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup_data.py      # downloads six public TLC months (about 270 MB), rebuilds every data file
                                    # and checks each against its committed sha256; it ends "15 of 15 match"
```

**About the data:**
- **The data itself is never committed; its hashes are,** in `heldout/MANIFEST.json`, `heldout/MANIFEST-v2.json` and
  `results/*/data.json`.
- **`setup_data.py` freezes nothing.** It rebuilds the same files and checks them, and never writes a manifest or a
  record.
- **If a download is blocked,** it says which file to download by hand and where to put it.

## Running it

**Without a Claude Code login** (no model calls):

```bash
./run_tests.sh        # 1 to 5 minutes (about 1 on an Apple Silicon Mac, about 4.5 under WSL): the contract's rules,
                      # tools, loop, gate, scorer and must-never list. The test fixtures print many "stop point ...",
                      # "stopped: ..." and "record: ..." lines; that is normal. The last lines should read
                      # "Ran 353 tests" and "OK (skipped=1)": one October-era comparison needs data/planted/, which
                      # only plant_five.py makes
./run_demo.sh         # replays the approved version 2 run from its records, checks the approval still counts,
                      # and prints June's recorded result
```

**With a Claude Code login**, in your own terminal. Type these yourself rather than through Claude Code: the live run's
pause waits for your keyboard (Enter continues, `STOP` stops), and the gate refuses to open inside Claude Code.

```bash
.venv/bin/python -m datasentry.run --label my-run          # one live run: planner, plan check, stop point, writer rounds
.venv/bin/python -m datasentry.gate runs/<the run folder>  # the gate: approve, refuse or defer (your own terminal only)
.venv/bin/python -m datasentry.gate --verify approved/<run>/approval.json     # does an approval still count?
.venv/bin/python -m datasentry.final approved/<run>/approval.json <set>       # an after-approval set, scored once ever
.venv/bin/python -m datasentry.report                      # regenerate results/run-report.md from the records
```

**During a live run:**
- **It takes about 3–5 minutes,** plus the stop-point pause: 3 minutes before the writer's first round.
- **At the pause:** press Enter to continue, or create a file named `STOP` in the run folder to stop the run.
- **When it ends,** it prints its stop reason and its folder (`record: runs/<the run folder>/`). Use that folder in the
  gate command.
- **`--table green`** runs the green table.

**At the gate** (in your own terminal; it refuses inside a Claude Code session or with no terminal attached):
- **It opens only for a run that met the pass line.** For any other run it refuses with "nothing to approve: this run
  stopped with …". That is expected.
- **It shows the gate view** (also saved in `runs/<the run folder>/gate/`), then asks for:
  - a decision: `approve`, `refuse` or `defer`;
  - your reason, in your own words;
  - to approve: the first 8 characters of the checks' sha256, which the prompt shows you;
  - to refuse or defer a yellow run: whether the yellow October result influenced your decision (`y` or `n`).
- **Approving in your clone** writes `approved/<the run folder>/` and adds a line to `approved/gate-log.jsonl`, in your
  copy only.
- **`datasentry.final` will then refuse June 2026,** because June has already been scored once, with yellow-v2-2's
  checks. That is the "scored once" rule working, not an error.

**The after-approval sets here are already used.** June 2026 has been scored once, and green October can only be
scored after an approval of a green run.

## Where the agentic parts live

| Part | Where | What it does |
|---|---|---|
| The loop | [datasentry/run.py](datasentry/run.py), `live()` | Observes (schema, profiles, docs), the planner decides a plan, the plan check runs, code plants, the writer acts (writes checks), the harness scores and records, clean-copy results only go back, and it stops |
| Budget | `run.py`: 4 model calls per run (1 planner, 3 writer rounds), 900 s per call, a 60-minute wall clock. [datasentry/tools.py](datasentry/tools.py) `LIMITS`: 25 planner and 40 writer tool calls, plus per-tool caps. | A refused call still counts |
| Tools | [datasentry/tools.py](datasentry/tools.py), served over MCP by [datasentry/server.py](datasentry/server.py) | Planner: read_schema, profile_column, search_docs, submit_plan. Writer: profile_column, search_docs, write_checks, run_dev_scorer, read_dev_report, submit_for_review. |
| Permission policy, in code | `Tools.call()`, [loop.py](loop.py) `check_policy()`, the file-access guard ([datasentry/feedback.py](datasentry/feedback.py) `io_guard()`), [datasentry/limits.py](datasentry/limits.py), and how Claude Code is started | Each agent gets only its own tools and budgets. No argument may name a held-out, planted, answer-key, exam or outside path. `check_policy()` and then the file-access guard run before any checks do; the guard (added after the review) is an allow-list that refuses file, network and process access. Version 2's headroom, date and comment rules are enforced in `write_checks`. Claude Code starts with no built-in tools (`--tools ""`, `--strict-mcp-config`, an allow-list, `dontAsk`), in an empty folder. Every call, allowed or refused, goes to `trace.jsonl`. |
| State | Each run's `state.json`, `trace.jsonl`, `usage-*.json` and round folders | The writer's session is resumed between rounds. These are the records the replays and the gate read. |
| Stop conditions | `run.decide()` and `live()` | The pass line is met; the writer rounds are used up; the clean copy passes, so the feedback has nothing left to report; the plan is refused or missing; no checks were written, or the code policy refused them; a tool error; a protected file changed; a time limit; Ethan created `STOP`. **Never "the model said it was done".** |
| Human gate | [datasentry/gate.py](datasentry/gate.py) | Opens only in a terminal, and refuses inside a Claude Code session. That guard is an environment variable and a terminal check: it prevents accidents, it doesn't prove a person decided. Shows the scorecard, checks, sources, plan, agreement report and rule changes. Approving needs the checks' sha typed back. The decision is bound to the checks, plan, data, scorer commit, contract, models, run id and the exact view shown. |
| Scored once, after approval | [datasentry/final.py](datasentry/final.py) and [datasentry/score.py](datasentry/score.py) | The scorer refuses after-approval sets any other way |

## How it is evaluated

- **Development versus held-out.** The writer develops on a September 2026 sample. Held-out months were frozen in
  `heldout/MANIFEST*.json` before any run that used them. Yellow October is scored before the gate, so it isn't unseen.
  February 2025 (version 1) and June 2026 (version 2) are scored once, only after approval.
- **Seven deliberate failure cases,** scripted with no model calls
  ([eval/failures/summary.json](eval/failures/summary.json)):
  - a prompt injection in the docs;
  - a held-out path in a tool argument;
  - banned code;
  - a refused plan;
  - the budget;
  - scoring February before approval;
  - an approval whose checks changed afterwards.

  There's also a live injection run.
- **A controlled failure:** predicted in [packet/06-premortem.md](packet/06-premortem.md) and triggered on purpose
  (`runs/2026-12-17_194130_controlled-failure`), but it didn't fail as predicted. The premortem expected the planner to
  mark negative fares "not applicable" and frozen October to catch the miss. Instead the planner planted negative fares,
  the writer allowed them, and the development harness caught it (14/18). The reviewed rerun that Ethan approved changed
  three things at once (the original clean copy, the defect categories added to the writer's prompt, and the contract),
  so it can't show which change fixed it.
- **Honest limits:** [CONTRACT.md](CONTRACT.md) section 16, the known limits below, and the audit note.

## The packet

| Document | File |
|---|---|
| brief | [packet/01-brief.md](packet/01-brief.md) |
| data boundary | [packet/02-data-boundary.md](packet/02-data-boundary.md) |
| action-surface map | [packet/03-action-surface-map.md](packet/03-action-surface-map.md) |
| plan | [packet/04-plan.md](packet/04-plan.md) |
| gates | [packet/05-gates.md](packet/05-gates.md) |
| premortem | [packet/06-premortem.md](packet/06-premortem.md) |
| evidence | [packet/07-evidence.md](packet/07-evidence.md) |
| artifact | [packet/08-artifact.md](packet/08-artifact.md) |
| audit note | [packet/09-audit-note.md](packet/09-audit-note.md) |
| transfer reflection | [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) |

**The three devices:**
- **The gate:** [CONTRACT.md](CONTRACT.md) and the tests written before the code.
- **The sign-off:** [SIGNOFF.md](SIGNOFF.md).
- **The driver's seat:** [DRIVERS-SEAT.md](DRIVERS-SEAT.md), saying what Claude did and what Ethan did.

**Also:**
- [STRANGER-RUN.md](STRANGER-RUN.md), [SOURCES.md](SOURCES.md) and [FRICTIONAL.md](FRICTIONAL.md);
- [REQUIREMENTS-MAP.md](REQUIREMENTS-MAP.md): every graded line, and where it is met;
- Ethan's decisions and predictions, in [packet/](packet/).

## Changed since the October pitch

**The October pitch** (2026-10-14, revised 2026-10-25) was one Claude session, given only column names and types,
writing checks over two rounds, scored against five fixed defect types. That first piece is still here:
- `run_all.sh`, `score_round.sh` and `claude-checks/`;
- [results/2026-10-25/](results/2026-10-25/), including the same rule run in dbt and Great Expectations for comparison.

**What changed:**
- **Two agents instead of one.** The planner now sets the exam from a fixed library of six defect kinds, a plan check
  reviews it, and the writer never sees it.
- **Tools, with a permission policy in code,** instead of text-only replies: column profiles, documentation search,
  and a development scorer that reports clean-copy results only.
- **A contract, a budget, a stop point and a human gate** bound to what Ethan saw, with held-out results scored once
  after approval.
- **Held-out months frozen in advance,** seven failure cases, a controlled failure, and a run report generated from the
  records.
- **Version 2** (2026-12-18): stricter rules for which rows count as good, a fresh unseen month, a headroom and date
  rule, comments required on every rule, and a pause at the stop point.

**Still out of scope, as in October:** orchestration, dashboards, and tables other than NYC taxi.

## Known limits

- **One month, one sample.** June shows the approved checks held on that month. yellow-v2-2's 100-mile limit is below
  the 200 miles the cleaning rules allow, so another sample could flag a good long trip.
- **The headroom rule became a target.** Green's writer and the experiment's writer set limits from the rule's own
  arithmetic (for example 80.1 × 1.25), and only Ethan's gate criteria caught it. The experiment's 60-mile limit flagged
  two good October trips.
- **Version 2's experiment isn't hint-free.** The version 2 rules in every writer prompt mention upper limits.
- **The constants gap,** found in yellow-v2-2 and fixed before yellow-v2-3. Limits written as top-level constants weren't
  read by the rule or the citation check, so yellow-v2-2's gate view listed 3 untraced thresholds and said "no date
  bound". Under the fixed code the same checks show 7 untraced thresholds (its four date limits added) and 4 date-window
  notices, none of them a fitted window; the deferred runs' views showed such items. Ethan approved yellow-v2-2 on the
  incomplete view. The approval still counts because `limits.py` and `cite.py` aren't among the files an approval is
  tied to, and June can't be scored again. Its limits do comply with the rule.
- **The citation check can't judge reasoning,** only whether a number appears in a cited passage or a profile.
- **Both agents are Claude,** and the feedback can only report false alarms, never a missed defect.
- **Version 1's documented scorer gap is fixed in version 2's scorer.** An after-approval clean copy could be scored
  with another planted folder before approval. Version 1's approval no longer counts, as expected, because the contract
  and the scorer changed.

**Found by the independent review** (2026-12-20; findings and Ethan's rulings in the audit note):
- **The code policy was a deny-list (fixed after the review, commit `818b6e86`; every run used the earlier code).** The
  writer's checks could call numpy and pandas functions it didn't block (for example `np.fromfile` or `pd.io.common`),
  so in principle they could read a file such as a held-out answer key and return its contents through
  `read_dev_report`. The reviewer reproduced this in a scratch copy. None of the 21 recorded `checks.py` files uses such
  a call. The fix is a second guard after `check_policy()`, an allow-list, in `write_checks` and the clean-copy
  feedback; `PROTECTED` now also covers `gate.py`, `final.py` and `approved/`. `loop.py` is unchanged, so the approval
  still counts, and replays of the recorded runs give the same checks. The scorer (`score.py`) still applies only
  `check_policy()`; checks reach it only through `write_checks`.
- **The headroom and date rule reads only plain numbers, top-level constants and `Timestamp` strings.** A limit written
  as an expression (`46.0 * 1`, `np.float64(46.0)`, `pd.to_datetime(...)`) gets no refusal and no gate warning.
- **The test for "never report a number not in a recorded file" is weak.** It checks only that each number appears
  somewhere in the source files, so it would miss a wrong cell. The run report is generated from the records by code.
- **Budget stops are partly unenforced.** A planner timeout doesn't stop the run, and the 60-minute wall clock is
  checked only before writer rounds. Neither path has a test.
- **The gate and "scored once" protect against accidents, not against someone at the keyboard.** `--verify` doesn't
  check the saved view file, deleting a result file would allow scoring again, and `--diagnose` needs no approval.

## Demo

The recording, narrated by Ethan (4 min 17 s), shows a live run in a throwaway clone, where the loop, tools and gate
live, the gate opened and decided in his own terminal, and the scorer refusing to score June a second time.

- **File:** `Gomes_Ethan_INFO7375_FinalProject_demo.mp4` (kept out of git; included in the Canvas zip)
- **Link:** https://drive.google.com/file/d/1El2x7qA42elGTCq-sdoT3tI-hoXejBCg/view?usp=sharing
- **SHA-256:** `3bc6aaca18866305822b34d3116cbd0402d19bd277fde647a95e20a2ed75fbe4`

Check a downloaded copy with `shasum -a 256 Gomes_Ethan_INFO7375_FinalProject_demo.mp4`.

## Data and privacy

- **Only public data:** NYC TLC trip records and their public documentation, downloaded from nyc.gov.
- **Nothing private is committed:** no personal data, no credentials, and no transcripts of Ethan's conversations with
  Claude Code.
- **The run records include each agent's own session output** (its tool calls and replies), with this machine's home
  folder replaced by `~`.

Details: [packet/02-data-boundary.md](packet/02-data-boundary.md).

## Who did what

- **Ethan:** wrote the contract, every decision and prediction, and his packet documents; ran every live run except the wiring check (a connection check Claude ran at his request);
  made every gate decision.
- **Claude Code (Claude Opus 5.5):** wrote the code and the tests from the contract, tests first. It also drafted the
  data boundary, action-surface map, evidence and artifact documents for Ethan to check.

Details: [DRIVERS-SEAT.md](DRIVERS-SEAT.md) and [SOURCES.md](SOURCES.md). In this repository every commit shows Ethan as
its author. The ones that end with a `Co-Authored-By: Claude` line are Claude's.
