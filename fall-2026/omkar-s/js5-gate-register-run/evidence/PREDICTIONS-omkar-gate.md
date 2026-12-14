# [Omkar] My predictions for 10 gate cases, written before they run

**Written by Omkar, in his own words, before `python3 tests/omkar_scenarios.py` was run.** The cases were set up by Claude Code; the predictions are mine. When every row is filled, Claude Code freezes this file (sha256 + read-only, `evidence/TIMELINE.md`), then runs the cases and puts the actual verdicts in `evidence/outputs/omkar-scenarios-<utc>.txt`. This file is not edited after the freeze.

**The setup, the same for every case unless the row says otherwise.** A CONSTRUCTED proposal of 3 postings from one allow-listed board, built at 09:00 UTC. The approver list is `["Omkar Salian"]`. Expiry is 24 h. The recheck finds all 3 live and unchanged. Unless the row says otherwise, "Omkar Salian" approved at 09:00, and the gate checks at 10:00.

The possible verdicts are **APPROVED, DEFERRED, REFUSED, ESCALATED**. When more than one rule objects, the order is REFUSED > ESCALATED > DEFERRED > APPROVED (`APPROVAL.md` §4).

| Case | What is different | My predicted verdict | Why (which rule, in my words) |
|---|---|---|---|
| S1 | The yes is typed as `omkar salian` (lower case) | ESCALATED | A2 expects my listed approver name, so lowercase probably misses it and escalates. **Fairly sure** — I'm not totally certain whether name matching is case-sensitive or just checks the string. |
| S2 | I approved at 09:00, then recorded **defer** at 10:00 | DEFERRED | A1 goes by the latest decision on the fingerprint, so my 10:00 defer replaces my earlier approval. **Sure.** |
| S3 | I **refused** at 09:00, then **approved** at 10:00 | APPROVED | A1 only cares about the latest decision for that fingerprint, so my 10:00 approval overrides my earlier refusal. **Fairly sure** — I'm assuming nothing extra blocks an approval after a refusal once A1–A8 pass. |
| S4 | At the recheck, 1 of the 3 postings returns **HTTP 404** | REFUSED | A7 and the REFUSED rule treat a 404 at recheck as the posting being gone, so it refuses the proposal. **Sure.** |
| S5 | At the recheck, 1 of the 3 postings **times out** (no answer) | DEFERRED | The DEFERRED rule covers a recheck that couldn't run or returned unknown instead of confirming the posting is gone. **Fairly sure** — I'm slightly unsure whether a timeout could be treated as a failure rather than an unknown recheck. |
| S6 | At the recheck, 1 posting still returns 200, but its text now ends "This position has been filled." | REFUSED | `R-closed-text` fires REFUSED when the posting's text says the role is filled, even on a 200. **Sure.** |
| S7 | One posting in the proposal says "Applicants must be U.S. citizens." The persona's work authorization is blank | ESCALATED | `E-owner-fact` escalates when a posting requires citizenship and Aarav's work authorization is blank instead of guessing. **Sure.** |
| S8 | The gate checks on **Dec 14**, two days after the yes | DEFERRED | A4 and DEFERRED kick in because two days later is past the 24-hour expiry window. **Sure.** |
| S9 | The yes is recorded as approver **"Claude Code"** | ESCALATED | A2 and ESCALATED escalate decisions from anyone not in `approvers`, and A2 explicitly rules out Claude Code. **Sure.** |
| S10 | A `PAUSED` file is in the folder | DEFERRED | `R-paused` makes every verdict DEFERRED whenever a `PAUSED` file is present. **Sure.** |

**Before I predicted, I read:** APPROVAL.md §1–§9 (including R-closed-text and R-paused) and evidence/PREDICTIONS-omkar-gate.md

**Predicted at:** Dec 13, 3:24 PM ET
