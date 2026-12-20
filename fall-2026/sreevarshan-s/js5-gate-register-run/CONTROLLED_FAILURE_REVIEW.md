# CONTROLLED_FAILURE_REVIEW.md

*Claude (Claude Code) wrote this technical review on 2026-12-13 from the repository's files and Git history. The author has not examined or accepted it. Each claim below names its source.*

The full record is [CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md). Part 1, the prediction, is unchanged since aa6a603. Part 2 is the outcome.

The Git evidence for this review is in [evidence/git_history_controlled_failure.json](evidence/git_history_controlled_failure.json):

- It records real commit hashes, parents, trees, dates, blob ids and changed files.
- Names and emails are left out.
- No commit was created or rewritten to produce it.
- Its `rederive` list gives the read-only `git` commands that reproduce it.
- It needs `.git`, so it can be re-derived only in the repository and not from the ZIP.

## Checks against the record

| # | What is claimed | Verified from | Result |
|---|---|---|---|
| 1 | The prediction was committed before the trigger | aa6a603 is the parent of c540b48 (82 s apart, at 21:03:14Z and 21:04:36Z UTC). At aa6a603 there was no `js5/controlled_failure.py` and no `output/controlled_failure/`; both arrive in c540b48. Part 1 has the same sha256 at aa6a603 and at HEAD, `e6c190b0…` | **verified, with the limit in the weaknesses below** |
| 2 | One posting id changed and the title stayed the same | `output/controlled_failure/original/proposal.json` has stripe 8243617, "Machine Learning Engineer, Radar". `changed/proposal.json` has stripe 7983456 with the same title instead. The stored fingerprint field was kept | verified |
| 3 | The original fingerprint no longer matched | `trace.json`: stored `96f2e683…`, recomputed `859aa7ea…` | verified |
| 4 | The independent checker caught the mismatch | `js5/check_fingerprint.py`, which imports nothing from `js5`, exits 0 (`MATCH`) on the original and 1 (`MISMATCH`, `859aa7ea…`) on the changed proposal. Rerun on 2026-12-13 from the extracted ZIP | verified |
| 5 | The gate refused the changed proposal | `output/controlled_failure/run/audit.jsonl`: `not_executed`, `failed_rules` `[1, 8, 9, 12]`, `written: []`, no shortlist. Replayed by `tests/test_controlled_failure.py` on every test run | verified |
| 6 | Recovery needed a new TEST proposal and a new TEST record | `recovery/proposal.json`, new fingerprint `06c3a290…`: `defer` without a record, then `approve` with a new TEST record, giving 2 entries in `recovery/run/approved_shortlist.json`. The old record did not carry over | verified |
| 7 | Nothing was presented as a real human approval | Both records have `"_comment": "TEST FIXTURE: synthetic approval record, not a human approval"`, reviewer `TEST-FIXTURE-NOT-A-HUMAN` and `fixture: true`. CONTROLLED_FAILURE.md says "The author has not reviewed the recovery" | verified |
| 8 | The record says the prediction was not blind and the trigger ran twice | CONTROLLED_FAILURE.md Part 1, "What is already known (so this prediction is not blind)", and Part 2, "Runs. The trigger was run twice" | verified |

## Summary

- **Predicted.** P1–P7 in Part 1. Reusing the approval after a one-id change gives `refused_by_gate`, failed rules exactly `[1, 8, 9, 12]`. Only one audit line is written. The checker exits 0 for the original and 1 for the changed proposal. Recovery requires a new proposal and record. Nothing outside the folder changes.
- **Triggered.** `js5/controlled_failure.py`, at the real clock on 2026-12-07 (the recorded run started 21:03:56Z). It used SEEDED clocks inside the run and TEST records, under spec v0.4.
- **What the checker observed.** It recomputed `859aa7ea…` for the changed file, which does not equal the stored `96f2e683…`. That is the same value the gate recomputed.
- **Why the recovery is technically appropriate.** An approval is bound to one fingerprint, so a changed proposal is a different proposal and needs a new decision. The recovery does not edit the old record, relax a rule or reuse the old approval. It builds a new proposal from current evidence; the gone posting 7983456 is skipped and does not reappear. It then needs a new record for the new fingerprint, and without one the outcome is `defer`. Under today's NARROW rules a *production* recovery would also be refused by rule 16. The recovery shown is a TEST demonstration only.

## Remaining weaknesses

1. **Not blind.** The Phase B evaluation had already produced the in-memory refusal `[1, 8, 9, 12]`. The trigger added the end-to-end path and the independent checker, not a surprise.
2. **Run twice.** The first run used a subprocess, which the register tests forbid. The trigger was changed and run again, and the recorded files come from the second run. Part 2 says both runs gave the same results. The first run's output was not kept, so that statement cannot be checked.
3. **Git limits what the ordering can prove.**
   - Git shows that the prediction was *committed* 82 s before the outcome, and that no trigger code or output was *committed* before it.
   - Git cannot show that the trigger script was not drafted, uncommitted, before aa6a603.
   - The first run is recorded only as "at about 21:03Z", against a commit at 21:03:14Z, so the margin is narrow.
   - What the record does establish: the prediction text is fixed in aa6a603 and unchanged since, and the recorded run started at 21:03:56Z, after that commit.
4. **Old spec.** The trigger ran under v0.4 (spec sha `ac583ea7…`), before rule 16. The regression test replays it under the current v0.7 with the same `[1, 8, 9, 12]`. In test mode rule 16 passes for TEST fixtures.
5. **Synthetic throughout.** The clocks were seeded and the records are fixtures. No posting was checked live.
6. **Self-review.** Claude designed, ran and now reviews this failure.

## Proposed author judgment (for the author to accept, change or reject)

> The controlled failure behaved as predicted: a one-id change with the same title invalidated the old approval, the independent checker detected it from the saved files, and the gate wrote nothing but an audit line. The recovery is appropriate *as a TEST demonstration*: a new proposal and a new decision, with no reuse of the old approval. Limits accepted: the prediction was not blind, the trigger ran twice, and the records are fixtures.

**AUTHOR REVIEW: PENDING**

*Update, 2026-12-13.* The author confirmed the general WITHHELD sign-off and the R1–R16 classifications. The author has **not** said they personally replayed or inspected this recovery, so the specific review above stays pending. The technical checks in this file are Claude's. *(Kept as written. It was superseded later the same day by the author's review below.)*

## Author's review of the recovery (2026-12-13)

**Reviewer:** Sreevarshan Sathiyamurthy, the author, who is not the agent. **Date:** 2026-12-13.

The author reviewed the controlled-failure recovery summary and agrees that the TEST-only recovery was technically appropriate. Their understanding, as stated:

1. The original TEST approval was bound to a specific proposal fingerprint.
2. One posting id was replaced while the title stayed the same.
3. The changed proposal no longer matched the original fingerprint.
4. The independent checker identified the mismatch.
5. The gate refused the changed proposal.
6. The TEST recovery needed a new proposal and a new synthetic approval record.
7. This was the right recovery for a controlled demonstration, because the original approval must not authorize modified content.

**Limitations the author acknowledged:**
- the prediction was not completely blind;
- the trigger ran twice;
- the Git commits show the recorded order but cannot prove every earlier preparation step;
- the TEST recovery does not establish real human authentication;
- rule 16 still blocks production approvals.

**Scope of this review.** The review is based on the recovery summary, the evidence it states and its limitations. The author did not personally replay the controlled failure, independently recompute the fingerprints, or inspect every underlying execution record.

**AUTHOR REVIEW: COMPLETED 2026-12-13 (based on the summary; see scope above)**
