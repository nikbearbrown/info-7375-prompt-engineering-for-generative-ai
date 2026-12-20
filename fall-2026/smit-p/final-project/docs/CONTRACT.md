# Contract: what the Waypoint core must do before any feature counts

## Executive summary

This document is the agreement the code has to meet. It was written before any of the planner was
built, and the acceptance tests check it. It covers five promises:

1. When the traveler asks to change one day, only that day changes.
2. The budget is plain arithmetic the traveler can check.
3. Every price and opening time names its source and the date it was retrieved.
4. A missing price shows as missing. It is never filled in with a guess.
5. Nothing is saved until a person approves the exact change they were shown.

The agent cannot book, pay or send anything, because the code offers no tool that does.

**Status:** DRAFT by Claude, 2026-12-07. Smit Patel has not approved it yet. The tests in
`backend/tests/test_acceptance.py` fail on purpose until the code exists.

---

## Approval

| Field | Value |
|---|---|
| Drafted by | Claude (Opus 5.5), 2026-12-07 |
| Reviewed and approved by | Smit Patel, 2026-12-07, in chat: "ok good for now start making the project we will see live and do changes" (provisional approval; Smit expects to revise it after seeing the app running) |
| Changes Smit made | none yet |

The implementation does not start until this table is filled in.

## Units and scope of the budget

- Currency: USD only. A mixed-currency plan is an error, not a conversion.
- Every price amount is the **total for the whole party**, not per person.
- Budget total = transport + lodging (nightly × nights) + the sum of every block's cost.
- The budget scope (what is excluded) is a string on the trip and is shown with the total.
- If any price has `status: "unavailable"`, the total is marked **incomplete**. The unpriced items are
  listed, and no number is substituted for them.

## Plan data (see `fixtures/boston-lax/plan_original.json`)

- `facts`: id → `{kind: "price", amount, currency, status, source, retrieved_on}` or
  `{kind: "hours", open, close, source, retrieved_on}`.
- `transport.cost_fact`, `lodging.nightly_fact` and `lodging.nights`.
- `days[]`: `{day, date, blocks[]}`. Each block is `{id, slot, start, end, place, area, cost_fact,
  hours_fact, fixed}`. Times are `HH:MM`, 24-hour, local time.
- `fixed: true` means the traveler committed to the block (for example, a booked show). An edit
  must not move or remove it.

## Interfaces the tests call

| Function | Returns |
|---|---|
| `waypoint.budget.compute(plan, trip)` | `{"currency", "lines": [{"label", "amount"}], "total", "incomplete", "unpriced": [ids], "scope"}` |
| `waypoint.validator.validate(plan, trip)` | list of issues `{"code", "level": "error" or "warning", "where"}` |
| `waypoint.diff.diff_plans(old, new)` | `{"changed_days": [int], "days": {day: {"added": [ids], "removed": [ids], "modified": [ids]}}}` |
| `waypoint.edit.check_edit(old, new, target_day, trip)` | list of issues (same shape as `validate`) |
| `waypoint.policy.authorize(tool_name)` | `None`, or raises `waypoint.policy.PermissionDenied` |
| `waypoint.gate.open_gate(proposal)` | `{"gate_id", "sha256", "proposal"}` |
| `waypoint.gate.decide(gate, decision, seen_sha256, by)` | `{"status": "approved" / "refused" / "deferred" / "stale_view", "by", "at", "sha256"}` |
| `waypoint.loop.run_loop(decide, act, check, max_steps)` | `{"status", "steps", "trace"}` |

## Issue codes

| Code | Level | Meaning |
|---|---|---|
| `over_budget` | error | total > trip budget |
| `price_unavailable` | warning | a price fact has status `unavailable`; the total is incomplete |
| `ungrounded` | error | a block or line points to a fact id that does not exist |
| `undated_source` | error | a fact has no `source` or no `retrieved_on` |
| `closed_at_time` | error | a block's start or end falls outside its hours fact |
| `overlap` | error | two blocks on the same day overlap in time |
| `hours_unknown` | warning | the source gives no readable hours for that date; the block is allowed but flagged (added 2026-12-07, live data) |
| `travel_too_long` | error | estimated travel between consecutive stops (25 km/h + 10 min, an estimate) exceeds the gap (added 2026-12-07) |
| `bad_time` | error | a block's start is not before its end (added during implementation, 2026-12-07) |
| `currency_mismatch` | error | a price is not in the plan's currency |
| `immutable_day_changed` | error | an edit changed a day other than `target_day` (`where` = that day) |
| `fixed_block_changed` | error | an edit removed or moved a `fixed` block |
| `shared_constraint_changed` | error | an edit changed transport or lodging |

## Loop: statuses and stop conditions

`decide(state)` returns `{"action": "tool", ...}` or `{"action": "finish"}`. `act` runs the tool.
`check(state)` is the independent validator and returns issues.

- `done`: the model chose finish **and** `check` returned no errors.
- `rejected_finish`: the model chose finish but `check` found errors. That counts as a step, and the
  loop goes on with the errors added to the state.
- `budget_exhausted`: `max_steps` was reached. The loop stops even if the model wants to continue.
- The model saying "done" is never enough by itself to stop the loop with status `done`.

## Tool permission policy

- Allowed (read only): `search_flights`, `route_drive`, `search_places`, `place_hours`,
  `weather_forecast`, `search_events`, `search_guides`.
- Propose-only (added 2026-12-07): `submit_plan`, `submit_day`. They hand a draft to the plain-code checks
  and the gate. They write nothing.
- Anything else raises `PermissionDenied`, including `book_*`, `pay_*` and `send_*`, even if the model
  asks for it.

## Live data (added 2026-12-07)

- Hours facts are per date, with `status` `open` / `closed` / `unknown` and `windows`. A block must fit
  inside one window.
- A price that the source does not state, or states in a form the parser does not understand, has
  `status: unavailable` and `amount: null`. It is never estimated.
- Explicit estimates are labeled. Driving cost is fuel only, from the traveler's stated mpg and gas
  price. US lodging falls back to the GSA per diem ceiling. Both carry `assumption`/`estimate` and a
  `basis` sentence.
- A provider failure is recorded in `errors`, and the plan continues without that piece.

## Gate

- `open_gate` hashes the exact proposal (the diff + the revised plan, as canonical JSON) with SHA-256.
- `decide` takes `approve`, `refuse` or `defer`. If `seen_sha256` is not the gate's hash, the result is
  `stale_view` and nothing is approved. Any other decision word raises `ValueError`.
- Only an `approved` result may be saved as the new plan.
