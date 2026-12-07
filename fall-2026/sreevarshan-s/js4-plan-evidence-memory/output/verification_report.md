# Verification report (Step 5)

cross_check rows recompute the expected value from output/liveness_results.json, not from the code that wrote the summary. trace_check rows compare the summary with output/trace.jsonl, the run's own record; they catch a summary that disagrees with its trace, not a bug that corrupts both.

| Row | Summary checked | Claim | Expected | Actual | Result | Check type |
|---|---|---|---|---|---|---|
| summary.json 1 | summary.json | live_count matches live entries in liveness_results.json | 35 | 35 | pass | cross_check |
| summary.json 2 | summary.json | every top_5_by_score posting is live in liveness_results.json (same board, id, title) | all listed postings live; at least 1 listed | 5 of 5 live | pass | cross_check |
| summary.json 3 | summary.json | gone_count matches gone entries in liveness_results.json | 12 | 12 | pass | cross_check |
| summary.json 4 | summary.json | trace.jsonl records the actions, including write_summary for this run_label | at least 1 action, and a write_summary action with run_label 'run_1' | 6 actions; write_summary for 'run_1' found | pass | trace_check |
| summary.json 5 | summary.json | live_count matches live_postings recorded in trace.jsonl | 35 | 35 | pass | trace_check |
| summary_with_error.json 1 | summary_with_error.json | live_count matches live entries in liveness_results.json | 35 | 45 | fail | cross_check |
| summary_with_error.json 2 | summary_with_error.json | every top_5_by_score posting is live in liveness_results.json (same board, id, title) | all listed postings live; at least 1 listed | 5 of 5 live | pass | cross_check |
| summary_with_error.json 3 | summary_with_error.json | gone_count matches gone entries in liveness_results.json | 12 | 12 | pass | cross_check |
| summary_with_error.json 4 | summary_with_error.json | trace.jsonl records the actions, including write_summary for this run_label | at least 1 action, and a write_summary action with run_label 'run_1' | 6 actions; write_summary for 'run_1' found | pass | trace_check |
| summary_with_error.json 5 | summary_with_error.json | live_count matches live_postings recorded in trace.jsonl | 35 | 45 | fail | trace_check |

## Planted error

| Row | Field | Original | Planted | Result |
|---|---|---|---|---|
| planted_error | live_count | 35 | 45 | caught |

Caught by: live_count matches live entries in liveness_results.json (cross_check: expected 35, got 45); live_count matches live_postings recorded in trace.jsonl (trace_check: expected 35, got 45)
