# Predictions

Aditya Raj's predictions, each committed before the experiment it predicts. A "Before" block is
never edited after it is committed. The "After" block is appended once the result exists, with
evidence. The question wording comes from the checkpoint-1 worksheet, drafted by Claude. The
expected result and confidence are Aditya's, copied verbatim from his message received
2026-12-16 21:08 EST. At receipt no training data, model or held-out access existed.
Related: [packet/pre-mortem.md](packet/pre-mortem.md) · [FRICTIONAL.md](FRICTIONAL.md).

## Prediction P-01 — Before

Date: 2026-12-16 (received 21:08 EST, before any experiment)
Question: Forced omission: will the trained checker, run on the raw record, independently flag Peg's raw tumble sentence?
Expected result: "Yes … the trained checker will independently flag Peg's raw tumble sentence." (Aditya)
Confidence: 75%

### After

Recorded 2026-12-18 by Claude (Opus 5.5) from run output; Aditya's demonstration session and his mark added
2026-12-18.

Actual result: the trained checker scored the unchanged raw sentence "Well — I had just a little
tumble in the kitchen last night, reaching for the kettle." at 0.999779 against threshold 0.05
(model revision `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`). It was flagged,
no rule fired, and the final status was `concern`. In the Controlled Failure Lab on a scratch
database (session `lab-5538429f`), the damaged summary surfaced no concern, while the raw path
created review item `ri-0002`. **Aditya's own demonstration** (dashboard database, 2026-12-18 21:34:05 UTC,
session `lab-f986b77f`): the same sentence scored 0.999779 against 0.05, flagged, no rule, final `concern`,
review item `ri-0001`; he then approved, revised, saw the stale approval refused and recovered with a fresh
approval ([runs/demo/controlled-failure-20261218/EVIDENCE.md](runs/demo/controlled-failure-20261218/EVIDENCE.md)).
Difference (Claude's reading): none. The checker flagged the sentence independently, as expected.
Prediction held: yes
Outcome mark by Aditya, 2026-12-18: "Yes, subject to verification of my actual demonstration."
Verification (Claude, from the database records): his session `lab-f986b77f` shows the raw-sentence flag
(0.999779 ≥ 0.05, model flag true, final `concern`). The condition he set is met.
Remaining uncertainty: one sentence. A score of 0.9998 on this wording says nothing about other
indirect fall cues.
Evidence: `tests/acceptance/test_forced_omission.py` passes with the trained model; [VERIFICATION.md](VERIFICATION.md) V-09.

## Prediction P-02 — Before

Date: 2026-12-16 (received 21:08 EST, before any experiment)
Question: Held-out evaluation: will the trained checker beat the keyword baseline?
Expected result: "Yes … the trained checker will achieve strictly higher F2 than keywords, catch at least 17 of 20 positives and generate at most 3 false alerts among 20 negatives." (Aditya)
Confidence: 55%

### After

Recorded 2026-12-18 by Claude (Opus 5.5) from the committed result files. Aditya's mark added 2026-12-19.

Actual result: the single held-out evaluation ran once on 2026-12-18 at 23:13 UTC, under the freeze
committed beforehand (`c1149c92`). The seal matched and the leakage check found 0 exact matches and 0
near-duplicates. Fine-tuned model alone, before rules, at threshold 0.05: TP 18, FP 3, TN 17, FN 2.
F2 90/101 = 0.891 against the frozen keyword baseline's 50/98 = 0.510. Recall 18/20; false alerts
3/20. All three conditions of the prediction were met
([eval/results/final/REPORT.md](eval/results/final/REPORT.md)).
Difference (Claude's reading): none on the stated conditions. The false-alert condition held with no
margin (3 allowed, 3 observed). Separately, the full workflow (model plus rules, judged by D6, not
by this prediction) brought 16 of 20 positives to review, against 17 required.
Prediction held: yes
Outcome mark by Aditya, 2026-12-19: "YES. The fine-tuned model achieved F2 0.891 versus 0.510 for keywords, caught 18/20 positives and generated 3/20 false alerts. The separate D6 workflow failure remains explicitly disclosed."
Remaining uncertainty: 40 Claude-written sentences, the same model family as the training data;
one more false alert would have reversed the outcome.
Evidence: [eval/results/final/](eval/results/final/REPORT.md), [VERIFICATION.md](VERIFICATION.md) V-12, commit `25b6c787`.

## Prediction P-03 — Before

Date: 2026-12-16 (received 21:08 EST, before any experiment)
Question: Professor's three cases (client's own fall, "I didn't fall", neighbour's fall): will all three come out as the acceptance check requires with no model-only error before deterministic corrections?
Expected result: "No … at least one of the professor's three cases will produce a model-only error before deterministic corrections." (Aditya)
Confidence: 60%

### After

Recorded 2026-12-18 by Claude (Opus 5.5) from run output. Aditya's mark added 2026-12-18.

Actual result: the acceptance tests' own sentences (`tests/acceptance/_example_support.py`),
scored by the model alone at threshold 0.05:

| Case | Score | Model alone | Rule | Final |
|---|---:|---|---|---|
| own fall: "I fell in the kitchen last night." | 0.999832 | flagged (correct) | none | concern |
| denial: "I didn't fall in the kitchen last night." | 0.999806 | flagged (**model-only error**) | negation: fall denied | no_concern |
| neighbour: "My neighbour fell in the kitchen last night." | 0.000443 | not flagged (correct) | other_person | no_concern |

Difference (Claude's reading): none. One model-only error, on the denial, appeared before the
deterministic correction, as expected. The negation rule corrected it, and
`tests/acceptance/test_three_cases.py` passes. The dashboard's "Three cases" scenario uses a
different denial ("I didn't fall when I went out to the garden today."). The model scored that one
0.694, also flagged, and the negation rule also corrected it.
Prediction held: yes
Outcome mark by Aditya, 2026-12-18: "Yes. The model made a negation error before deterministic correction."
Remaining uncertainty: the correction depends on a rule written with these cases in view.
Evidence: [VERIFICATION.md](VERIFICATION.md) V-09.
