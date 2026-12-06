# Run report: 20261206T220807Z-trigger3-watcher-B-SIMULATED

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 3 |
| added | 0 |
| removed | 0 |
| live_checked | 0 |
| gone | 0 |
| claims_total | 0 |
| claims_supported | 0 |

Mode: **SIMULATED**. Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | api | 200 | 3 | 2026-12-06T22:08:07.809Z | a95322ed7bab |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 0 | 0 | 3 |

## Liveness (single-posting endpoint)

No posting was checked in this run.

## Claims and verdicts

claude calls: 0 (none)

No claims were verified in this run.

## instruction_like_text

None found.

## Edges

12 edge checks, 0 failed.


## Notes

- STALE_WRITE: memory moved from v1 to v2 (written by 20261206T220807Z-trigger3-watcher-A-SIMULATED) after this run read it. The run re-read v2, re-applied its own results onto it, and tried the compare-and-swap once more.
