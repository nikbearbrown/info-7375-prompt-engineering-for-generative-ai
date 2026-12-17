# README Checker

**Lavanya R · INFO 7375 Final Project · Fall 2026**

> DRAFT (skeleton written by Claude on 2026-12-16). Sections marked **[Lavanya R writes]** are left
> for the author's own words. Everything under "What ran" is limited to runs that exist in `out/`
> or `evidence/` with that date.

## What it is

**[Lavanya R writes]** One paragraph: the need, who it is for, and what it is not for.

Short version of what the code does: the README Checker reads a project's README, has Claude list
the setup steps (the code checks each one against the README line it cites), shows a person a gate
screen of exactly what will run, and only after approval runs the steps one by one in a throwaway
Docker container with no internet. Every step gets a receipt (command, README line, exit code,
output). Claude judges only the failed steps, and the code checks Claude's quote against the
receipt before a "fail" counts. It reports. It never fixes the README.

## How it changed since the October pitch

**[Lavanya R writes]** At least: one container per README run instead of one per step
(`notes/2026-12-15-container-decision.md`), the narrowed scope, the batch gate
(`notes/2026-12-15-fixture-plan-v1.md`, section 2).

## Language and toolchain

| Tool | Version used | Needed for |
|---|---|---|
| Python | 3.11.5 (standard library only, no `pip install` needed) | everything |
| Docker Desktop | 29.1.2 | the sandbox and the local package index |
| Docker image `python:3.11-slim` | pip 24.0 inside | every sandbox and the index |
| Claude Code CLI (`claude -p`) | 2.1.312, model `claude-opus-5-5`, signed in | step listing and judging failed steps |
| macOS on Apple silicon (arm64) | Darwin 25.5.0 | where it was built; other systems not tried |

## Commands, from a fresh clone

```bash
cd fall-2026/lavanya-r/final-project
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
| Independent check on Claude | `checker/verdicts.py` `decide`: quote must appear in the receipt; a network signal overrides Claude's "fail" |

## What ran (dated)

- 2026-12-15: first gated run on `fixtures/smoke`: approved at the gate by Lavanya R, steps 1–2
  pass, step 3 fail with Claude's quote found in the receipt; 2 of 40 Claude calls; 5.06 s
  (`out/smoke-gate-2026-12-15/report.md`, `evidence/gate/2026-12-15-smoke-decide-terminal.txt`).
- Test runs are saved in `evidence/test-runs/` with their dates.

## What has not run yet

- The dev-and-failure batch, the controlled failure, the held-out batch, the baseline on any
  fixture set, and scoring. The answer key (`eval/answer-key.json`) is a draft and not locked.
- Any system other than macOS on Apple silicon.
