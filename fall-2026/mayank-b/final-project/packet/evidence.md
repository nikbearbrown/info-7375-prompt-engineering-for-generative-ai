# Evidence

Compiled by Claude Code on 2026-12-20. Each claim names its evidence and says what kind it is:
- **LIVE:** real `claude -p` calls.
- **REPLAYED:** saved real replies, run offline.
- **SIMULATED:** a deliberate fault.
- **fixture:** hand-made test data.
- **human:** Mayank's own action.

[VERIFICATION.md](../VERIFICATION.md) has the command for each check, and a list of what was **not** checked.

## Read this first: the order of events

1. **113b737f:** the held-out set ran once, LIVE, against expectations locked before the run (84a2296a, c6f6b7e8). Result: 10/10 held-out and 6/6 failure cases right.
2. **7d8ce83b:** an independent review found 14 problems in that code.
3. **ad50d1b4:** Mayank's chosen fixes, tests first (d9dbe71c).

**The held-out result is for the code at 113b737f.** The fixes came after it. By Mayank's rule (D14), the held-out set was not re-run and not replayed against the fixed code. That keeps "run once" true. It also means **no held-out evidence exists for the fixed code.** The fixes are backed by fixture tests, dev cases and mutation runs only.

## Claims and their evidence

| Claim | Kind | Evidence |
|---|---|---|
| The tests were written before the code they test, at each step | fixture | `evidence/*-booking-date-tests-before.txt`, `*-gate-and-loop-tests-before.txt`, `*-d8-tests-before.txt`, `*-review-fixes-tests-before*.txt`, each committed before the code (see [plan.md](plan.md)) |
| The suite passes on the final code | fixture + REPLAYED | `evidence/2026-12-20T09-31-07Z-dollar-cap-15-after.txt` (146 tests) |
| The tests catch deliberate breaks | fixture | `evidence/2026-12-20T09-27-12Z-review-fixes-mutation-run.txt` (53/53). Earlier runs: `*-mutation-run.txt` (11, then 18) |
| Three weak tests (#14) now test their rule | fixture | `evidence/*-review-fix14-test-targets-before.txt`, `*-after.txt` |
| Dev drafts get the expected verdicts | LIVE | `evidence/2026-12-20T06-24-19Z-dev-run-LIVE.txt`, `*-dev-run-LIVE-contract2.txt` (8/8). Mayank, D15: "the 8/8 dev run was on Claude's own drafts, so it's not evidence" of accuracy |
| Held-out and failure cases (code at 113b737f) | LIVE | `evidence/2026-12-20T07-42-05Z-heldout-LIVE.json`, its log, and `fixtures/claude_heldout/` (the 16 replies) |
| The §6 failure is caught by the independent check | REPLAYED reply + SIMULATED flip | `evidence/2026-12-20T07-42-29Z-controlled-failure.txt` |
| Recovery was done by a person, bound to what he saw | human | `evidence/2026-12-20T07-42-29Z-controlled-failure-recovery-log.jsonl`; D11 |
| It runs offline from a clean copy | fixture + REPLAYED | `evidence/2026-12-20T06-28-46Z-container-run-network-none.txt` (before the fixes) and `evidence/2026-12-20T12-28-21Z-container-run-network-none-final.txt` (final code). A fresh GitHub clone at 0c4e6c0c was run by Claude Code on 2026-12-20 (README steps and 146 tests), not saved |
| A stranger can run it from the README | human | [STRANGER-RUN.md](../STRANGER-RUN.md): Vipul Patil, 2026-12-20, from the README alone with two hints; the README was then changed (406f6e29) |

## Cost, measured

- Dev run under contract 2: 8 calls, $1.424 reported.
- Held-out run: 16 calls, $2.79 reported, about $0.17–0.18 a call.
- Mayank set the cap from this: $15 per run (D15).
