# Trace of run 2026-11-28T235430.917309Z-W1

| Step | Time (UTC) | Kind | What happened |
|---:|---|---|---|
| 1 | 23:54:30 | run_start | run_id: 2026-11-28T235430.917309Z-W1; worker: W1; source: live; plan_version: 1.1; budgets: {"boards": 5, "requests": 10, "claude_calls": 0, "seconds": 600, "notes": 400, "checker_seconds": 60}; code_sha256: e3c3f99558b0dff0fcb855a692a629b52bcc25334cacdbb5ecccf95b1dd84c36; git_head: 887e7c0b06ac37b3f486fcdb053fc9191a32f42a; pause_before_write: None |
| 2 | 23:54:30 | memory_read | board: ashby-openai; version: 1; file: state/ashby-openai.v1.json; sha256: d8cd19aaa45097592805c1df430c9cb18ef161def29e96f5d18c13708d965fca |
| 3 | 23:54:30 | notes_read | version: 2; file: state/notes.v2.json; sha256: ea47e6e3182f174d48b312ea4814ecfee04d8cbb6b530a93975f6b19e2872c73 |
| 4 | 23:54:30 | filter | filter_version: 1.1; section7_sha256: 6db6f018985a408d4c09231d71d8057135e459ca66d1a8093593ac2129be2aa9 |
| 5 | 23:54:30 | approval_needed | boards: []; given: False; reason: None |
| 6 | 23:54:30 | leftovers | files: []; why: temporary files a stopped run left in state/; nothing reads them, and a JS4 run never removes a file there (PLAN.md v1.1) |
| 7 | 23:54:30 | permission | board: ashby-openai; url: https://api.ashbyhq.com/posting-api/job-board/openai; allowed: True |
| 8 | 23:54:30 | request | board: ashby-openai; attempt: 1; retry: False; method: GET; url: https://api.ashbyhq.com/posting-api/job-board/openai; requests_used: 1 |
| 9 | 23:54:31 | answer | board: ashby-openai; attempt: 1; status: 200; bytes: 14668988; sha256: ed2e35fcccac271e0ed416a26732eae65dcab1df7ebf112e343facdae5921abe; file: runs/2026-11-28T235430.917309Z-W1/boards/ashby-openai/attempt-1.json.gz; seconds: 0.49 |
| 10 | 23:54:31 | parse | board: ashby-openai; postings: 876; mapped_from: ashby |
| 11 | 23:54:31 | board_status | board: ashby-openai; status: read; reason: ; attempt: 1 |
| 12 | 23:54:31 | diff | board: ashby-openai; memory_version: 1; baseline: False; new: 1; gone: 1 |
| 13 | 23:54:33 | summary | files: ["summary.json", "summary.md"]; claims: 0; gone: 1 |
| 14 | 23:54:33 | checker | command: ["/opt/homebrew/opt/python@3.12/bin/python3.12", "-I", "tools/check_claims.py", "runs/2026-11-28T235430.917309Z-W1", "--state", "state"]; checker_sha256: 6c29123c5430b4d4e403588ae69d917e62d132e69ebab318d09f8f115098be1b; exit: 0; output_sha256: 16c97241cdfc607ef0664aa06a83922e9eeda3d076bfd5073f69152a049daf43; seconds: 0.1 |
| 15 | 23:54:33 | notes_write | version: 3; added: 1; sha256: 4082f541afcd530eea52d4c24b095fb7cd693ea8efe538776e5086f464ba995c; file: state/notes.v3.json |
| 16 | 23:54:33 | memory_write | board: ashby-openai; version: 2; sha256: 96111ca0ce65021fe4b243c8dd727d56ee227d02df2175764257681eb1d7849a; file: state/ashby-openai.v2.json |
| 17 | 23:54:33 | exit | status: finished; code: 0; reasons: [] |
