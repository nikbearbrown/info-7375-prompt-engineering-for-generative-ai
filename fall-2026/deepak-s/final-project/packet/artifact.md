# Artifact

INFO 7375 final project packet, document 8 of 10. It describes branch `final/info7375`.
Started Dec 17, 2026 with the spec of `make final-verify` (step 7). The rest was written by
Claude Code and first committed on Dec 19, 2026 (`27aedc2`); every claim, version and command was checked against the files and
the command output on Dec 19, 2026. How to rebuild and recheck the system:
the toolchain, the one command, every command, and what needs a key or a phone.

Related: [evidence.md](evidence.md) (results of each command), [plan.md](plan.md).

## The one command

From the repository root, after `make install`:

```
make final-verify
```

Offline, no key, no phone, nothing spent. It runs the seven steps below and writes one summary
table and a raw log per step to `packet/evidence/raw/`. The e2e steps need Google Chrome and are
reported as skipped without it.

## Toolchain

Version output on Deepak's Mac, Dec 19, 2026 (macOS 26.6.2, arm64), each from the command named
(raw: [`evidence/raw/2026-12-19-toolchain-versions.txt`](evidence/raw/2026-12-19-toolchain-versions.txt)):

| Tool | Command | Output |
|---|---|---|
| Python for the API | `cd services/api && uv run python --version` | `Python 3.11.14` (pinned: `requires-python = "==3.11.*"`, `services/api/pyproject.toml:6`) |
| Python for `scripts/` | `python3 --version` | `Python 3.15.0` |
| uv | `uv --version` | `uv 0.11.29 (Homebrew 2026-07-15 aarch64-apple-darwin)` |
| pytest | `uv run pytest --version` | `pytest 9.1.1` |
| ruff | `uv run ruff --version` | `ruff 0.17.2` |
| mypy | `uv run mypy --version` | `mypy 2.4.0 (compiled: yes)` |
| Node | `node --version` | `v24.21.0` (CI uses Node 24, `.github/workflows/tests.yml:38`) |
| npm | `npm --version` | `11.19.0` |
| vitest | `npx vitest --version` | `vitest/5.0.5 darwin-arm64 node-v24.21.0` |
| TypeScript | `npx tsc --version` | `Version 6.0.3` |
| ESLint | `npx eslint --version` | `v10.13.0` |
| Vite | `npx vite --version` | `vite/8.3.7 darwin-arm64 node-v24.21.0` (after the upgrade in `249d625`) |
| liblouis | `lou_translate --version` | `lou_translate (Liblouis) 3.39.0` |
| git | `git --version` | `git version 2.51.2` |
| make | `make --version` | `GNU Make 3.81` |
| Google Chrome (e2e only) | `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --version` | `Google Chrome 159.0.8154.110` |

Python packages are pinned in `services/api/uv.lock`, and JavaScript packages in
`apps/web/package-lock.json`.

## Every command

