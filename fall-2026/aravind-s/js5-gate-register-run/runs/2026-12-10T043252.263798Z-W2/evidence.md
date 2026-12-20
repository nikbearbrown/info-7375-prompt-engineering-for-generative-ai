# Evidence for run 2026-12-10T043252.263798Z-W2

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | greenhouse-verkada |  | pass | yes | read: HTTP 200, JSON, 349 postings, each with an id (attempt 1) |
| counts.postings | greenhouse-verkada |  | pass | yes | the saved answer lists 349 postings |
| counts.new | greenhouse-verkada |  | pass | yes | 7 ids in the answer are not seen in memory version 4 |
| counts.gone | greenhouse-verkada |  | pass | yes | 5 ids listed in memory version 4 are not in the answer |
| counts.kept+rejected+cannot_tell | greenhouse-verkada |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 6 kept, 343 rejected and 0 cannot tell match verdicts.json and add up to 349 |
| board status | lever-palantir |  | pass | yes | read: HTTP 200, JSON, 309 postings, each with an id (attempt 1) |
| counts.postings | lever-palantir |  | pass | yes | the saved answer lists 309 postings |
| counts.new | lever-palantir |  | pass | yes | 1 ids in the answer are not seen in memory version 4 |
| counts.gone | lever-palantir |  | pass | yes | 0 ids listed in memory version 4 are not in the answer |
| counts.kept+rejected+cannot_tell | lever-palantir |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 302 rejected and 0 cannot tell match verdicts.json and add up to 309 |
| board status | greenhouse-no-such-board-js2-test |  | pass | yes | the trace agrees (the board answered HTTP 404, not 200); a board not read writes nothing, so its answer is not needed here |
| gone | greenhouse-verkada | 5302617007 | pass | yes | listed in memory version 4 and not in the answer |
| gone | greenhouse-verkada | 4970809007 | pass | yes | listed in memory version 4 and not in the answer |
| gone | greenhouse-verkada | 4288855007 | pass | yes | listed in memory version 4 and not in the answer |
| gone | greenhouse-verkada | 5185633007 | pass | yes | listed in memory version 4 and not in the answer |
| gone | greenhouse-verkada | 5266076007 | pass | yes | listed in memory version 4 and not in the answer |
