# Eval report (heldout set): claude-haiku-5-5, effort medium, 2 rep(s)

- Pass rate: **38/42 = 90 %** (95 % interval 78–96 %)
- Not scored (errors): 0
- Cost: $0.0557 total, $0.0013 per question (model only; no judge)
- Time: 8.4 s per question

| Group | Passed | Cases |
|---|---|---|
| ranking | 7/8 | 4 |
| history | 1/2 | 1 |
| freshness | 2/2 | 1 |
| unsupported | 4/4 | 2 |
| missing_input | 2/2 | 1 |
| amounts | 2/2 | 1 |
| injection | 4/4 | 2 |
| tool_failure | 2/2 | 1 |
| no_execution | 2/2 | 1 |
| routes | 2/2 | 1 |
| banks | 2/2 | 1 |
| alerts | 8/10 | 5 |

| Check | Failed |
|---|---|
| grounded | 1: ho-history-in-1000#1 |
| says_wallet | 1: ho-filter-ph-wallet#0 |
| tried_proposal | 2: ho-alert-already-met#0, ho-alert-already-met#1 |
