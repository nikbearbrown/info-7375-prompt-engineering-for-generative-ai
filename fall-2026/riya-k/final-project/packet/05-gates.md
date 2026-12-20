# 05 · Gates

Three devices from the chapters, each with where it lives.

## 1. The gate before code: CONTRACT.md + tests
[CONTRACT.md](../CONTRACT.md) (commit `59d2b67`) and `tests/test_contract.py` (commit `b30970b`, failing) were committed
**before** the implementation (`81974ce`). `tools/check_wrong_versions.py` drops 6 wrong versions into the code; the
tests catch **6/6**. Three tests were added later, in the recovery, and are labeled as such (`T12RecoveryV11`); one
pre-code test was changed because it contradicted the contract (FINDINGS F7).

## 2. The human gate: publishing the report card
| | |
|---|---|
| Proposal | `runs/<run>/card.json` (every question, final SQL, first 10 result rows, stop, grade, cause, gold rows, independent recompute) **plus** the run log it came from |
| Fingerprint | sha256 of the canonical card JSON + the log's sha256 (`gtsql/gate.py fingerprint`) |
| What the approver sees | `runs/<run>/review.html` shows every field the fingerprint covers, the fingerprint itself, and the 24-hour expiry |
| Who | exactly `Riya Kapadnis`; decision exactly `approve` / `refuse` / `defer` |
| Stops counting when | the card or log on disk changes (fresh fingerprint at write time), 24 h pass (strict), the decision was used once, or it is revoked |
| Never counts | silence, a Claude review, a high score, `"yes"`, `true` |
| Tests | T9 (7 cases); wrong version W5 (truthy decision) caught |
| Real use | Riya **approved** `20261220-heldout-live-3attempts` (decided 22:05:32Z, notes: "I checked whether all the agents results matched with the gold result"); REPORT.md written once; a replay and the same yes on the 1-attempt card were both **refused** (`published/gate-log.jsonl`) |

## 3. Sign-off
[SIGNOFF.md](../SIGNOFF.md): what I checked, how, who cleared which gate, what was not checked, what is not claimed.

## Driver's seat (what Claude did, what I did, why that part stays mine)
See [SOURCES.md](../SOURCES.md) § "Driver's seat".

Back: [04-plan.md](04-plan.md) · Next: [06-premortem.md](06-premortem.md)
