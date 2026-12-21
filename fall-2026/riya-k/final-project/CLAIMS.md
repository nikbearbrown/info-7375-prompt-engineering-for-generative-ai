# Claim-to-evidence graph

Every claim the README and packet make, traced to the record that supports it. Claude listed the claims and records
(2026-12-20); Riya judged the edges on 2026-12-20 with one line, verbatim: **"all supported"**. She did not open each record one by one
before that judgment (it was given in one line at 23:17, near the deadline).

| # | Claim (where it is made) | Record that supports it | Kind | Riya's judgment |
|---|---|---|---|---|
| C1 | 38 tests pass; 35 were written before the code (README) | `tests/test_contract.py`; git order `7e82f39` (tests, failing) before `a97e910` (code); clean-clone transcripts | fixture + git | supported |
| C2 | 6/6 wrong versions caught (README) | `tools/check_wrong_versions.py` output; evidence/clean-clone/2-after-fix-1af1f2f.txt | fixture | supported |
| C3 | 30/30 gold answers agree with an independent recompute (README) | `python3 eval/recompute.py`; eval/FROZEN.md | fixture | supported |
| C4 | I hand-checked 8 gold answers against raw rows, 8/8 (README) | eval/hand-check.md, eval/spot-check.json | human | supported |
| C5 | Live dev 10/10 in 4 runs (README) | runs/20261216-dev-live-1/2/3, runs/20261220-dev-live-v11 card.json | model output | supported |
| C6 | Held-out run once: 20/20 at 1 attempt and 20/20 at 3 attempts, no retry needed (README) | runs/20261220-heldout-live-1attempt, runs/20261220-heldout-live-3attempts (summary.model_calls = 20) | model output | supported |
| C7 | The controlled failure was predicted before code and caught by an independent check, 4.62× (README, 06-premortem) | CONTRACT.md §7 in `239ffee`; controlled-failure/1-…, 2-… | SEEDED + git | supported |
| C8 | Recovered and re-checked (README) | controlled-failure/3-…, 4-…, 5-…; tests T12 | SEEDED | supported |
| C9 | The policy blocks writes in the real run path (03-action-surface-map) | runs/20261216-failures-SEEDED-policy (DELETE refused), runs/20261220-failures-SEEDED-policy-v11 (DROP refused), db_unchanged true | SEEDED | supported |
| C10 | The live model had no tools (03) | evidence/probe-no-tools.json; control evidence/probe-control-with-write.json | model output | supported |
| C11 | REPORT.md was published only after my approval; replay and wrong card refused (05-gates) | published/gate-log.jsonl, published/decisions/ | human + code | supported |
| C12 | Runs from a fresh clone on Python 3.9+ (README) | evidence/clean-clone/2-after-fix-1af1f2f.txt (3.9.6 and 3.13.7) | fixture | supported |
| C13 | The questions were too easy to say no to Claude (README, F9) | same records as C6 | model output | supported |

**Unsupported claims (no record):** none left after the removals below.

## Orphan claims removed
| Removed claim | Why it was an orphan | What replaced it |
|---|---|---|
| README: "Python 3.13 (3.12+ should work)" | **no record**: nothing had been run on 3.12, and the clean-clone test then failed on 3.9 (F10) | "Python 3.9 or newer (tested on 3.13.7 and macOS's built-in 3.9.6)", backed by C12 |
| "The retry loop improves answers" (the reason the loop-vs-single-shot comparison was added to the contract) | the held-out runs show **no difference** (C6): never written as a claim | F9 states the opposite finding |
