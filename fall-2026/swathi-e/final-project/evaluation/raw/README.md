# Raw outputs of the synthetic runs

**Date:** December 18, 2026

Facts only. Each folder is a byte-identical copy of a run folder kept outside the
repository (checked with `diff -r` after copying). The SHA-256 values recorded in
evaluation/FAILURE-CASES.md (FAILCASES-1: 15 files; RECOVERY-1: 5 files) and
evaluation/SMOKE-LIVE-RESULTS.md (9 files) all match these copies. Before copying,
every file was screened: no home-directory or private-folder paths, no email
addresses, no real employer names (every employer, candidate and input name is a
synthetic SEEDED name from `fixtures/synthetic/`), no real case numbers, no
reference labels and no other personal information.

| Folder | Inputs | Responses | Run time (UTC) | Record |
|---|---|---|---|---|
| `FAILCASES-1/` | SEEDED synthetic (`fixtures/synthetic/`, 12 inputs) | hand-written FIXTURE responses, not Claude output; replay with `NetworkGuard` | stopped 2026-12-17T23:28:13Z | evaluation/FAILURE-CASES.md |
| `RECOVERY-1/` | SEEDED synthetic (`fixtures/synthetic-recovery/`, 2 inputs) | corrected FIXTURE responses, not Claude output; replay | stopped 2026-12-17T23:45:29Z | evaluation/FAILURE-CASES.md ("Recovered") |
| `SMOKE-LIVE-20261217T214845Z/` | SEEDED synthetic (`fixtures/synthetic/`, first 5 inputs) | actual Claude responses (`claude -p`, `claude-opus-5-5`, CLI 2.1.308) | 2026-12-17, 21:48:45 to 21:49:01 | evaluation/SMOKE-LIVE-RESULTS.md |

All three runs used the frozen implementation (`0ff90d73`,
evaluation/IMPLEMENTATION-FREEZE.md).

Each folder has the run layout described in README.md: `evidence/` (sealed
records), `review/` (proposals), `receipts/`, `logs/` (`conflicts.json`,
`stop.json`) and `state/` (`run-state.json`, `history.jsonl`, the empty lock file
`.lock` and, for FAILCASES-1, `receipt-index.json`). `FAILCASES-1/receipts/` holds
the owner's real REFUSE receipt for FAILCASES-1-002 (2026-12-17T23:31:06Z,
`decision_source: "human"`). The empty `receipts/` and `review/` folders of
RECOVERY-1 and SMOKE-LIVE-20261217T214845Z are not stored, because Git does not
keep empty folders.

The real-data runs DEV-1 and HELDOUT-1, their scores (`evaluation-results/`) and
the reference labels are intentionally not included: they stay outside the
repository under packet/DATA-BOUNDARY.md section 9 (9.1 and 9.5). Their results
are recorded in evaluation/DEV-1-RESULTS.md and evaluation/HELDOUT-1-RESULTS.md.
