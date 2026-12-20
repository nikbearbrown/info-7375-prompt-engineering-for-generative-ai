# Evidence for run 2026-12-09T071253.367729Z-W1

Blocking claims failed: 0; not checked: 0.

| Claim | Board | Posting | Result | Blocking | Why |
|---|---|---|---|---|---|
| board status | ashby-openai |  | pass | yes | read: HTTP 200, JSON, 881 postings, each with an id (attempt 1) |
| counts.postings | ashby-openai |  | pass | yes | the saved answer lists 881 postings |
| counts.new | ashby-openai |  | pass | yes | 3 ids in the answer are not seen in memory version 3 |
| counts.gone | ashby-openai |  | pass | yes | 5 ids listed in memory version 3 are not in the answer |
| counts.kept+rejected+cannot_tell | ashby-openai |  | pass | yes | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 85 kept, 796 rejected and 0 cannot tell match verdicts.json and add up to 881 |
| gone | ashby-openai | 6668417f-6878-4244-940f-9a99ae4ebcb0 | pass | yes | listed in memory version 3 and not in the answer |
| gone | ashby-openai | 5ebd5f66-75db-4a96-8d39-babc14f1c582 | pass | yes | listed in memory version 3 and not in the answer |
| gone | ashby-openai | 809d22a7-bb04-446f-a409-da323a6c327e | pass | yes | listed in memory version 3 and not in the answer |
| gone | ashby-openai | 0728d036-6057-4194-942f-34254610c18f | pass | yes | listed in memory version 3 and not in the answer |
| gone | ashby-openai | 2928f960-8f97-4bb6-aafd-3ffbe70d5ea8 | pass | yes | listed in memory version 3 and not in the answer |
