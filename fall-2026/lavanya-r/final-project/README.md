# README Checker

**Lavanya R · INFO 7375 Final Project · Fall 2026**

> The first paragraph of "What it is" and the "How it changed" section are the author's own words. Everything under "What ran" is
> limited to runs that exist in `out/` or `evidence/` with that date.

**Results in one line:** on 10 held-out fixtures, run once, the checker caught 5 of 5 planted problems with
0 false alarms, and so did a naive baseline. The checker differs from the baseline only where the cause
matters (an outage, `sudo`, missing promised output): 4 of 4 vs 1 of 4. Details: [eval/RESULTS.md](eval/RESULTS.md).

## What it is

When setup instructions are incomplete or wrong, new developers can get stuck before they can run a project. The README Checker helps README authors and developers find those problems. Claude lists the setup steps, and the checker shows the commands for a person to approve before running them in a throwaway Docker container. The report links verdicts to README lines and receipts so readers can see what happened. The checker does not fix the README or decide whether to deploy the project. This evaluation uses synthetic Python fixtures.

Short version of what the code does: the README Checker reads a project's README, has Claude list
the setup steps (the code checks each one against the README line it cites), shows a person a gate
screen of exactly what will run, and only after approval runs the steps one by one in a throwaway
Docker container with no internet. Every step gets a receipt (command, README line, exit code,
output). Claude judges only the failed steps, and the code checks Claude's quote against the
receipt before a "fail" counts. It reports. It never fixes the README.

## How it changed since the October pitch

I chose one throwaway container per README run instead of one per step so files and installed dependencies carry forward. I narrowed the evaluation to Python fixtures using a local package index. I also changed the gate to allow one approval for a reviewed batch, with a separate container and budget for each fixture.

Decisions: [container](notes/2026-12-15-container-decision.md), [fixture plan and batch gate](notes/2026-12-15-fixture-plan-v1.md) (section 2).

## Language and toolchain

| Tool | Version used | Needed for |
|---|---|---|
| Python 3 | 3.11.5 (standard library only, no `pip install` needed); the non-Docker tests also passed on 3.9 on 2026-12-20, the full suite only on 3.11 | everything |
| Docker Desktop | 29.1.2 | the sandbox and the local package index |
| Docker image `python:3.11-slim` | pip 24.0 inside | every sandbox and the index |
| Claude Code CLI (`claude -p`) | 2.1.312, model `claude-opus-5-5`, signed in | step listing and judging failed steps |
| macOS on Apple silicon (arm64) | Darwin 25.5.0 | where it was built; other systems not tried |

## Commands, from a fresh clone

Before you start: install git, Python 3 and Docker Desktop, and **start Docker Desktop**. The three
`plan` / `decide` / `run` commands also need the Claude Code CLI installed and signed in (`claude --version`
should print a version). Everything else (tests, replay, seal check, baseline, scoring) works without Claude.

**Without Docker** (found in the stranger run, 2026-12-20): the tests still run, with the 16 Docker tests reported as
skipped; the seal check, the replay, scoring a saved run (for example
`python3 -m checker.score eval/answer-key.json out/heldout-2026-12-20 --label checker`, whose dev and failure
rows then read "missing" because that folder holds only the held-out run) and `plan` / `decide` also work.
`run`, `run-batch` and the baseline need Docker.

