# Trace of run 2026-12-10T043252.263740Z-W1

| Step | Time (UTC) | Kind | What happened |
|---:|---|---|---|
| 1 | 04:32:52 | run_start | run_id: 2026-12-10T043252.263740Z-W1; worker: W1; source: live; plan_version: 1.1; budgets: {"boards": 5, "requests": 10, "claude_calls": 0, "seconds": 600, "notes": 400, "checker_seconds": 60}; code_sha256: f261f7d8cae807708e6df4a9b0c51e13cc307bd08fcff2547e002f48b0def12b; git_head: 792e22fe2d5e4bc4c0cc1513b1cb80f983bbd891; pause_before_write: None |
| 2 | 04:32:52 | memory_read | board: ashby-openai; version: 4; file: state/ashby-openai.v4.json; sha256: ff5a91af5082d4d6c212c902ebcae0f0b40301af750a77eb6794425484ddfb41 |
| 3 | 04:32:52 | notes_read | version: 7; file: state/notes.v7.json; sha256: 8718effc091fb036c3d81d0eb1c89398c01c3207c222fca857a06937014f9950 |
| 4 | 04:32:52 | filter | filter_version: 1.1; section7_sha256: 6db6f018985a408d4c09231d71d8057135e459ca66d1a8093593ac2129be2aa9 |
| 5 | 04:32:52 | approval_needed | boards: []; given: False; reason: None |
| 6 | 04:32:52 | leftovers | files: []; why: temporary files a stopped run left in state/; nothing reads them, and a JS4 run never removes a file there (PLAN.md v1.1) |
| 7 | 04:32:52 | permission | board: ashby-openai; url: https://api.ashbyhq.com/posting-api/job-board/openai; allowed: True |
| 8 | 04:32:52 | request | board: ashby-openai; attempt: 1; retry: False; method: GET; url: https://api.ashbyhq.com/posting-api/job-board/openai; requests_used: 1 |
| 9 | 04:32:52 | answer | board: ashby-openai; attempt: 1; status: 200; bytes: 14529178; sha256: 1a2a471225241526c41ae9e1ea772505a58a22f2fee22c52ae2ee329b82839c8; file: runs/2026-12-10T043252.263740Z-W1/boards/ashby-openai/attempt-1.json.gz; seconds: 0.5 |
| 10 | 04:32:52 | parse | board: ashby-openai; postings: 877; mapped_from: ashby |
| 11 | 04:32:52 | board_status | board: ashby-openai; status: read; reason: ; attempt: 1 |
| 12 | 04:32:52 | diff | board: ashby-openai; memory_version: 4; baseline: False; new: 8; gone: 14 |
| 13 | 04:32:54 | summary | files: ["summary.json", "summary.md"]; claims: 0; gone: 14 |
| 14 | 04:32:54 | checker | command: ["/opt/homebrew/opt/python@3.12/bin/python3.12", "-I", "tools/check_claims.py", "runs/2026-12-10T043252.263740Z-W1", "--state", "state"]; checker_sha256: 6c29123c5430b4d4e403588ae69d917e62d132e69ebab318d09f8f115098be1b; exit: 0; output_sha256: 258b100e86138d380223351c96eecbba23d02a500bca65632771933b31864b86; seconds: 0.08 |
| 15 | 04:32:54 | notes_write | version: 8; added: 14; sha256: 5f73a7c60845d0aa12a272a99548ba36da949ac48f169d36b4d5596a8e57708d; file: state/notes.v8.json |
| 16 | 04:32:54 | memory_write | board: ashby-openai; version: 5; sha256: fc00084b1e1dbfa8a4352489aac9c814f1ee17bbc5f2211f2ca77adb05b39f14; file: state/ashby-openai.v5.json |
| 17 | 04:32:54 | exit | status: finished; code: 0; reasons: [] |
