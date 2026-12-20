# Predictions

Write the "Before the run" part yourself, before running anything. Append "After the run"; never rewrite the part above it.
The first two questions below were suggested by Claude on 2026-12-13 for two checks that have not been run yet; the answers are Smit's. (A docker-compose question was dropped on 2026-12-14 because Claude ran that check first, so a prediction would come after the result.)

## Before the run
Date:
Question: With `WAYPOINT_FAULT=edit_touches_other_day` set, will "make day 2 more relaxed" on a live trip be stopped before a gate opens (`rejected_by_checks`), with the trip unchanged?
Expected result:
Confidence and reason:
## After the run — append, do not rewrite above
Actual output and evidence path:
Difference from prediction:
Prediction held:

## Before the run
Date:
Question: On the first push to GitHub, will the CI workflow (.github/workflows/ci.yml) pass both jobs?
Expected result:
Confidence and reason:
## After the run — append, do not rewrite above
Actual output and evidence path:
Difference from prediction:
Prediction held:

## Controlled check planned on 2026-12-15

For a local rules trip with stops on both days, I expect a day 2 edit with `WAYPOINT_FAULT=edit_touches_other_day` to lose a day 1 stop in the proposal. My confidence is 95%. The existing day 1 test covers the reverse direction, and `check_edit` compares every other day before opening a gate. I expect `immutable_day_changed`, no new gate and no change to the saved plan or version. With the switch off, the same request should reach review.

This prediction follows implementation and the earlier unit test. It covers a separate fixture run.


**Fixture result, 2026-12-15.** The prediction held. The fault dropped Lunch Place from day 1. The edit checker returned `immutable_day_changed` and `rejected_by_checks`. Zero gates opened. Clearing the switch and retrying opened one gate for day 2 alone. The saved plan matched the original at version 1 both times. See `evidence/day2-check.txt`. The live run remains separate.

## Browser run · December 15, 2026 · Before the run

I expect “make day 2 more relaxed” to fail before the review drawer opens when `WAYPOINT_FAULT=edit_touches_other_day` is on. My confidence is **90%**. The fixture caught a missing stop, but the browser will build a different itinerary. It needs a stop on another day for the switch to remove. I expect `immutable_day_changed`, version 1 and no saved changes. After turning the switch off, I expect the same request to reach review. Refusing it should leave the original stops in place.

## Browser run · December 15, 2026 · After the run

**The prediction held.** On trip `b6d06fb6`, the edit removed Running Goose from day 1 of the proposal. The independent check returned `rejected_by_checks` with `immutable_day_changed` for day 1. The browser showed the rejection and no drawer opened. The server reported zero open gates.

Clearing the fault in the running backend kept the original trip and browser session intact. The identical request then opened gate `3dce70841397` for day 2 alone. Refusing it left version 1 unchanged. The saved plan’s SHA-256 was `b8438417f1d47685fc8fb3e36e8b0e0e1d6a8234aecbf576b1d1639d5124bb06` before the edit, after rejection and after refusal (sorted-key JSON). The [two log entries](evidence/2026-12-15-browser.jsonl) record the injected fault and the decision. The hash in the decision identifies the proposal, separate from the saved plan.