| Command | What it does | Key | Phone | Network | Cost |
|---|---|---|---|---|---|
| `make install` | checks liblouis, then `uv sync` and `npm ci` | no | no | yes, package downloads | $0 |
| `make final-verify` | the seven checks below | no | no | no | $0 |
| `make check` | pytest, vitest, ruff, eslint, mypy, tsc (what the pre-commit hook runs) | no | no | no | $0 |
| `make test` (`make test-api` and `make test-web`), `make lint`, `make typecheck` | the parts of `make check` | no | no | no | $0 |
| `make eval` | the plan and question evals on replay; fails if one no longer reproduces | no | no | no | $0 |
| `make heldout` | the frozen deterministic held-out cases | no | no | no | $0 |
| `make controlled-failure` | the stale-check failure and its recovery, on mock replays ([pre-mortem.md](pre-mortem.md)) | no | no | no | $0 |
| `make demo-sheets` | publishes the heart and the brain into `data/` in mock mode | no | no | no | $0 |
| `MOCK_META=1 make dev` | the API and the web app on the recorded answers, on this machine | no | no | no | $0 |
| `make demo-mock` | the API on the recorded answers, the phone's HTTPS server on the LAN and the Gate B page (`scripts/demo.sh`); needs the phone certificate from `npm run cert:phone` (`scripts/demo.sh:21`) | no | yes | LAN only | $0 |
| `make dev`, `make api`, `make web` | the API on :8000 and the web app on :5173 | for live calls only | no | for live calls only | per call |
| `make synthetic-sheet` | the synthetic figure through S3 to S5 into `data/synthetic/` | no | no | no | $0 |
| `make preflight` | OK or FAIL per check before a demo. It checks that the key file exists, is set and is git-ignored, but makes no call | the file must exist to pass | no | yes, for its CI and push checks | $0 |
| `PREFLIGHT=--live make preflight` | adds one live call per Meta model | yes | no | yes | one call per model, each in the ledger |
| `PREFLIGHT=--log make preflight` | also saves the output, with the home path, host name and LAN addresses replaced, to `packet/evidence/raw/<date>-<commit>-preflight.txt` (`scripts/redact.py`) | the file must exist to pass | no | yes, as `make preflight` | $0 |
| `make demo-live` | the API live (`LIVE=1`), the phone's HTTPS server and the Gate B page (`scripts/demo.sh`) | yes | yes | yes | per call |
| `make results` | the phone measurements into `eval/gate-b/RESULTS.md` and the README | no | no (reads saved files) | no | $0 |
| `uv run apps/web/e2e/explore_e2e.py`, `fix_e2e.py`, `plan_e2e.py`, `ask_e2e.py` | headless Chrome on the mock API | no | no | no | $0 |
| `uv run spikes/tracking/e2e_check.py session` | the touch test with scripted hands | no | no | no | $0 |
| `cd services/api && uv run python -m app.meta.plan_eval` | the plan eval from recordings | no | no | no | $0 |
| `cd services/api && uv run python -m app.meta.qa_eval` | the question eval on replay | no | no | no | $0 |
| `caffeinate -i env LIVE=1 META_RECORD=qa uv run python -m app.meta.qa_eval --live` | the question eval live | yes | no | yes | per call |
| `caffeinate -i env LIVE=1 uv run python -m app.pipeline.runner FILE` | one figure through the pipeline live | yes | no | yes | per call |
| `PYTHONPATH=. uv run python ../../eval/heldout/run_live.py run OUT` (from `services/api`, with `LIVE=1`) | the 15 live held-out questions | yes | no | yes | $0.117521 on Dec 18, 2026 (`evidence.md`) |
| `PYTHONPATH=. uv run python ../../eval/heldout/run_live.py score OUT` (from `services/api`) | scores a saved live run against the frozen expectations (`eval/heldout/run_live.py:15`) | no | no | no | $0 |
| `cd apps/web && npm run cert:phone`, then `npm run dev:phone` | an mkcert certificate for the LAN, then Vite over HTTPS for the iPhone | no | yes | LAN only | $0 |
| `sh scripts/install-hooks.sh` | installs the pre-commit hook, once per clone | no | no | no | $0 |
| `python3 scripts/tracker.py show` and its subcommands | the project tracker | no | no | no | $0 |

A key means `services/api/.env` with the Meta API key, and `LIVE=1` in the environment. Every
live call goes through the permission table, the budget stop and the ledger
([action-surface-map.md](action-surface-map.md)). Wrap every live run in `caffeinate -i`.

## Known platform issues

- On Linux the Commons brain does not replay: its normalized image comes out with other pixels
  there (figure id `589f2a96` in a `python:3.11-slim` container against `046e94d4` on the Mac,
  checked Nov 3, 2026), so no recording of it matches. The heart replays on both
  (`services/api/tests/recorded_png.py:1-12` and `:25-31`; `README.md`, "The one command"). The tests that
  need it are skipped on Linux, and CI runs on Linux, so those tests run only on the Mac, in the
  pre-commit hook. The held-out live questions on the brain were run on the Mac.
