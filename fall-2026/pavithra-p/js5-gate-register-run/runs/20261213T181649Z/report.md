# Run 20261213T181649Z

Started 2026-12-13T18:16:49Z, finished 2026-12-13T18:17:12Z. Status: finished, 1 expected failure.

S0 plan check: pass (plan-check.txt).

Memory: version 5 before the run, 7 after.

## Watchers

| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |
|---|---|---|---|---|---|---|---|---|
| A | greenhouse:pinterest, greenhouse:figma | committed | 5 | 6 | 0 | 20 | 1 | 9.697 |
| B | lever:spotify, ashby:ramp, lever:no-such-board | committed | 5 | 7 | 1 | 20 | 1 | 19.209 |

Watcher A reached: lookups.

Watcher B: write rejected: version 6 exists (state.v6.json). It re-read the newest version, re-applied only its own changes and wrote once more.

Watcher B reached: lookups.

## Summary (S9)

Claude, 2026-12-13T18:17:09Z: This run had 4 boards checked with 1 boards failed, finding 462 listed, 41 new, 36 gone, 21 not listed, and 126 cannot tell, from which 8 shortlisted were picked. Across 40 lookups made, the claims came out as 25 claims supported, 3 claims unsupported, and 7 claims cannot tell.

## C6 (S10): accepted

| Count | Summary says | Recomputed | Match |
|---|---|---|---|
| boards_checked | 4 | 4 | yes |
| boards_failed | 1 | 1 | yes |
| lookups_made | 40 | 40 | yes |
| new | 41 | 41 | yes |
| listed | 462 | 462 | yes |
| gone | 36 | 36 | yes |
| not_listed | 21 | 21 | yes |
| cannot_tell | 126 | 126 | yes |
| shortlisted | 8 | 8 | yes |
| claims_supported | 25 | 25 | yes |
| claims_unsupported | 3 | 3 | yes |
| claims_cannot_tell | 7 | 7 | yes |


The watchers' own reported counts match the recomputed counts.

## PLANTED check (S11)

PLANTED: listed changed from 462 to 99 by agent4/summary.py; not a Claude answer
C6 on the PLANTED copy: rejected.
- listed: the summary says 99, recomputed from the trace and memory 462
- the paragraph says 99 listed, recomputed 462
