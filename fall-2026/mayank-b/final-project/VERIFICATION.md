# Verification record

Compiled by Claude Code from the commits and `evidence/` on 2026-12-20. Each row says what kind of evidence it is:
- **code**: code inspection;
- **fixture**: offline tests on hand-made data;
- **REPLAYED**: offline, using saved real Claude replies;
- **LIVE**: real `claude -p` calls;
- **human**: a person's own observation.

Mayank's own checks are in [SIGNOFF.md](SIGNOFF.md).

## Checks that ran

| # | Property | Kind | Command | Result | Evidence |
|---|---|---|---|---|---|
| V1 | Tests were written before the code they test | fixture | `python3 -I -m unittest discover -s tests -t . -v` at FP-CP2, CP6 and CP14 | All new tests failed or errored before the code, and passed after it | `evidence/*-before.txt` and `*-after.txt` |
| V2 | The full suite passes | fixture + REPLAYED | the same command | 146 tests, OK (after the D14 fixes) | `evidence/*-review-fixes-tests-after.txt` |
| V3 | The tests catch real breaks | fixture | `python3 -I scripts/mutations.py` | Baseline OK. 53 of 53 deliberate breaks caught (18 before the D14 fixes) | `evidence/*-review-fixes-mutation-run.txt` |
| V4 | It runs from a clean copy with no network | fixture + REPLAYED | `docker run --network none python:3.12-slim`, then `python3 scripts/run_spec.py` | Every `frictional-run.json` command exits 0 (first at cc43d9b8; final at e7366f62: 146 tests, 53/53 mutations) | `evidence/2026-12-20T06-28-46Z-container-run-network-none.txt`, `evidence/2026-12-20T12-28-21Z-container-run-network-none-final.txt` |
| V5 | Dev drafts get the expected verdicts | LIVE | `python3 sourcecheck.py run --budget 10 --live` | 8 of 8 under both contracts. Contract 2: 8 calls, $1.424 reported | `evidence/2026-12-20T06-24-19Z-dev-run-LIVE.txt` and `*-LIVE-contract2.txt` |
| V6 | Held-out and failure cases, run once against locked expectations | LIVE | `python3 -I scripts/run_heldout.py` (checks the lock hashes first) | Held-out 10/10, failure 6/6 HOLD. No unsafe misses. 16 calls, $2.79. This is the result for the code at 113b737f; the D14 review fixes came after, and the set was not re-run (D14) | `evidence/2026-12-20T07-42-05Z-heldout-LIVE.json` |
| V7 | The §6 controlled failure is caught by the independent check | REPLAYED + SIMULATED fault | `python3 -I scripts/controlled_failure.py` | The checker alone gives PASS; the full system gives HOLD on the coverage check; nothing sent | `evidence/2026-12-20T07-42-29Z-controlled-failure.txt` |
| V8 | Recovery is done by a person, bound to what they saw | human | Mayank ran `show` and `decide DV2 reject` himself | Decision D-20261220T080123Z-DV2-04aa40b0 by sup-mayank. Fallback sent at 08:01:23Z | `evidence/2026-12-20T07-42-29Z-controlled-failure-recovery-log.jsonl`; D11 |
| V9 | Only an atomic step can use an approval | fixture | `tests/test_after_mutation.py::SingleUseRace` | 8 processes racing, exactly 1 wins | the test |
| V11 | Each review finding Mayank chose to fix (D14) has a test written before the fix | fixture | the suite at FP-CP31, then after | Before: 43 of 45 new tests failed or errored, and the 2 that passed are controls. After: all pass | `evidence/*-review-fixes-tests-before*.txt`, `*-review-fixes-tests-after.txt` |
| V12 | The three tests the review flagged (#14) now reach their check | fixture | `python3 -I scripts/test_targets.py` | The old versions pass on code that breaks their rule. The new versions fail on it | `evidence/*-review-fix14-test-targets-before.txt` and `*-after.txt` |
| V13 | The §6 controlled failure still reproduces after the fixes | REPLAYED + SIMULATED fault | `python3 -I scripts/controlled_failure.py`, on a throwaway copy | The checker alone gives PASS. The full system gives HOLD with the same single coverage reason. Nothing sent | Checked by Claude Code on 2026-12-20 and not saved. A copy was used so that no new run folder was made |
| V10 | The reviewer never sees customer identity | fixture | `tests/test_gate_contract.py::ReviewerView` | Name, email and card are absent from both the view and the screen | the test; mutation M8 |

## What was not checked

- **Real customers, real policies, a real bot.** All data is synthetic. The live evidence covers 8 dev drafts, 10 held-out drafts and 6 failure drafts, 24 in all.
- **Frictional's own container runner.** It stops with `network-not-off` on Docker Desktop for Mac (FRICTIONAL-RESPONSES V-01). V4 used the same commands another way.
- **Repeat runs of the same draft.** Each held-out draft was extracted once. Run-to-run variation in Claude's output was not measured.
- **Coverage scanner accuracy beyond the listed patterns.** The written-number list is limited: "one hundred" was read as 1 in F2. Promises with no flagged word, like F3's "won't pay a thing", depend on Claude. The anchor and topic word lists added for D14 #2 are short. They were checked on dev cases and fixtures only.
- **The D14 fixes against the held-out set.** Not run, by Mayank's rule. How the stricter coverage check changes the false-HOLD rate on unseen drafts is not measured.
- **Concurrent gate actions on one ticket** (D14 #4). A known limit, not fixed.
- **Concurrent releases through `gate.release()` end to end.** Only the consume step was raced (V9).
- **Long-running behaviour.** This covers the 24-hour sweep at real wall-clock time, and approvals expiring across real hours. Both were tested with a fixed clock only.
