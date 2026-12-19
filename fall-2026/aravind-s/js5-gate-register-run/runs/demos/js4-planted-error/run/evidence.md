# Evidence for run 2026-11-25T104925.921983Z-W2

Blocking claims failed: 2; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | greenhouse-verkada |  | pass | yes | read: HTTP 200, JSON, 348 postings, each with an id (attempt 1) |
| counts.postings | greenhouse-verkada |  | pass | yes | the saved answer lists 348 postings |
| counts.new | greenhouse-verkada |  | fail | yes | the summary says 99, but 0 ids in the answer are not seen in memory version 0 |
| counts.gone | greenhouse-verkada |  | pass | yes | 0 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | greenhouse-verkada |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 6 kept, 342 rejected and 0 cannot tell match verdicts.json and add up to 348 |
| board status | lever-palantir |  | pass | yes | read: HTTP 200, JSON, 307 postings, each with an id (attempt 1) |
| counts.postings | lever-palantir |  | pass | yes | the saved answer lists 307 postings |
| counts.new | lever-palantir |  | fail | yes | the summary says 99, but 0 ids in the answer are not seen in memory version 0 |
| counts.gone | lever-palantir |  | pass | yes | 0 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | lever-palantir |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 300 rejected and 0 cannot tell match verdicts.json and add up to 307 |
| board status | greenhouse-no-such-board-js2-test |  | pass | yes | the trace agrees (the board answered HTTP 404, not 200); a board not read writes nothing, so its answer is not needed here |
