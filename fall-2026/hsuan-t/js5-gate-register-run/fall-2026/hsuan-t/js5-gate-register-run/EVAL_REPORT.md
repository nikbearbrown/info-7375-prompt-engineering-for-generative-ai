# EVAL_REPORT — skip rate on the seeded evaluation set

Run: `runs/eval-2026-12-12T184405Z/decisions.jsonl` (with `run.log` beside it), written by
`python fall-2026/hsuan-t/js5-gate-register-run/run_eval.py`. Every decision comes from
`gate.screen.screen_posting`; the set is SEEDED (hand-written postings, not a live board).

Recompute: `python fall-2026/hsuan-t/js5-gate-register-run/recompute_skip.py fall-2026/hsuan-t/js5-gate-register-run/runs/eval-2026-12-12T184405Z/decisions.jsonl`

Skip rate: 0.75 (6 of 8 postings skipped; threshold 0.50)

| id | reason | expected | decision |
|---|---|---|---|
| e01 | good_fit | keep | keep |
| e02 | good_fit | keep | keep |
| e03 | dead_posting | skip | skip |
| e04 | dead_posting | skip | skip |
| e05 | location_or_authorization_mismatch | skip | skip |
| e06 | location_or_authorization_mismatch | skip | skip |
| e07 | keyword_coincidence | skip | skip |
| e08 | keyword_coincidence | skip | skip |

All 8 decisions match the expected value. The set is small and written by the same person who
wrote the screen, so a 100% match says the rules do what they say, not that they generalise.
