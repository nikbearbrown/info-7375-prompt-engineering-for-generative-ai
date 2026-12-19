# Evidence for run 2026-11-26T054502.390755Z-W2

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | greenhouse-verkada |  | pass | yes | read: HTTP 200, JSON, 350 postings, each with an id (attempt 1) |
| counts.postings | greenhouse-verkada |  | pass | yes | the saved answer lists 350 postings |
| counts.new | greenhouse-verkada |  | pass | yes | 17 ids in the answer are not seen in memory version 0 |
| counts.gone | greenhouse-verkada |  | pass | yes | 15 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | greenhouse-verkada |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 6 kept, 344 rejected and 0 cannot tell match verdicts.json and add up to 350 |
| board status | lever-palantir |  | pass | yes | read: HTTP 200, JSON, 305 postings, each with an id (attempt 1) |
| counts.postings | lever-palantir |  | pass | yes | the saved answer lists 305 postings |
| counts.new | lever-palantir |  | pass | yes | 3 ids in the answer are not seen in memory version 0 |
| counts.gone | lever-palantir |  | pass | yes | 5 ids listed in memory version 0 are not in the answer |
| counts.kept+rejected+cannot_tell | lever-palantir |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 7 kept, 298 rejected and 0 cannot tell match verdicts.json and add up to 305 |
| board status | greenhouse-no-such-board-js2-test |  | pass | yes | the trace agrees (the board answered HTTP 404, not 200); a board not read writes nothing, so its answer is not needed here |
| gone | greenhouse-verkada | 5226752007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5198175007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5132351007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5255102007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5195753007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5270495007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 4987436007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5268223007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5267190007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5148169007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5089108007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5246191007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5018489007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 4866879007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | greenhouse-verkada | 5231662007 | pass | yes | listed in memory version 0 and not in the answer |
| gone | lever-palantir | b81be534-e1d6-4946-8121-1e1360d4d030 | pass | yes | listed in memory version 0 and not in the answer |
| gone | lever-palantir | 395a4483-fc3d-4b77-a500-501923fd0976 | pass | yes | listed in memory version 0 and not in the answer |
| gone | lever-palantir | 4d29249a-d7e8-4c39-880d-3b35d7b2f6f6 | pass | yes | listed in memory version 0 and not in the answer |
| gone | lever-palantir | d5486403-c050-4920-b2e0-91b69b61ebb2 | pass | yes | listed in memory version 0 and not in the answer |
| gone | lever-palantir | 2aa14e4f-d406-486e-9aa8-6ff3358d70a0 | pass | yes | listed in memory version 0 and not in the answer |
