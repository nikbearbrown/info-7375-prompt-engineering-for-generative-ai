# Evidence for run 2026-11-25T104927.685037Z-W2

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | greenhouse-verkada |  | pass | yes | read: HTTP 200, JSON, 349 postings, each with an id (attempt 1) |
| counts.postings | greenhouse-verkada |  | pass | yes | the saved answer lists 349 postings |
| counts.new | greenhouse-verkada |  | pass | yes | 1 ids in the answer are not seen in memory version 0 |
| counts.gone | greenhouse-verkada |  | pass | yes | 0 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | greenhouse-verkada |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 342 rejected and 0 cannot tell match verdicts.json and add up to 349 |
| board status | lever-palantir |  | pass | yes | read: HTTP 200, JSON, 307 postings, each with an id (attempt 1) |
| counts.postings | lever-palantir |  | pass | yes | the saved answer lists 307 postings |
| counts.new | lever-palantir |  | pass | yes | 0 ids in the answer are not seen in memory version 0 |
| counts.gone | lever-palantir |  | pass | yes | 0 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | lever-palantir |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 300 rejected and 0 cannot tell match verdicts.json and add up to 307 |
| board status | greenhouse-no-such-board-js2-test |  | pass | yes | the trace agrees (the board answered HTTP 404, not 200); a board not read writes nothing, so its answer is not needed here |
| new | greenhouse-verkada | 9999999001 | pass | yes | the id is in the answer and not seen in memory version 0 |
| live | greenhouse-verkada | 9999999001 | pass | yes | the id is in the counted answer; note: the saved answer's received_at is 2026-11-20 |
| location | greenhouse-verkada | 9999999001 | pass | no | preferred (San Mateo, CA: preferred) |
| work authorization | greenhouse-verkada | 9999999001 | pass | no | every one of the 0 sentence(s) the checker's pattern finds is on the line, and every claimed sentence is in the text |
| pay | greenhouse-verkada | 9999999001 | pass | no | no pay in the claim and none in the text by the checker's pattern |
