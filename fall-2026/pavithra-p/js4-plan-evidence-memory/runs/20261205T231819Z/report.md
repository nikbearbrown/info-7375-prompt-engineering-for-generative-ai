# Run 20261205T231819Z

Started 2026-12-05T23:18:19Z, finished 2026-12-05T23:19:07Z. Status: finished, 1 expected failure.

S0 plan check: pass (plan-check.txt).

Memory: version 1 before the run, 3 after.

## Watchers

| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |
|---|---|---|---|---|---|---|---|---|
| A | greenhouse:pinterest, greenhouse:figma | committed | 1 | 2 | 0 | 20 | 4 | 24.355 |
| B | lever:spotify, ashby:ramp, lever:no-such-board | committed | 1 | 3 | 1 | 11 | 4 | 41.665 |

Watcher A reached: lookups.

Watcher B: write rejected: version 2 exists (state.v2.json). It re-read the newest version, re-applied only its own changes and wrote once more.

## Summary (S9)

Claude, 2026-12-05T23:19:01Z: This run had 4 boards checked with 1 boards failed, showing 572 listed postings that include 57 new and 26 gone, with 8 shortlisted for you, while 13 not listed and 35 cannot tell remain unconfirmed. Verification took 31 lookups made, which left 22 claims supported, 2 claims unsupported, and 6 claims cannot tell.

## C6 (S10): accepted

| Count | Summary says | Recomputed | Match |
|---|---|---|---|
| boards_checked | 4 | 4 | yes |
| boards_failed | 1 | 1 | yes |
| lookups_made | 31 | 31 | yes |
| new | 57 | 57 | yes |
| listed | 572 | 572 | yes |
| gone | 26 | 26 | yes |
| not_listed | 13 | 13 | yes |
| cannot_tell | 35 | 35 | yes |
| shortlisted | 8 | 8 | yes |
| claims_supported | 22 | 22 | yes |
| claims_unsupported | 2 | 2 | yes |
| claims_cannot_tell | 6 | 6 | yes |


The watchers' own reported counts match the recomputed counts.

## PLANTED check (S11)

PLANTED: listed changed from 572 to 99 by agent4/summary.py; not a Claude answer
C6 on the PLANTED copy: rejected.
- listed: the summary says 99, recomputed from the trace and memory 572
- the paragraph says 99 listed, recomputed 572
