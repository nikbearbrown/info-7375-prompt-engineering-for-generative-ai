# Audit note

Status, 2026-12-19 21:55 ET: only the failed-cases section is written. Still to come, in this order:
1. Siddi's predictions, written before any reviewer looks.
2. The independent review.
3. Siddi's judgment of each finding: genuine or false positive.
4. The Gap Account.

## Failed cases and limitations from the evaluation

### H10: both judges agreed, and both were wrong (Siddi, D14: a genuine limitation)

- **What happened:** in the single held-out run, "Junior Data Analyst" (H10) was labelled **keep** by Siddi.
  - The rules filter rejected it (`below_threshold`).
  - Claude's judgment said not relevant: "matches none of the target title keywords (ML, data engineer, data
    scientist, AI)".
  - The gate refused it because its liveness fixture is `gone`, so the score counted the outcome as right.
- **Why it matters:** the gate defers a posting only when the two judges disagree. When both are wrong the same way,
  nothing reaches a person. Had H10 been open, a suitable posting would have been refused unseen.
- **Siddi, D14:** "What concerns me most is H10. Both your judgment and the rules filter disagreed with my label,
  and the closed status prevented that mistake from affecting the final score. This shows that agreement between
  two judges doesn't necessarily mean they're correct."
- **Likely shared cause:** "analyst" is in neither the persona's `target_title_keywords` nor the filter's
  `role_words`. See `eval/README.md`, "Unresolved limitations" 1.
- **Not changed:** no tuning and no second held-out run (D13, D14).

### Also recorded in `eval/README.md`

- **D07:** the location defect, fixed with a regression test (filter v1.3).
- **D07 again:** after the fix, Claude's verdict changed between two live runs. Live recall is 0.67; the replay
  gives 1.00.
- **D05 and D10:** one judge was wrong each time and the gate deferred correctly. Left as they are.
- **The held-out score:** 10 of 10 with only 2 suitable live postings is too small a sample to show reliability.

The evaluation results are in [evidence/evalset/](../evidence/evalset/). The issue log is
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md).
