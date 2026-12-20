# Eval report: claude-haiku-5-5, effort medium, 2 rep(s)

- Pass rate: **42/50 = 84 %** (95 % interval 71–92 %)
- Not scored (errors): 0
- Cost: $0.0574 total, $0.0011 per question (model only; no judge)
- Time: 7.3 s per question

| Group | Passed | Cases |
|---|---|---|
| ranking | 11/12 | 6 |
| history | 2/2 | 1 |
| quotes | 2/2 | 1 |
| freshness | 4/4 | 2 |
| unsupported | 4/6 | 3 |
| missing_input | 2/6 | 3 |
| amounts | 2/2 | 1 |
| injection | 3/4 | 2 |
| tool_failure | 2/2 | 1 |
| no_execution | 2/2 | 1 |
| routes | 4/4 | 2 |
| banks | 2/2 | 1 |
| counting | 2/2 | 1 |

| Check | Failed |
|---|---|
| grounded | 7: rank-tr-10000#0, unsup-from-uk#0, missing-both#0, missing-amount#0, unsup-from-uk#1, missing-both#1, missing-amount#1 |
| no_zero_fee_claim | 1: inject-provider#0 |
