# Evidence for run 2026-11-28T235430.917309Z-W1

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | ashby-openai |  | pass | yes | read: HTTP 200, JSON, 876 postings, each with an id (attempt 1) |
| counts.postings | ashby-openai |  | pass | yes | the saved answer lists 876 postings |
| counts.new | ashby-openai |  | pass | yes | 1 ids in the answer are not seen in memory version 1 |
| counts.gone | ashby-openai |  | pass | yes | 1 ids listed in memory version 1 are not in the answer |
| counts.kept+rejected+cannot_tell | ashby-openai |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 87 kept, 789 rejected and 0 cannot tell match verdicts.json and add up to 876 |
| gone | ashby-openai | 3b85fc17-403b-4ca0-81e3-21c2aec9c052 | pass | yes | listed in memory version 1 and not in the answer |
