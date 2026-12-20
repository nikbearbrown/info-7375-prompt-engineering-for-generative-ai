# AUDIT NOTE

*Claude drafted this from the review record. **The rulings column is Atharva's**: genuine or false positive, with your reason. Claude's "what was done" column states only what was run.*

## 1. Predictions before critique

[review/PREDICTIONS.md](review/PREDICTIONS.md), committed in `8957e8a` before the reviewer started. Claude predicted findings A–F. Atharva's own predictions: none recorded for round 1 (see §2b for why); Atharva's independent predictions are for round 2.

How Claude's predictions compare with what the reviewer found:

| Prediction | Found? |
| :--- | :--- |
| A. The expression allow-list can be abused with valid tokens | **yes, and worse than predicted**: template escape (finding 6) and wrong-type crashes (finding 3) |
| B. `--approver` is self-asserted | not raised (already listed under Not checked) |
| C. E3 float fragility | not raised |
| D. `sf.revise` can quietly remove tests | **yes, in a form not predicted**: duplicate ids make export drop an *approved* test (finding 2) |
| E. The redundant rule overfits | not raised by the reviewer; shown by the evaluation |
| F. Simulated rows clutter `approvals/` | not raised |

**Not predicted at all:** the rationale-to-dbt injection (finding 1, the only high one), the unbound summary fields (finding 5), and FC08 reading the reserve slice (finding 7).

## 2. Findings, rulings, and what was done

Full text: [review/findings.md](review/findings.md). Reviewer: a Claude subagent with fresh context, on commit `8957e8a`.

| # | Finding (severity) | Reproduced by reviewer | What was done (Claude) | Ruling (Atharva) |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `rationale` injects SQL into exported dbt tests, so an approved test always passes (high) | yes | rationale rejects control characters; export flattens it; tests in `tests/test_review_fixes.py`; `e4.py` now produces no proposal | genuine: reproduced in findings; rationale text could inject SQL into exported dbt tests, fixed in tests/test_review_fixes.py. |
| 2 | `sf.revise` makes duplicate ids, so export drops an approved test (medium) | yes | revise refuses; `build_proposal` refuses; export **E7** | genuine: reproduced in findings; duplicate test IDs from sf.revise caused export to silently drop an approved test. |
| 3 | a wrongly typed expression crashes the loop with no exit (medium) | yes | DuckDB errors become `rejected-invalid`; the run exits normally (`e2.py` re-run: `plateau`, `report.json` written) | genuine: reproduced in findings; type-mismatched expressions crashed the loop instead of logging rejected-invalid. |
| 4 | the held-out guard is a case-sensitive deny-list (medium) | yes | role `loop` now has a read allow-list; held-out faults are still filtered in `faults.catalogue`, and the contract now says so | genuine: reproduced in findings; case-sensitive deny-list let case variants bypass the held-out guard. |
| 5 | summary fields shown to the approver are not fingerprinted (medium-low) | yes | fingerprint v2 covers every proposal field; old proposal `ce0862d51e8e` is stale; fresh run `91c1a3372056` | genuine: reproduced in findings; summary fields shown to the approver were not covered by the fingerprint. |
| 6 | an expression escapes its template; `/* */` accepted (low) | yes | balanced parentheses required; block comments rejected | genuine: reproduced in findings; unbalanced parentheses and block comments let expressions escape the SQL template. |
| 7 | "reserve read once" is weak: FC08 read it, the ledger is deletable, the days were profiled in aggregate (low) | inferred | FC08 now uses a modified dev slice; the contract states the ledger is a convention and records the earlier code read | genuine: FC08 copied and ran on the reserve slice in code, which broke the "read once" claim. |
| 8 | claims not backed: SIGNOFF.md missing, "re-runs every iteration", `can_pause` unenforced, evaluate does not check dbt files, tests edited in the implementation commit (low) | read | SIGNOFF.md existed from `0d34237`, which is after the reviewed commit (`8957e8a`). Contract wording corrected; `can_pause` now stated as unenforced; evaluate compares the dbt files; the test edits were already disclosed in `f8b6d76` | partly genuine: SIGNOFF.md was a false positive (added in 0d34237 after reviewed commit 8957e8a), while can_pause and dbt file checks were real gaps. |

The regression tests were committed failing (`c7a14d2`, 9 failing) before the fixes. After the fixes: 34/34 (`out/evidence/tests.txt`).

## 2b. Round 2: the film-feedback code (`7e84694`)

**Why a second round:** Atharva's first set of round-1 predictions matched findings 1–5 because Claude had already summarised those findings in chat. They were set aside, not recorded as predictions. Round 2 reviews code nobody had reviewed, so the predictions are independent.

- **Predictions:** Atharva's P1–P4 in [review/round2/PREDICTIONS.md](review/round2/PREDICTIONS.md), committed by Atharva in `865d432`, before the reviewer was launched.
- **Findings:** [review/round2/findings.md](review/round2/findings.md), from a fresh Claude subagent that was not shown the predictions or round 1. Saved as returned in `551fa70`, with its repro scripts.
- **Predictions against findings:** [review/round2/COMPARISON.md](review/round2/COMPARISON.md). P4 (unvalidated `--baseline`) hit and covers findings 1–3. P1–P3 were not found; the reviewer checked those areas and called them sound.
- **Fixes:** regression tests committed failing (`87f3d85`, 16 failing), then the fixes (`259a51a`). 64/64 tests after. Re-running the 10-seed evaluation and `sf.explain` on the v2 suite gave the same numbers and the same example rows; only the wording and labels changed.

