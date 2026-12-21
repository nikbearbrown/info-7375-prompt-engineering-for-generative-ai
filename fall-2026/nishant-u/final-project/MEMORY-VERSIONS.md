# MEMORY VERSIONS — Job-Search Agent 4

Every version of memory/memory.json, plus the two sandbox copies used by R2 and R3, with the run, the writer and what changed. Taken from each worker's `commit.json` and `proposal.json` in runs/. Written 2026-11-29, after the runs.

"records" counts the records the proposal touched. "status" counts status changes on records that already existed. "facts" counts claims stored with their verdict and provenance (verified ones, plus unverified or contradicted ones with their reason).

## memory/memory.json (the real memory)

| version | run | writer | expected_version | what changed | git commit |
|---|---|---|---|---|---|
| 0 | (setup) | `python -m agent4 init-memory` | — | empty memory: `{"version": 0, "postings": {}}` | created just before R0; committed only as part of `27ce6d0` (by then at v2) |
| 1 | R0 `2026-11-29-r0-replay` (replay of saved 2026-11-10 responses) | W-GH | 0 | +160 new records (faire 68, instacart 92), observed_at 2026-11-10T18:08:03Z; 99 facts from 23 filter-accepted postings | `27ce6d0` |
| 2 | R0 | W-ASHBY | 1 | +22 new records (poshmark), observed_at 2026-11-10T18:08:03Z; 0 facts (FILTER v2 accepted no poshmark posting) | `27ce6d0` |
| 3 | R1 `2026-11-29-r1-live` (LIVE) | W-GH | 2 | 205 records: +45 new; 6 → gone (per-job 404 in this run); 31 → unconfirmed (beyond the 6 checks); 123 listed records got last_seen 2026-11-29T22:21:05Z; 4 facts | `7b0b5a0` |
| 4 | R1 | W-ASHBY | 3 | 28 records: +6 new; 7 → absent_from_list (never gone); 15 listed records got last_seen; 5 facts | `7b0b5a0` |

## Sandbox copies (writes allowed only inside their own runs/<run_id>/)

| copy | started from | run | writer | expected_version | result |
|---|---|---|---|---|---|
| `runs/2026-11-29-r2-replay/memory/memory.json` | v2 (`git show 27ce6d0:memory/memory.json`) | R2 (replay of R1's bodies; both snapshots before either commit) | W-GH | 2 | committed → sandbox v3 (the same 205 records as real v3) |
| same | sandbox v3 | R2 | W-ASHBY | 2 | **stale**: current 3, expected 2; memory unchanged; proposal kept at `runs/2026-11-29-r2-replay/W-ASHBY/proposal.json`; no retry |
| `runs/2026-11-29-r3-seeded/memory/memory.json` | v4 (`git show 7b0b5a0:memory/memory.json`) | R3 (seeded and constructed) | W-GH | 4 | committed → sandbox v5: +1 new record (the CONSTRUCTED posting `greenhouse:faire:constructed-injection-1`, 4 facts); 168 listed records got last_seen |

R4 (PLANTED) wrote no memory.

The real memory ends at **version 4** (its last change was in commit `7b0b5a0`, R1). R2 and R3 did not touch it.

## After the amendment (PLAN.md amendment 2026-11-29, after R0–R4; commit `f98a28b`)

| copy | started from | run | writer | expected_version | what changed |
|---|---|---|---|---|---|
| `runs/2026-11-29-r5-replay-amended/memory/memory.json` | v2 (`git show 27ce6d0:memory/memory.json`) | R5 `2026-11-29-r5-replay-amended` (replay of R1's saved bodies; per-job checks from R1's saved results only) | W-GH | 2 | sandbox v3: 205 records: +45 new; 3 → gone (R1's saved 404s); 34 → unconfirmed; 123 last_seen; 4 facts |
| same | sandbox v3 | R5 | W-ASHBY | 3 | sandbox v4: 28 records: +6 new; 7 → absent_from_list; 15 last_seen; 5 facts |

Compared with R1 on the same bodies: R1 (v2 rules) sent all 6 checks to faire and set 6 gone and 31 unconfirmed. R5 (amended rules) picked 3 faire and 3 instacart candidates. The 3 faire picks replayed R1's saved 404s, so they are gone. The 3 instacart picks have no saved response and are `unchecked (replay has no live check)`. With the 31 beyond the 6-check limit, that leaves 34 unconfirmed, and the exit is `incomplete`, "deferred checks: 34 unchecked". All 34 unconfirmed postings are candidates again against the same bodies (`checks/unconfirmed-stay-candidates.json`).

The real memory/memory.json is still **version 4**, written by R1 under the v2 rules. Its 31 `unconfirmed` records become P4 candidates again at the next live run.

### R6 (LIVE, after the amendment), on the real memory

| version | run | writer | expected_version | what changed |
|---|---|---|---|---|
| 5 | R6 `2026-11-29-r6-live` (LIVE, 22:35:55Z) | W-GH | 4 | 199 records: 0 new; 6 previously-unconfirmed postings → gone (live per-job 404s: faire 8820806002, 8821004002, 8821336002; instacart 7951938, 8084089, 8084090); 25 stay unconfirmed; 168 listed records got last_seen |
| 6 | R6 | W-ASHBY | 5 | 21 records: last_seen only (no new, no absences) |

The real memory now ends at **version 6**. R6's exit is `incomplete`, "deferred checks: 25 unchecked".
