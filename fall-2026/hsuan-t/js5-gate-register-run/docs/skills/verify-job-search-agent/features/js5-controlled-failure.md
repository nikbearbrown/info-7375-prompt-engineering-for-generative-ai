# JS5 controlled failure

## Sub-features

- `failure/PREDICTION.md` (committed first, never edited afterwards): the failure planted in `gate/screen.py` and the independent check, `skip-rate` in `verify_checks.py`, that catches it.
- `failure/controlled_failure.py <out> <scratch>`: in a scratch copy, switches off the location/authorization rule of `gate/screen.py`, runs the eval, runs the skip-rate check, restores the screen and rechecks. Writes `01-trigger.txt`, `02-caught.txt`, `03-recheck.txt`.
- The committed evidence: `fall-2026/hsuan-t/js5-gate-register-run/failure/evidence/01-trigger.txt`, `02-caught.txt`, `03-recheck.txt`. Line 1 of each is `SEEDED <UTC time>`; line 2 of `01-trigger.txt` is the last commit of `failure/PREDICTION.md` when the failure was triggered.
- `check_order.py`'s `prediction-before-trigger` line: PASS only when that recorded commit exists, differs from the first commit under `failure/evidence/` and is its ancestor; FAIL (exit 1) otherwise; PENDING while no evidence is committed.
- `tests/test_controlled_failure.py`: replays the planted and fixed runs from `tests/fixtures/controlled_failure/` (skip-rate FAIL, then PASS), proves with `ast` that the check never imports `gate.screen`, and `test_prediction_still_names_both_modules` keeps the prediction's two sections non-empty and naming a module path.

## How to get to it (user POV)

From the repository root, read the committed evidence, ask `check_order.py` whether the prediction came first, or replay the whole failure into a run folder of your own.

## Driving it

Preconditions: a clone of the repository with its git history; see `docs/skills/verify-job-search-agent/SKILL.md` `## Launch`. No network. `<run>` is a folder you type literally, e.g. `.verify-runs/run-1`; it must not exist yet.

- Order check: `python fall-2026/hsuan-t/js5-gate-register-run/check_order.py` — prints `order: PASS` and `prediction-before-trigger: PASS`, exit 0.
- Read the trigger: `cat fall-2026/hsuan-t/js5-gate-register-run/failure/evidence/01-trigger.txt` — line 1 `SEEDED <UTC time>`, line 2 a 40-character commit; e05 and e06 are `keep` though expected `skip`; `skip rate: 4/8 = 0.50`.
- Read the catch: `cat fall-2026/hsuan-t/js5-gate-register-run/failure/evidence/02-caught.txt` — `skip-rate: FAIL`, must-skip postings e05 and e06 kept, `exit 1`; no `skip-rate: PASS`.
- Read the recheck: `cat fall-2026/hsuan-t/js5-gate-register-run/failure/evidence/03-recheck.txt` — `skip rate: 6/8 = 0.75`, `skip-rate: PASS`, `exit 0`; no `skip-rate: FAIL`.
- Replay it yourself: `python fall-2026/hsuan-t/js5-gate-register-run/failure/controlled_failure.py <run>/evidence <run>/scratch` — writes the same three files into `<run>/evidence` with the same `skip-rate: FAIL` then `skip-rate: PASS`; the repository's own `gate/screen.py` and `runs/` stay unchanged.
- Tests: `python -m pytest -q fall-2026/hsuan-t/js5-gate-register-run/tests/test_controlled_failure.py` — all pass.

## Gotchas

- Never pass `fall-2026/hsuan-t/js5-gate-register-run/failure/evidence` as `<out>` when replaying: that rewrites the committed evidence with new times (line 2 would still be the prediction commit, but it is no longer the run that was committed).
- `prediction-before-trigger` reads git history, so it needs a real clone, not an exported copy.
- The planted rate (0.50) still clears the threshold on purpose: only the hand-written labels in `eval/postings.jsonl` catch it.

## Code

`fall-2026/hsuan-t/js5-gate-register-run/failure/controlled_failure.py`, `check_order.py`, `verify_checks.py`, `tests/test_controlled_failure.py`, `tests/fixtures/controlled_failure/`.
