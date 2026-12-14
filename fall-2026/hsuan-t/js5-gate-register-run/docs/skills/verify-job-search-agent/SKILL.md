---
name: verify-job-search-agent
description: Operate and verify the job-search agent's JS4 workflow (`python -m job_agent.js4`, which checks Stripe and OpenAI job-board claims against saved responses and keeps versioned memory). Use it to run the real command on an isolated copy of the seed capture, check it is the right build, keep the command, output and run folder as proof, and clean up. Read before testing, debugging or demonstrating this project.
---
# Operate and verify the job-search agent (JS4)

Read this file once, then the feature index `docs/skills/verify-job-search-agent/features/README.md`,
then the page you need.

## Surface

- **Primary:** a command line, `python -m job_agent.js4 (--live | --seeded-from <capture>) [--state-dir <dir>] [--plant-summary <board>.<count>=<n>] [--unsafe-no-version-gate]`
  (`job_agent/js4/__main__.py`). It prints one line `<run folder>: <reason>` and exits 0 (finished),
  1 (error or refusal, e.g. `004 ...`) or 2 (incomplete / budget).
- **Output:** each run writes `runs/js4-<UTC stamp>/` (`summary.md`, `checks.json`, `claims.json`,
  `diff.json`, `trace.jsonl`, `raw/`, `detail/`) and updates memory in a state folder (`seen.json`,
  `notes.json`, `writes.jsonl`, `versions/`).
- **Report scripts** in `reports/` (e.g. `reports/js4_premortem_trigger.py`) wrap the same code.
- **Other surfaces:** the older JS2/JS3 agent `python -m job_agent`, an MCP server and the audit /
  shortlist report scripts; none are mapped yet (see the index).
- No UI, no server, nothing keeps running.

## Launch

The project's command writes into the repository's own `runs/` and `state/` (the submitted
evidence). The helper calls the same command line with its `paths` argument (the hook the
project's tests use) pointed at `<run>/out`, so nothing in the repository changes.

1. Setup (once per checkout, as the project does it): `python3 -m venv .venv`, then
   `.venv/bin/pip install -r requirements.txt` (`.venv/bin/pip` is not on the sandboxed reader's
   list: run it through the runner). JS4 itself uses only the Python 3.11 standard library, so
   the helper also works with any `python3` 3.11 or newer if that step was skipped.
2. Pick a new run folder under `.verify-runs/`, e.g. `.verify-runs/run-1`. Below, `<run>` stands for
   that folder: type its literal path in each command (a plain path, never a shell variable such as
   `$RUN`: a sandboxed agent's shell refuses those). `.verify-runs/` should be git-ignored.
3. `python3 docs/skills/verify-job-search-agent/scripts/js4-verify launch <run>` — checks Python
   ≥ 3.11, creates `<run>/out/{state,runs,evidence/raw}`, copies the seed capture
   `evidence/raw/2026-11-08T234257Z` into it and records the build. Ready = `"ok": true`.
   It refuses a run folder whose `out/` already exists.

Who runs this: a person or their own agent runs the commands as written. agent-loop's verify agent
works in a sandbox and is given a runner: nothing here starts a browser, server or socket, and the
mapped pages make no network request (SEEDED runs read the saved capture), so it runs every command
as written. `<run>` is the evidence folder the reader chooses; agent-loop passes one outside the
repository.

## Doctor

`python3 docs/skills/verify-job-search-agent/scripts/js4-verify doctor <run>` — read-only: the
seed copy exists in `<run>/out`, `job_agent/`, `data/` and `personas/` are the same build as at
launch (git tree hashes and no new uncommitted change), and `python -m job_agent.js4 --help`
answers as JS4. Add `--tests` to also run `tests/test_js4.py` with `.venv/bin/python -m pytest`;
when `.venv` has no pytest it says so under `notes` and still passes (see `## Limits`).
Run it before the first drive and whenever an output surprises you. There is no build output to
check: the code runs from source.

## Drive

| Command | What the user does |
|---|---|
| `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- <arguments>` | types `python -m job_agent.js4 <arguments>`, with `<run>/out` as the folder it reads and writes |
| `python3 docs/skills/verify-job-search-agent/scripts/js4-verify premortem <run> on\|off` | runs `reports/js4_premortem_trigger.py --gate on\|off` on a fresh scratch state |
| `python3 docs/skills/verify-job-search-agent/scripts/js4-verify show <run> <path>` | opens a file the run wrote, e.g. `runs/js4-<stamp>/summary.md` |

Inside `run`, relative paths resolve against `<run>/out`, so the README's arguments work as written:
`--seeded-from evidence/raw/2026-11-08T234257Z`, `--state-dir state/js4-scratch/<name>`.
The printed run folder is an absolute path ending in `out/runs/js4-<stamp>`; use the
`runs/js4-<stamp>` part with `show`. The feature pages give exact inputs and expected results.

### JS5 checks

`python fall-2026/hsuan-t/js5-gate-register-run/verify.py` (from the repository root, no `<run>`
folder needed: it only reads the repository and runs pytest) prints one line
`<name>: PASS|FAIL|PENDING` per check and `xfail: N` last; details go to stderr. Exit 0 = all
PASS, 1 = some FAIL, 2 = nothing failed but some check is PENDING (not built yet). The C1 order
check alone: `python fall-2026/hsuan-t/js5-gate-register-run/check_order.py`. Page:
`docs/skills/verify-job-search-agent/features/js5-verify.md`.

## Evidence

- Every `launch`, `doctor`, `run`, `premortem` and `cleanup` is appended to
  `<run>/evidence/actions.jsonl` (command, stdout, stderr, exit code).
- Each product run's own folder (`summary.md`, `checks.json`, `trace.jsonl`, ...) is the main proof;
  cleanup copies `<run>/out/runs/` to `<run>/evidence/runs/`.
- A proof is the command and its full result: compare the printed reason exactly, the exit code,
  and the named line in `summary.md`. Use medium `text` for an evidence card; no video.

## Cleanup

`python3 docs/skills/verify-job-search-agent/scripts/js4-verify cleanup <run>` — copies
`<run>/out/runs` to `<run>/evidence/runs`, deletes `<run>/out` (seed copy and state) and
`instance.json`, keeps `<run>/evidence/`. Nothing keeps running, so there is no process to stop.
Run it after every attempt, also a failed one; then `ls <run>/evidence`.

## Helpers

- `docs/skills/verify-job-search-agent/scripts/js4-verify` — executable, Python standard library
  only; finds the repository root by looking upward for `.git`. Usage above and in its first lines.
  Run it as `python3 <path>` (works for every reader) or directly by its path.

## Limits

Failures that were there before onboarding:

- None known. The project's tests (`.venv/bin/python -m pytest -q`) could not run at onboarding:
  `requirements.txt` (the setup used here) does not install pytest; the README installs
  `requirements-dev.txt` instead. `doctor --tests` therefore skips them unless pytest is in `.venv`.

Other limits of this guide:

- `--live` needs network access to `boards-api.greenhouse.io` and `api.ashbyhq.com` and gives
  different numbers each day; it is not mapped yet.
- The helper's `run` sets the product's `paths` argument from outside (`functools.partial` on
  `job_agent.js4.__main__.run`); if `run()` stops accepting `paths`, the helper breaks, not the product.