| # | Finding (severity) | Reproduced by reviewer | What was done (Claude) | Ruling (Atharva) |
| :--- | :--- | :--- | :--- | :--- |
| 1 | an invalid `--baseline` crashes after the reserve ledger is written, losing the only reserve run (high) | in part (ledger order read from code) | the baseline is validated in full before the ledger; three tests run `main --reserve` in a project copy **without** the reserve file and check that no ledger is written | genuine: matches my P4 prediction; baseline validation now runs before writing the reserve ledger (fixed in 259a51a). |
| 2 | duplicate baseline ids give a wrong count and verdict (medium) | yes | refused, in `main` and in `evaluate()` | genuine: I ran r2 on Dec 13; section A now raises BaselineError for duplicate IDs, where before the fix it reported a wrong "met" (fixed in 259a51a). |
| 3 | an empty baseline is reported as "met"; no hash; nothing checks it is person-written (medium) | yes (empty); reasoned (rest) | empty refused; files under `out/` refused; SHA-256 recorded in the ledger, result and report. Whether a person wrote it still cannot be checked. | genuine: empty baselines are now refused and evaluated baselines record a SHA-256 hash; test_3 passes (fixed in 259a51a). |
| 4 | the 5% false-alarm target can be met by adding tests that never fail (medium) | yes | the definition is kept (it is the contract's); the report and contract now say that the rate falls when tests are added and must be read with the named noisy tests | false positive: the false-alarm rate matches CONTRACT.md's definition, though listing the named noisy tests prevents dilution from hiding failures. |
| 5 | rounding: "5% … NOT met" (low) | yes | one decimal; verdicts on exact counts | genuine: rounding 5.26% (1/19) to "5%" contradicted the "NOT met" verdict; test_5 passes (fixed in 259a51a). |
| 6 | "15/18" label applied to 8 faults (low) | reasoned | the report states the count it means ("at least 7/8 here") | genuine: carrying the "15/18" pitch label onto an 8-fault slice misstated the denominator; test_6 passes (fixed in 259a51a). |
| 7 | per-fault seed counts mix dev and held-out cells (low) | seen in report | two labelled lines | genuine: combining dev and held-out seed counts on one line obscured which slice was evaluated; test_7 passes (fixed in 259a51a). |
| 8 | detectability for seeds after 0 computed and discarded (low) | verified no current impact | tracked on every seed and reported | genuine: detectability for seeds 1–9 was computed without being recorded; test_8 passes (fixed in 259a51a). |
| 9 | the `explain` row is not always one the oracle flags; crash if nothing changed (low) | yes | shows a changed row the oracle flags, says so; a fault that changes nothing is reported | genuine: sf.explain did not guarantee an oracle-flagged row and crashed on zero-change faults; test_9 passes (fixed in 259a51a). |
| 10 | `report()` crashes on an empty suite (low) | yes | says "not measured (no tests in the suite)" | genuine: I ran r5 on Dec 13 and it printed nothing, where before the fix it raised a TypeError on an empty suite; test_10 passes (fixed in 259a51a). |
| 11 | several tests check less than their names say (low) | yes | tautology replaced; verdict and baseline-column assertions added; held-out detectability and reseeding tests added | genuine: several unit tests checked less than their names claimed; test_11 passes (fixed in 259a51a). |

## 3. Failed cases

- **FC09 breaks the system.** Fares shuffled between rows are invisible to every per-column test the heuristic or the reference suite writes. A cross-column rule (fare plus components ≈ total) might catch it. Not tried.
- **D03 is uncaught by the heuristic suite.** Pickup and dropoff are swapped; it needs a cross-column rule.
- **Held-out faults on held-out data: 1/8.** H01, H02, H04, H05, H06, H07 and H08 were missed. Six had no test on their column, because the loop pruned those tests as redundant. H05 had a test, but it was noisy.
- **Recovered suite on the reserve slice: 5/8.** H02 (seeds VendorID 7, a valid code by Atharva's reading of the TLC dictionary), H05 (no date test left after the pinned ranges were dropped), H03 (lost to noise from the unrevised `trip_distance_range` max 57.2).
- **No prediction before the reserve run.** The once-only run happened before a prediction was committed.
- **Wrong predictions:** FC10 (predicted missed, caught); premortem part 1 (predicted 8/8, got 7/8); premortem part 3 (the mechanism).

## 4. Gap Account: what a reviewer of this kind could never reach

*Atharva's Gap Account first; Claude's earlier draft (2026-12-14) below it.*

**Atharva:** Neither reviewer pass could reach real production traffic outside the static January 2024 parquet sample or test how an actual on-call data engineer would respond to the 29 alerts in live dbt runs. Because both reviewers were fresh instances of the same Claude model family that wrote the code, they also could not catch blind spots shared by that model or judge whether the 16 seeded faults represent real NYC TLC pipeline failures.

**Claude's draft:**

- **Same model, same blind spots.** The reviewer is the model that wrote the code. It found real bugs, but it cannot show what neither instance would think of. Nobody outside reviewed it.
- **Code, not judgment.** It could check that the gate refuses tampering. It cannot judge whether a person, seeing 7 tests and 8 columns of counts, actually understands them. Nor can it judge whether "noisy" tests are wrong rules or real alerts a team would want.
- **The catalogue defines success.** No code review can say whether these 16 faults resemble real TLC pipeline failures. That needs someone who has run such a pipeline.
- **Paths it was forbidden or unable to take.**
  - It did not read the reserve slice.
  - It could not run claude mode (no sign-in).
  - It could not see a real human approval (none existed when either review ran; Atharva's two gate decisions, `7e1fba3` and `3d5dc91`, came after).
- **It reviewed before the documents existed.** `8957e8a` predates the packet. The packet's claims were checked only by Claude, the author, and by the reviewer's partial read of CONTRACT and PREMORTEM.
