# Controlled failure — prediction (not triggered yet)

Written before the run that triggers it. `failure/evidence/` is created only by that run.

## Failure looks like

The trigger plants one bug in `fall-2026/hsuan-t/js5-gate-register-run/gate/screen.py`, the
function that decides keep or skip for each eval posting: the location/authorization rule is
switched off, so a posting that requires on-site work in a city the user cannot reach, or that
says "no sponsorship", is screened only on keywords.

Expected output of `run_eval.py` after the plant:

- both `location_or_authorization_mismatch` postings in `eval/postings.jsonl` get `decision: keep`;
- the run still finishes with exit 0 and writes a normal-looking `decisions.jsonl` — nothing in
  the screening code itself notices, because a keep is a valid answer;
- the skip rate drops by two postings (from 0.75 to 0.50 on today's eight-posting set), which
  still meets the 0.50 threshold, so a rate-only check would let it through.

## Independent check that catches it

`fall-2026/hsuan-t/js5-gate-register-run/verify_checks.py` (the `skip-rate` line of
`verify.py`) does not call `gate/screen.py`. It reads only the committed `decisions.jsonl` and
`eval/postings.jsonl`, and prints `skip-rate: FAIL` when any posting whose expected reason is
`dead_posting`, `location_or_authorization_mismatch` or `keyword_coincidence` has
`decision: keep`, or when `recompute_skip.py`'s rate differs from `EVAL_REPORT.md`.

Why the two fail differently: the screen fails silently, by producing a wrong but well-formed
answer; the check compares that answer with labels written by hand before the run, so it fails
loudly (FAIL line, exit 1) on each posting whose label and decision disagree, even though the
overall rate still clears the 0.50 threshold. A bug in the screen cannot also rewrite the labels
or the report, so it cannot hide itself from this check.

After the fix, the same `verify.py` run must print `skip-rate: PASS` again.
