# Premortem

The JS4 race test showed that a naive writer could lose W1's update, while the real writer preserved both updates. For JS5, I predicted that liveness could report `nothing_to_check` with zero requests; the independent check caught five Glean KEEP postings with no liveness requests, even though there were zero gone postings, because I had added a rule checking eligible KEEPs.

The recovery sent two requests and both returned HTTP 200, but the misleading `nothing_to_check` label remains unfixed in the code. I committed the prediction at 00:41 before the 11:23 trigger, so the prediction was recorded before the test.

- [JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md)
- [JS4 naive race result (CONSTRUCTED)](../../js4-plan-evidence-memory/evidence/js4/race_naive.json)
- [JS4 real race result](../../js4-plan-evidence-memory/evidence/js4/race_real.json)
- [JS5 PREDICTION.md](../evidence/controlled_failure/PREDICTION.md)
- [JS5 RESULT.md](../evidence/controlled_failure/RESULT.md)
- [Commit order](../evidence/controlled_failure/commit_order.txt)
