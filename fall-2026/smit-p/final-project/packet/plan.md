# Plan

## Executive summary

The app can produce a draft even if a provider fails. I check the run status and missing costs before I trust the schedule. For an edit, I compare the saved version with the proposal before deciding.

## From request to saved trip

| Step and dependency | Evidence passed forward | What stops or changes the path |
|---|---|---|
| 1. Validate the form and normalize dates, budget and fuel inputs | [Trip data](../backend/waypoint/tripdata.py) keeps the entered currency and conversion basis when applicable. | Invalid ranges return 422. A destination that can’t be resolved stops planning. |
| 2. Use the location and dates to gather candidates | Place IDs, hours, source revisions, transport options, hotel results and provider errors feed the planner. | Optional lookups can fail independently. Missing prices stay out of the known total. |
| 3. Choose the editor or planner from configuration | [Run history](../backend/waypoint/trips.py) records engine and status. Model runs can include tool traces and token usage. | A failed initial model run can fall back to rules. A failed model edit stops without applying a substitute. |
| 4. Build and check the draft | The [validator](../backend/waypoint/validator.py) returns issues. [Budget lines](../backend/waypoint/budget.py) show amounts and omissions. Dated facts are in the API response. | A rejected model submission can retry. A fitting event missed twice can become a warning. If fixed costs alone exceed budget, changing stops cannot close the gap. Initial drafts with errors are marked `draft_with_errors`. |
| 5. Request an edit against the saved version | [Edit comparison](../backend/waypoint/edit.py) checks other days, shared constraints, fixed stops and validation errors. | Unsupported rules requests, no change or a failed check produce no gate. An existing budget overrun can remain if it doesn’t increase. |
| 6. Show the proposal and wait | The [drawer](../frontend/app/components/GatePanel.tsx) shows changed stops, totals, checks and the proposal hash. | A wrong hash or stale version prevents application. Defer leaves the proposal open. Refuse closes it with the original plan intact. |
| 7. Apply only after approval | The server rechecks the edit and records a [decision](../evidence/2026-12-18-gate.jsonl). An accepted change increments the version. | A failed recheck returns `blocked_by_checks`. Restarting loses in-memory trips and pending gates. |

## Limits

The [model loop](../backend/waypoint/claude_agent.py) stops on acceptance, refusal, truncation or exhaustion. Defaults allow ten calls, 16,000 output tokens per call and 32,000 per run. The input threshold is checked before the next call. A response with over 32 tool calls stops the loop. [Shared and session quotas](../README.md#local-access-and-usage-limits) bound attempts. They don’t guarantee a dollar cost.

[Controlled failure](pre-mortem.md) · [Observed outcomes](evidence.md)

---

Chapter 15 · 4 of 10 · Next → [Gates](gates.md)