- `make final-verify`, the e2e scripts and the held-out runner were run on macOS only. No
  Linux or Windows run is recorded for them.

## `make final-verify` (spec, Dec 17, 2026)

One command, run from the repository root, that checks offline what this packet says can be
rerun. It runs every step below in order, even after a failure, so one run shows every result.

1. **`make check`**: pytest, vitest, ruff, eslint, mypy and tsc, as the pre-commit hook runs
   them.
2. **`make eval`**: the plan and question evals on replay. On a fresh clone the question eval's
   sheets are not in `data/`, so `make eval` runs `make demo-sheets` itself first (mock mode, no
   network, nothing spent) and says so. `make eval` fails when a replay suite did not run or
   no longer reproduces. Before this change it exited 0 with "did not run" in its table.
3. **`make heldout`** (added Dec 18, 2026, Deepak's decision, tracker rev 554): the frozen
   deterministic held-out cases in `eval/heldout/deterministic-cases.md`, offline, on the mock
   client, through `eval/heldout/run_deterministic.py` and `eval/heldout/intents.heldout.test.ts`.
   It fails unless the only cases that miss their frozen expectation are the two recorded in
   `packet/evidence.md` (H-PB-4 and H-PB-8). The held-out test file is not part of `make check`.
   The live held-out questions are not run here.
4. **The four e2e scripts** (`plan_e2e`, `fix_e2e`, `ask_e2e`, `explore_e2e`) in headless
   Google Chrome on the mock API, when Chrome is installed. Without Chrome each is reported as
   skipped, which is not a failure.
5. **The course packet validator** on `packet/`: `scripts/course_packet_validator.py`, a copy
   of the course repository's `lessons/15-supervised-capstone/code/main.py` at commit
   `fa20c7084368105133747b5e04375b6d5ac1ee7b`, logic unchanged, with its source URL and that
   commit in a header comment. It fails while any of its ten documents is missing from
   `packet/` or holds fewer than 40 characters. At the step 7 run on Dec 17, 2026 it failed,
   as expected: `brief.md`, `data-boundary.md`, `pre-mortem.md`, `audit-note.md` and
   `transfer-reflection.md` did not exist, and no placeholder was made for them. Since Dec 18,
   2026 all ten exist; the draft guard below fails on each one that still starts with the DRAFT
   line.
6. **The draft guard** (added Dec 17, 2026, Deepak's decision): it fails while any of the ten
   packet documents still starts with the line "DRAFT, not final", and names each one. A
   missing document is the validator's to report.
7. **The link checker**, `scripts/check_links.py`: every relative link in `README.md` and in
   `packet/` (raw evidence apart) must name a file or folder in the repository, and a `#anchor`
   must name a heading of the Markdown file it points to. External links are listed, not
   fetched.

**Logs.** Each step's raw output goes to
`packet/evidence/raw/<date>-<short commit>-final-verify-<step>.txt`. The short commit comes
from git, with `-dirty` added when the working tree has uncommitted changes. Each log starts
with the line "Raw output; local home path replaced with ~, host name with `<host name>` and LAN
addresses with `<LAN address>` on <date>.", then the command, its exit status and its time. The
home path, this machine's host names and its LAN addresses are replaced throughout
(`scripts/redact.py`). The summary table is saved as `...-final-verify-summary.txt`.

**Result.** One summary table: step, result (pass, FAIL or skipped), seconds, log. The command
exits non-zero when any step fails.

**Offline.** `LIVE` is unset for every step and `UV_OFFLINE=1` is set, so no step makes a live
Meta call and uv fetches nothing. The e2e scripts and `make eval` use the mock API.

**Not in scope.** Live calls, the phone, Gate B, and installing dependencies (`uv sync` and
`npm ci` come before, as in the README).
