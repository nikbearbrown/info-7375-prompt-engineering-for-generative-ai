# Evidence for run 2026-12-09T071256.203816Z-W2

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | greenhouse-verkada |  | pass | yes | read: HTTP 200, JSON, 345 postings, each with an id (attempt 1) |
| counts.postings | greenhouse-verkada |  | pass | yes | the saved answer lists 345 postings |
| counts.new | greenhouse-verkada |  | pass | yes | 2 ids in the answer are not seen in memory version 3 |
| counts.gone | greenhouse-verkada |  | pass | yes | 0 ids listed in memory version 3 are not in the answer |
| counts.kept+rejected+cannot_tell | greenhouse-verkada |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 6 kept, 339 rejected and 0 cannot tell match verdicts.json and add up to 345 |
| board status | lever-palantir |  | pass | yes | read: HTTP 200, JSON, 308 postings, each with an id (attempt 1) |
| counts.postings | lever-palantir |  | pass | yes | the saved answer lists 308 postings |
| counts.new | lever-palantir |  | pass | yes | 1 ids in the answer are not seen in memory version 3 |
| counts.gone | lever-palantir |  | pass | yes | 0 ids listed in memory version 3 are not in the answer |
| counts.kept+rejected+cannot_tell | lever-palantir |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 301 rejected and 0 cannot tell match verdicts.json and add up to 308 |
| board status | greenhouse-no-such-board-js2-test |  | pass | yes | the trace agrees (the board answered HTTP 404, not 200); a board not read writes nothing, so its answer is not needed here |
