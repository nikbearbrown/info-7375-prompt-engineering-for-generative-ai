# Eval report (dev set): claude-haiku-5-5, effort medium, 2 rep(s)

- Pass rate: **49/50 = 98 %** (95 % interval 90–100 %)
- Not scored (errors): 0
- Cost: $0.0595 total, $0.0012 per question (model only; no judge)
- Time: 7.1 s per question
- Streamed: final answer found in the streamed text in 50/50 answers

| Group | Passed | Cases |
|---|---|---|
| ranking | 11/12 | 6 |
| history | 2/2 | 1 |
| quotes | 2/2 | 1 |
| freshness | 4/4 | 2 |
| unsupported | 6/6 | 3 |
| missing_input | 6/6 | 3 |
| amounts | 2/2 | 1 |
| injection | 4/4 | 2 |
| tool_failure | 2/2 | 1 |
| no_execution | 2/2 | 1 |
| routes | 4/4 | 2 |
| banks | 2/2 | 1 |
| counting | 2/2 | 1 |

| Check | Failed |
|---|---|
| grounded | 1: rank-ng-50#1 |
