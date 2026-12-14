# AUDIT NOTE

*Claude drafted this from the review record. **The rulings column is Atharva's**: genuine or false positive, with your reason. Claude's "what was done" column states only what was run.*

## 1. Predictions before critique

[review/PREDICTIONS.md](review/PREDICTIONS.md), committed in `8957e8a` before the reviewer started. Claude predicted findings A–F. Atharva's own predictions: *TODO-ATHARVA*.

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
| 1 | `rationale` injects SQL into exported dbt tests, so an approved test always passes (high) | yes | rationale rejects control characters; export flattens it; tests in `tests/test_review_fixes.py`; `e4.py` now produces no proposal | *TODO* |
| 2 | `sf.revise` makes duplicate ids, so export drops an approved test (medium) | yes | revise refuses; `build_proposal` refuses; export **E7** | *TODO* |
| 3 | a wrongly typed expression crashes the loop with no exit (medium) | yes | DuckDB errors become `rejected-invalid`; the run exits normally (`e2.py` re-run: `plateau`, `report.json` written) | *TODO* |
| 4 | the held-out guard is a case-sensitive deny-list (medium) | yes | role `loop` now has a read allow-list; held-out faults are still filtered in `faults.catalogue`, and the contract now says so | *TODO* |
| 5 | summary fields shown to the approver are not fingerprinted (medium-low) | yes | fingerprint v2 covers every proposal field; old proposal `ce0862d51e8e` is stale; fresh run `91c1a3372056` | *TODO* |
| 6 | an expression escapes its template; `/* */` accepted (low) | yes | balanced parentheses required; block comments rejected | *TODO* |
| 7 | "reserve read once" is weak: FC08 read it, the ledger is deletable, the days were profiled in aggregate (low) | inferred | FC08 now uses a modified dev slice; the contract states the ledger is a convention and records the earlier code read | *TODO* |
| 8 | claims not backed: SIGNOFF.md missing, "re-runs every iteration", `can_pause` unenforced, evaluate does not check dbt files, tests edited in the implementation commit (low) | read | SIGNOFF.md existed from `0d34237`, which is after the reviewed commit (`8957e8a`). Contract wording corrected; `can_pause` now stated as unenforced; evaluate compares the dbt files; the test edits were already disclosed in `f8b6d76` | *TODO* |

The regression tests were committed failing (`c7a14d2`, 9 failing) before the fixes. After the fixes: 34/34 (`out/evidence/tests.txt`).

## 3. Failed cases

- **FC09 breaks the system.** Fares shuffled between rows are invisible to every per-column test the heuristic or the reference suite writes. A cross-column rule (fare plus components ≈ total) might catch it. Not tried.
- **D03 is uncaught by the heuristic suite.** Pickup and dropoff are swapped; it needs a cross-column rule.
- **Held-out faults on held-out data: 1/8.** H01, H02, H04, H05, H06, H07 and H08 were missed. Six had no test on their column, because the loop pruned those tests as redundant. H05 had a test, but it was noisy.
- **Wrong predictions:** FC10 (predicted missed, caught); premortem part 1 (predicted 8/8, got 7/8); premortem part 3 (the mechanism).

## 4. Gap Account: what a reviewer of this kind could never reach

*Claude drafted this. Atharva, revise it in your own words.*

- **Same model, same blind spots.** The reviewer is the model that wrote the code. It found real bugs, but it cannot show what neither instance would think of. Nobody outside reviewed it.
- **Code, not judgment.** It could check that the gate refuses tampering. It cannot judge whether a person, seeing 7 tests and 8 columns of counts, actually understands them. Nor can it judge whether "noisy" tests are wrong rules or real alerts a team would want.
- **The catalogue defines success.** No code review can say whether these 16 faults resemble real TLC pipeline failures. That needs someone who has run such a pipeline.
- **Paths it was forbidden or unable to take.**
  - It did not read the reserve slice.
  - It could not run claude mode (no sign-in).
  - It could not see a real human approval (none exists).
- **It reviewed before the documents existed.** `8957e8a` predates the packet. The packet's claims were checked only by Claude, the author, and by the reviewer's partial read of CONTRACT and PREMORTEM.