Get only this project folder from the course repository (a sparse clone, so the rest of the course is not downloaded):

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
```

```bash
cd info-7375-prompt-engineering-for-generative-ai
```

Keep line endings as they are in the repository (otherwise Windows rewrites them and the seal check reports changes):

```bash
git config core.autocrlf false
```

```bash
git sparse-checkout set fall-2026/lavanya-r/final-project
```

```bash
cd fall-2026/lavanya-r/final-project
```

**On Windows** (added 2026-12-20 after the stranger run; the author has not run it on Windows): use PowerShell and
run each command on its own line, as above (older PowerShell rejects `&&`). Type `python` wherever a command says
`python3` if `python3` is not found. Before the Python commands, set UTF-8 mode so files are read and written as UTF-8:

```powershell
$env:PYTHONUTF8=1
```

```bash
docker pull python:3.11-slim
```

Tests (Docker must be running; the Docker tests say SKIPPED, not passed, when it is not):

```bash
python3 -m unittest discover -s tests -t .
```

Check one README (three commands; the middle one is the human gate and must be typed by a person):

```bash
python3 -m checker plan fixtures/smoke --out out/my-run
```

```bash
python3 -m checker decide out/my-run
```

```bash
python3 -m checker run out/my-run
```

Check a batch of fixtures behind one gate screen:

```bash
python3 -m checker plan-batch eval/batches/dev-and-failure.json --out out/dev-run
```

```bash
python3 -m checker decide out/dev-run
```

```bash
python3 -m checker run-batch out/dev-run
```

Replay the controlled failure (SEEDED: a real saved receipt with a stand-in "fail" reply; no Docker, no Claude):

```bash
python3 -m checker.replay out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json --quote-contains "ERROR:" --out out/replay.json
```

Check that the held-out set is unchanged since it was sealed:

```bash
python3 -m checker.seal check
```

Baseline (runs every code-block command, flags the first failure; no Claude, no gate) and scoring:

```bash
python3 -m checker.baseline eval/batches/dev-and-failure.json --out out/dev-baseline
```

```bash
python3 -m checker.score eval/answer-key.json out/dev-run --label checker
```

## Where the agentic parts live

| Part | Where |
|---|---|
| Loop (observe, decide, act, record, stop) with a budget | `checker/loop.py` (`run_loop`, `Limits`: 20 steps, 40 Claude calls, 10 minutes) |
| Stop conditions decided by code, not by Claude | `checker/loop.py` stop reasons; Claude is only asked to judge a failed step |
| Tools and the permission policy enforced in code | `checker/sandbox.py` (container flags), `checker/verdicts.py` (`Policy`, `preflight`) |
| State | the container's working folder and exported variables carry between steps (`checker/sandbox.py`); every run writes `trace.jsonl`, receipts and `report.md` |
| Human gate bound to what the approver saw | `checker/gate.py`, `checker/batch.py`; the typed code is the first 8 characters of the screen's fingerprint |
| Independent check on Claude | `checker/verdicts.py` `decide`: quote must appear in the receipt; cited files must be in the file list; a network signal overrides Claude's "fail" |
| Memory and state across runs | none needed beyond each run's folder: every run starts from a clean container, and approvals are stored per run (`approval.json`) |

## What ran (dated)

- 2026-12-15: first gated run on `fixtures/smoke`: approved at the gate by Lavanya R, steps 1–2
  pass, step 3 fail with Claude's quote found in the receipt; 2 of 40 Claude calls; 5.06 s
  (`out/smoke-gate-2026-12-15/report.md`, `evidence/gate/2026-12-15-smoke-decide-terminal.txt`).
- 2026-12-19: first dev batch screen refused (`out/dev-2026-12-19/REFUSED.md`); prompt tuned on dev only.
- 2026-12-19: approved dev and failure batch, 10 fixtures, 32 s (`out/dev-2026-12-19-b/`): dev 1 of 3 caught, failure cases 4 of 4.
- 2026-12-19: controlled failure: seeded replay before and after the reviewed recovery, plus 5 real Claude
  judgments of the same receipt ([evidence/controlled-failure/](evidence/controlled-failure/README.md)).
- 2026-12-20: dev and failure rerun after tuning (`out/dev-2026-12-19-c/`): dev 3 of 3, failure 4 of 4, 0 false alarms.
- 2026-12-20: held-out batch, run once after tuning was frozen (`out/heldout-2026-12-20/`): 5 of 5, 0 false alarms.
- 2026-12-20: baseline on both sets (`out/baseline-*-2026-12-20/`): held-out 5 of 5, dev 2 of 3, failure 1 of 4.
- 2026-12-20: Windows partial stranger run by a friend (tests, seal check, replay, scoring; no Docker, no Claude Code); three README/code fixes followed ([STRANGER-RUN.md](STRANGER-RUN.md)).
- 2026-12-20: the demo run shown in the film, gated and approved by Lavanya R (`out/demo/`, [DEMO.md](DEMO.md)).
- Test runs are saved in `evidence/test-runs/` with their dates; latest: 130 tests OK on 2026-12-20 ([output](evidence/test-runs/2026-12-20-tests-after-seal-windows-fix.txt)).

## What did not run, or is not shown

- Any real README (all fixtures are synthetic Python projects), any other language or installer, any README that needs the internet.
- A README written to manipulate Claude (prompt injection): no such fixture was run.
- A full run (Docker sandbox, Claude steps, gate) on any system other than macOS on Apple silicon. On Windows only the partial stranger run happened, without Docker or Claude Code ([STRANGER-RUN.md](STRANGER-RUN.md)).
- Claude's verdicts were sampled once per held-out fixture; no rate is claimed.

## The packet

[brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface-map](packet/action-surface-map.md) ·
[plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) · [evidence](packet/evidence.md) ·
[artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md)

Also: [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) · [STRANGER-RUN.md](STRANGER-RUN.md) · [DEMO.md](DEMO.md)
