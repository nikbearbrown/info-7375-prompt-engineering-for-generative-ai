# 06 Premortem

Two premortems, each written before its failure was triggered.

1. **JS4:** two workers will lose each other's notes. Triggered and shown; compare-and-swap kept both. [JS4 PLAN section 8, result in JS4 premortem output]
2. **JS5:** a stale listing will put dead postings on the shortlist. Predicted 2 to 4 dead, found 1; the live recheck caught it and the gate REFUSED.

- [JS4 premortem as written](../../js4-plan-evidence-memory/PLAN.md) | expect: "the two workers will lose each other's notes"
- [JS4 premortem triggered](../../js4-plan-evidence-memory/results/premortem-triggered.txt) | expect: "LOST UPDATE"
- [JS5 prediction, committed before the trigger](../controlled-failure/PREDICTION.md) | expect: "I expect 2 to 4 of the 10 to answer 404"
- [JS5 result](../controlled-failure/failure-record.txt) | expect: "dead postings found: 1 of 10"
