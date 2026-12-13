# Run 20261207T015823Z

Started 2026-12-07T01:58:23Z, finished 2026-12-07T01:58:32Z. Status: finished, 1 expected failure.

S0 plan check: pass (plan-check.txt).

Memory: version 3 before the run, 5 after.

## Watchers

| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |
|---|---|---|---|---|---|---|---|---|
| A | greenhouse:pinterest, greenhouse:figma | committed | 3 | 5 | 1 | 20 | 0 | 5.133 |
| B | lever:spotify, ashby:ramp, lever:no-such-board | committed | 3 | 4 | 0 | 1 | 0 | 2.938 |

Watcher A: write rejected: version 4 exists (state.v4.json). It re-read the newest version, re-applied only its own changes and wrote once more.

Watcher A reached: lookups.

## Summary (S9)

Claude, 2026-12-07T01:58:29Z: This run had 4 boards checked with 1 boards failed, finding 572 listed, 0 new, 16 gone, 13 not listed, 19 cannot tell, and 8 shortlisted. Across 21 lookups made, there were 22 claims supported, 2 claims unsupported, and 6 claims cannot tell.

## C6 (S10): accepted

| Count | Summary says | Recomputed | Match |
|---|---|---|---|
| boards_checked | 4 | 4 | yes |
| boards_failed | 1 | 1 | yes |
| lookups_made | 21 | 21 | yes |
| new | 0 | 0 | yes |
| listed | 572 | 572 | yes |
| gone | 16 | 16 | yes |
| not_listed | 13 | 13 | yes |
| cannot_tell | 19 | 19 | yes |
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
