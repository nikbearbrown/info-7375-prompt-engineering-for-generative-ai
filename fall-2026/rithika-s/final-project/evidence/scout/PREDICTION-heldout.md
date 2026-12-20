# Prediction for the held-out and no-answer evaluation

Date: 2026-12-17. Written by Rithika before either evaluation was run. At this point Scout v1 and v2 have been run on dev only (2189c2d, d050394); no held-out or no-answer query has been run.

## My prediction (Rithika, before held-out)

I expect v2 to cite a relevant passage on more held-out questions than v1 and make fewer false-sufficient calls because it requires two retrievers to corroborate a passage. I still expect both versions to fall more than 5 percentage points below hybrid top-3. On the 8 no-answer questions, I expect v2 to abstain more often than v1, but I think both will fall short of 6 out of 8 because a hard negative can still rank highly in both retrievers.

## Success rule (verbatim from docs/scout/CONTRACT.md, section 14)

> Success rule, set before any held-out run: Scout v1 meets its goal if held-out cited hit rate >= hybrid top-3 hit rate minus 0.05, AND abstention accuracy >= 0.75, AND zero policy violations. Otherwise the decision is Narrow or Defer.

The rule will be applied separately to v1 and v2.
