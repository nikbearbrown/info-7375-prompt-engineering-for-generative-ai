# Verification

What was checked, how, and what came out. Written by Claude on 2026-12-13 from checks run that day, or
from saved results with their dates. The December 20 follow-up appears below.

## Check 1: clean-machine install and tests (2026-12-13)

**Candidate:** commit `4778643` plus the uncommitted Frictional fixes of 2026-12-13 (working directory).

**Input sources:** the repository only. No API keys in the container, so the rules planner and the SYNTHETIC fixtures
(`fixtures/boston-lax/`) are used; live sources and Claude are not called by the tests.

**Environment and exact commands:** Frictional `--run` in Docker 28.1.1, image `python:3.12-slim`, spec
`frictional-run.json`, commands copied from README.md lines 46, 54 and 64:
`cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then
`cd backend && .venv/bin/python -m unittest discover -s tests -v`, then the server, probed at `/api/health`.

**Acceptance criteria:** install exits 0; every test passes; the server answers.

**Expected result:** pass (the same suite passed on this Mac the same day).

**Observed result:** setup passed, 75 tests ran, OK, serve passed. Records: Frictional's `run/receipt.json` and `run/logs/`.

**Checks that failed and the subsequent revision:** none in this run. The first audit that day (no `--run`) found the
README had no Install heading with commands; the README was restructured, then this run used its commands.

**Remaining limits:** the frontend was not built in the container (the image has no Node). It was checked on this Mac
the same day: `npx tsc --noEmit` and `npx eslint app` in `frontend/`, both clean. Docker images in `docker-compose.yml`
and the GitHub Actions CI have still not been run.

## Check 2: plan and edit quality (eval, 2026-12-10)

**Candidate:** commit `1fc2b76`.

**Input sources:** 6 dev cases and 4 held-out cases (`eval/dev/cases.json`, `eval/heldout/cases.json`). The held-out
file was hashed and committed alone before any run (`035a519`, `eval/heldout/SEAL.md`).

**Environment and exact commands:** `backend/.venv/bin/python eval/run_eval.py dev` and `... heldout`, model
`claude-haiku-5-5`, live sources with saved snapshots.

**Acceptance criteria:** scored only by plain code: 0 validator errors, no place or price missing from the sources,
notable events scheduled when they fit, and an edit that changes only the requested day.

**Expected result:**

**Observed result:** held-out: agent 4/4 plans with 0 check errors, baseline 3/4, rules 3/4; baseline invented 2 places
and 1 price; every system's edits changed only the requested day. Full table: `eval/README.md`.

**Checks that failed and the subsequent revision:** dev run 1 found 4 problems in Waypoint (over-budget loop, skipped
festival, empty GSA key, an edit that added a stop to a "more relaxed" day); the first three were fixed before held-out.
Held-out found the impossible Boston→Lisbon drive; fixed afterwards, and held-out was not re-run. Failure list:
`eval/failures/README.md`.

**Shared assumptions and common errors:** Claude wrote the held-out cases, after the planner had been tuned on the dev
cities, so they are not independent of the builder. 4 held-out cases is a small sample.

**Remaining limits:** an edit can make a day busier while passing every check (F11); only the person at the gate sees it.

## Check 3: the gate and enforced edit checks (2026-12-10)

**Candidate:** commit `4afcf23`.

**Input sources:** unit tests with a SYNTHETIC plan.

**Environment and exact commands:** `cd backend && .venv/bin/python -m unittest tests.test_backend -v` (tests
`ControlledFailure`).

**Acceptance criteria:** an edit that changes another day never opens a gate, and approval re-runs the checks.

**Expected result:** pass.

**Observed result:** pass (and again in Check 1).

**Checks that failed and the subsequent revision:** building this test found that check errors were shown but not
enforced; enforcement was added in the same commit.

## December 20 follow-up

The [December 15 browser run](packet/evidence.md) caught the injected change to day 1 before a gate opened. On a separate trip, Smit [approved a day 2 edit](evidence/2026-12-18-gate.jsonl) on December 18. The backend suite passed all 88 tests on December 20 with `cd backend && .venv/bin/python -m unittest discover -s tests`.

## Sign-off decision

**Public release withheld.** Keep the local demo. The [audit note](packet/audit-note.md) explains the setup issue and the limits of the price and identity checks.

**Reviewer** — No independent human release sign-off recorded.

**Handoff owner** — Smit Patel
