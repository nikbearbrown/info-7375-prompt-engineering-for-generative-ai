# JS4 run c8-two-worker-demo (two-worker-demo)

- **Label:** demonstration; no posting data
- **Executed at:** 2026-11-28T23:20:58.333422+00:00
- **Status:** complete
- **Requests:** 0 made; 0 blocked network attempts

## Memory (order: A reads, B reads, A commits, B commits with the old version)

- A and B both read version 4; A's commit made version 5
- B expected version 4, actual version 5: rejected
- state.json sha256 before A: d7e827f676e6c7deec973876b88f089952c9f1ee5e8f7579630c989cc9dbd232
- state.json sha256 after A: b1129106bd0055dadc959eca7106f7c4c1f689b1643ca778183038fe409ef3e9
- state.json sha256 after B's attempt: b1129106bd0055dadc959eca7106f7c4c1f689b1643ca778183038fe409ef3e9
- Rejection line: `{"actual_version": 5, "expected_version": 4, "run_id": "c8-two-worker-demo", "timestamp": "2026-11-28T23:20:58.327602+00:00", "worker": "worker-B"}`
- A's demonstration record present: True; B's absent: True; postings unchanged: True

## Notes (A then B, one shared file)

- Lines before: 64; after: 66
- sha256 of the earlier lines before: 0aac20492352915bd526fb9a6d49d672bfbaf97c0cb041210bd42357a1cd5cae
- sha256 of the earlier lines after: 0aac20492352915bd526fb9a6d49d672bfbaf97c0cb041210bd42357a1cd5cae
- New line: `{"worker": "worker-A", "run": "c8-two-worker-demo", "board": "none (demonstration)", "posting_id": "none (demonstration)", "source": "demonstration; no posting data", "status": "demonstration; no posting data", "timestamp": "2026-11-28T23:20:58.333274+00:00"}`
- New line: `{"worker": "worker-B", "run": "c8-two-worker-demo", "board": "none (demonstration)", "posting_id": "none (demonstration)", "source": "demonstration; no posting data", "status": "demonstration; no posting data", "timestamp": "2026-11-28T23:20:58.333342+00:00"}`

