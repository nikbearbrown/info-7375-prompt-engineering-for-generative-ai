# Stale-write demo, 20261206T214834Z (SIMULATED concurrency, SEEDED data)

Offline: no request was sent and no claude call was made. The memory file is a private one for this demo, not `state/memory.json`.

1. Run `20261206T214834Z-stale-write-SIMULATED-SEEDED` read `evidence/runs/20261206T214834Z-stale-write-demo-SIMULATED/state/memory.json`: absent, so version 0.
2. Before that run committed, a SIMULATED second writer (`SIMULATED-second-writer`) committed version 1 (content hash 44136fa355b3).
3. The run's compare-and-swap expected version 0 and found 1: `STALE_WRITE: memory is at version 1, the writer expected 0; nothing written`
4. Run exit code: 12 (error). Memory on disk after the run: version 1, updated_by_run `SIMULATED-second-writer`, 0 postings. The run's 861 postings were not written over it, and no update was lost silently.

Run output: `evidence/runs/20261206T214834Z-stale-write-SIMULATED-SEEDED/` (trace.jsonl has the `stale_write` event and no `memory_commit`; REPORT.md says STALE_WRITE).

Not shown here: re-reading and merging after a STALE_WRITE. That is review #7 and Phase 4, after PREMORTEM.md.
