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

### Unexpected behaviour in the supervised run (Siddi, D15: preserve it; the proposal is not modified)

Run `2026-12-20T02-52-00Z`, proposal fingerprint `7174258a…`. Details are in
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md) entry 15. None of the three changed a gate
decision.

1. **A false "change" in reconsideration.**
   - For 7 postings that JS5 deferred on 2026-12-13, the agent lists `content_sha256: None -> <hash>` as new evidence.
   - JS5's proposal never recorded that hash. The 12-13 texts, recomputed from the saved collection, are
     byte-identical to today's.
   - `reconsider.carry_forward` treats a field missing from the old record as a change. For a JS5 posting that both
     fresh judges accepted, this would bypass reading 6 ("no new evidence → stays deferred").
2. **"Not found in the fresh run" is wrong for 2 postings.**
   - `stripe:8464634` and `notion:a44f0b68…` are on the 2026-12-20 list with unchanged text. The fresh run evaluates
     only new and day-1 postings, so it made no evidence for them.
   - They stay deferred with 12-13 evidence. The reason text misstates why.
3. **A dependency outside the project folder.** The day-1 collection is read from JS3's folder (`js4/memory.py`
   `DAY1_DIR`). A copy of the final-project folder alone would not run.

### Found while reviewing the proposed posting (D15)

- **Claude's justification states a fact that isn't in the posting.** It says "Remote-friendly US role" for
  `stripe:8379544`, and it said the same on 2026-12-13. The posting text contains neither "remote" nor "hybrid", and
  its location field is only "US".
- **The rules filter kept the posting at exactly its keep line:** score 4 of 4, with 0 for the title.
- Detail: [evidence/supervised-run/stripe-8379544-detail.md](../evidence/supervised-run/stripe-8379544-detail.md).

### Usability: a placeholder run as written (D15)

- **What happened:** Claude gave Siddi a sign command with the placeholders `DECISION` and `"YOUR REASON"` in a
  runnable code block. Siddi ran it as written.
- **Result:** the command refused correctly (argparse, exit 2, "invalid choice: 'DECISION'"), and nothing was
  recorded.
- **Siddi, D15:** "The refusal worked correctly, but the instructions could be clearer for someone running the
  project for the first time."
- **What follows:** the README and the stranger run must show the exact allowed values and say which parts to
  replace.

### Also recorded in `eval/README.md`

- **D07:** the location defect, fixed with a regression test (filter v1.3).
- **D07 again:** after the fix, Claude's verdict changed between two live runs. Live recall is 0.67; the replay
  gives 1.00.
- **D05 and D10:** one judge was wrong each time and the gate deferred correctly. Left as they are.
- **The held-out score:** 10 of 10 with only 2 suitable live postings is too small a sample to show reliability.

The evaluation results are in [evidence/evalset/](../evidence/evalset/). The issue log is
[evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md).
