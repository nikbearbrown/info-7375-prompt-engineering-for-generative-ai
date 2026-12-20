# NOT a held-out result: post-fix check (rules only, re-gathered) after the impossible-drive-route bug found by the held-out run

Model for agent and baseline: `claude-haiku-5-5`. Costs are computed from token counts at list prices, not read from a bill.
Every number below comes from plain-code checks (validator, edit checker, budget), not from a model's opinion.

| system | cases | plan_done | plans_with_0_errors | plan_errors_total | outside_day_window | notable_scheduled/fit | over_budget | invented_prices | edit_done | edit_only_target_day | edit_0_errors | edit_more_relaxed | crashes | usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rules | 1 | 1 | 1 | 0 | 0 | 0/0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0.0 |

## Per case

### bos-lisbon (edit day 2)
Missing parts: driving route: router returned an impossible route (40 km by road for 5130 km in a straight line); no driving option
- **rules**: plan done, 14 stops, errors {}, outside window 0, notable 0/0, known $3151.82 of $3500.0 · edit done: changed days [2], errors {}, stops 4→4 · 0.0 s, $0.0
