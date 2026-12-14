# JS5 skip rate

## Sub-features

- `run_eval.py`: screens every posting of `eval/postings.jsonl` (SEEDED) and writes `runs/eval-<UTC stamp>/decisions.jsonl` plus `run.log`.
- `recompute_skip.py <decisions.jsonl>`: reads only that file and prints `skip rate: <skips>/<n> = <rate>`.
- verify's `skip-rate` line: PASS when the run named in `EVAL_REPORT.md` recomputes to its `Skip rate:` value, the rate is at least 0.50, and no dead_posting, location_or_authorization_mismatch or keyword_coincidence posting was kept; otherwise FAIL.

## How to get to it (user POV)

From the repository root, run the eval, then recompute and compare with the report.

## Driving it

Preconditions: a clone of the repository; see `docs/skills/verify-job-search-agent/SKILL.md` `## Launch`. No network.

- Recompute the committed run: `python fall-2026/hsuan-t/js5-gate-register-run/recompute_skip.py fall-2026/hsuan-t/js5-gate-register-run/runs/eval-2026-12-12T184405Z/decisions.jsonl` — prints a rate ≥ 0.50 equal (two decimals) to `Skip rate:` in `fall-2026/hsuan-t/js5-gate-register-run/EVAL_REPORT.md`.
- Fresh run: `python fall-2026/hsuan-t/js5-gate-register-run/run_eval.py` — prints the new `runs/eval-<stamp>/decisions.jsonl`; its first line holds `SEEDED`, each record names `gate.screen.screen_posting`, and its decisions equal the committed run's.
- `python fall-2026/hsuan-t/js5-gate-register-run/verify.py` — prints `skip-rate: PASS`.

## Gotchas

- A fresh run adds a new folder under `fall-2026/hsuan-t/js5-gate-register-run/runs/`; delete it afterwards (or keep it in `<run>` as evidence), or verify may pick the wrong run when the report names none.
- The eval set is hand-written; the rate shows the rules work as written, not how they do on live boards.

## Code

`fall-2026/hsuan-t/js5-gate-register-run/gate/screen.py`, `run_eval.py`, `recompute_skip.py`, `verify_checks.py`.
