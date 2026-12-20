# Pre-mortem

## Executive summary
The easiest mistake to miss is a stop disappearing on a day I didn’t ask to edit. The test below checks whether the app catches that before it asks me to approve anything.

## What was on record before implementation

The [original scaffold](../evidence/2026-12-07-initial-premortem.txt) at `a8dde5d` on December 7 listed a silent change to day 3 and an invented price as possible failures. The next commit, `ce4c148`, introduced the core checks. The [original roadmap](../evidence/2026-12-07-roadmap-risks.txt) also flagged a setup failure for a new user and proposed an offline fallback.

The early note gave examples. It didn’t include a confidence score or a completed response plan. The details below were added after implementation. The replay tested the same risk in the opposite direction when a day 2 request changed day 1.

To check the sequence in a Git checkout, run `git log --reverse --oneline -- packet/pre-mortem.md backend/waypoint/edit.py`. The archive includes the two original excerpts because it omits Git history.

## Detection, recovery and residual risk
I own the recovery. If another day changes, reject the proposal, turn off the fault and retry from the same version. Even a clean retry could leave an awkward gap between stops.

A second risk is a missing fare. I’d compare the provider response with the budget lines and leave the fare out of the known total if there’s no quote. The traveler could still mistake that subtotal for the full cost.

## Supporting files
- backend/waypoint/faults.py — `touch_other_day`, the switch that injects the failure (`WAYPOINT_FAULT=edit_touches_other_day`)
- backend/waypoint/edit.py — `check_edit`, the independent check expected to catch it
- backend/waypoint/trips.py — `propose_edit` (`rejected_by_checks`) and `decide_gate` (`blocked_by_checks`)
- backend/tests/test_backend.py — `ControlledFailure` unit tests (not the live trigger)
- [eval/failures/README.md](../eval/failures/README.md) — failures that already happened (F1–F15)

## Controlled check planned on 2026-12-15

For a local rules trip with stops on both days, I expect a day 2 edit with `WAYPOINT_FAULT=edit_touches_other_day` to lose a day 1 stop in the proposal. My confidence is 95%. The existing day 1 test covers the reverse direction, and `check_edit` compares every other day before opening a gate. I expect `immutable_day_changed`, no new gate and no change to the saved plan or version. With the switch off, the same request should reach review.

This prediction covers the fixture run. The [browser prediction](../PREDICTIONS.md) used 90% confidence because a live trip might lack a neighboring stop. [Evidence](evidence.md) records both outcomes.

---

Chapter 15 · 6 of 10 · Next → [Evidence](evidence.md)
