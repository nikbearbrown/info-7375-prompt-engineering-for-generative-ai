# 05 · Gates

Three devices from the chapters, each with where it lives.

## 1. The gate before code: CONTRACT.md + tests
[CONTRACT.md](../CONTRACT.md) (commit `239ffee`) and `tests/test_contract.py` (commit `7e82f39`, failing) were committed
**before** the implementation (`a97e910`). `tools/check_wrong_versions.py` drops 6 wrong versions into the code; the
tests catch **6/6**. Three tests were added later, in the recovery, and are labeled as such (`T12RecoveryV11`); one
pre-code test was changed because it contradicted the contract (FINDINGS F7).

## 2. The human gate: publishing the report card
| | |
|---|---|
| Proposal | `runs/<run>/card.json` (every question, final SQL, first 10 result rows, stop, grade, cause, gold rows, independent recompute) **plus** the run log it came from |
| Fingerprint | sha256 of the canonical card JSON + the log's sha256 (`gtsql/gate.py fingerprint`) |
| What the approver sees | `runs/<run>/review.html`: every card field, the fingerprint and the 24-hour expiry. **Not shown** (audit #4): rows beyond the first 10 (H17 has 26) and the log's contents (only its sha256). |
| Who | the record must say exactly `Riya Kapadnis` and `approve` / `refuse` / `defer`. **This checks a typed name, not a person:** anyone with write access to the folder could produce a valid record (audit #3). The gate proves the card and log did not change after the approval, not who approved. |
| Stops counting when | the card or log on disk changes (fresh fingerprint at write time), 24 h pass (strict), or the decision id was already used **for that run** (audit #5: single use is per run folder; `revoked` exists in `gate.py` but no command supplies it, so revocation is not available) |
| Never counts | silence, a Claude review, a high score, `"yes"`, `true` |
| Tests | T9 (7 cases); wrong version W5 (truthy decision) caught |
| Real use | Riya **approved** `20261220-heldout-live-3attempts` (decided 22:05:32Z, notes: "I checked whether all the agents results matched with the gold result"); REPORT.md written once; a replay was **refused** (already used); a **copy of the approval with a new decision id** (saved as `published/decisions/TEST-copy-with-new-id-for-wrong-card-check.json`, made by Claude for the test) was **refused** on the 1-attempt card because the fingerprint differs (audit #6) (`published/gate-log.jsonl`) |

## 3. Sign-off
[SIGNOFF.md](../SIGNOFF.md): what I checked, how, who cleared which gate, what was not checked, what is not claimed.

## Driver's seat (what Claude did, what I did, why that part stays mine)
See [SOURCES.md](../SOURCES.md) § "Driver's seat".

Back: [04-plan.md](04-plan.md) · Next: [06-premortem.md](06-premortem.md)
