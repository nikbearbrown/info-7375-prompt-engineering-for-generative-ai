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
| V2 | The full suite passes | fixture + REPLAYED | the same command | 99 tests, OK | latest `evidence/*-tests-after.txt` and the container run |
| V3 | The tests catch real breaks | fixture | `python3 -I scripts/mutations.py` | Baseline OK. 18 of 18 deliberate breaks caught | `evidence/2026-12-20T*-mutation-run.txt` |
| V4 | It runs from a clean copy with no network | fixture + REPLAYED | `docker run --network none python:3.12-slim`, then `python3 scripts/run_spec.py` | Every `frictional-run.json` command exits 0 | `evidence/2026-12-20T06-28-46Z-container-run-network-none.txt` |
| V5 | Dev drafts get the expected verdicts | LIVE | `python3 sourcecheck.py run --budget 10 --live` | 8 of 8 under both contracts. Contract 2: 8 calls, $1.424 reported | `evidence/2026-12-20T06-24-19Z-dev-run-LIVE.txt` and `*-LIVE-contract2.txt` |
| V6 | Held-out and failure cases, run once against locked expectations | LIVE | `python3 -I scripts/run_heldout.py` (checks the lock hashes first) | Held-out 10/10, failure 6/6 HOLD. No unsafe misses. 16 calls, $2.79 | `evidence/2026-12-20T07-42-05Z-heldout-LIVE.json` |
| V7 | The §6 controlled failure is caught by the independent check | REPLAYED + SIMULATED fault | `python3 -I scripts/controlled_failure.py` | The checker alone gives PASS; the full system gives HOLD on the coverage check; nothing sent | `evidence/2026-12-20T07-42-29Z-controlled-failure.txt` |
| V8 | Recovery is done by a person, bound to what they saw | human | Mayank ran `show` and `decide DV2 reject` himself | Decision D-20261220T080123Z-DV2-04aa40b0 by sup-mayank. Fallback sent at 08:01:23Z | `evidence/2026-12-20T07-42-29Z-controlled-failure-recovery-log.jsonl`; D11 |
| V9 | Only an atomic step can use an approval | fixture | `tests/test_after_mutation.py::SingleUseRace` | 8 processes racing, exactly 1 wins | the test |
| V10 | The reviewer never sees customer identity | fixture | `tests/test_gate_contract.py::ReviewerView` | Name, email and card are absent from both the view and the screen | the test; mutation M8 |

## What was not checked

- **Real customers, real policies, a real bot.** All data is synthetic. The live evidence covers 8 dev drafts, 10 held-out drafts and 6 failure drafts, 24 in all.
- **Frictional's own container runner.** It stops with `network-not-off` on Docker Desktop for Mac (FRICTIONAL-RESPONSES V-01). V4 used the same commands another way.
- **Repeat runs of the same draft.** Each held-out draft was extracted once. Run-to-run variation in Claude's output was not measured.
- **Coverage scanner accuracy beyond the listed patterns.** The written-number list is limited: "one hundred" was read as 1 in F2. Promises with no flagged word, like F3's "won't pay a thing", depend on Claude.
- **Concurrent releases through `gate.release()` end to end.** Only the consume step was raced (V9).
- **Long-running behaviour.** This covers the 24-hour sweep at real wall-clock time, and approvals expiring across real hours. Both were tested with a fixed clock only.
