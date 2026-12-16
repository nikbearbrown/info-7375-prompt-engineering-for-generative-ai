# JS4 run 2026-12-13T112612

Live run

- S2 source: `out/runs/2026-12-13T112612` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 6 | 108 | 41512e8e2ff2 |
| lever:palantir | out/memory/lever_palantir.json | 6 | 309 | b03f7535518c |
| ashby:openai | out/memory/ashby_openai.json | 6 | 904 | 59c1490ac6dd |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 108 | 0 | 0 | 108 | written v7 |
| lever:palantir | ok | 309 | 0 | 0 | 309 | written v7 |
| ashby:openai | ok | 904 | 0 | 0 | 904 | written v7 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 2 |
| requests.total | 6 |
| postings.greenhouse:gleanwork | 108 |
| diff.greenhouse:gleanwork.new | 0 |
| diff.greenhouse:gleanwork.gone | 0 |
| diff.greenhouse:gleanwork.still | 108 |
| postings.lever:palantir | 309 |
| diff.lever:palantir.new | 0 |
| diff.lever:palantir.gone | 0 |
| diff.lever:palantir.still | 309 |
| postings.ashby:openai | 904 |
| diff.ashby:openai.new | 0 |
| diff.ashby:openai.gone | 0 |
| diff.ashby:openai.still | 904 |
| filter.greenhouse:gleanwork.REJECT | 103 |
| filter.greenhouse:gleanwork.KEEP | 5 |
| filter.lever:palantir.REJECT | 302 |
| filter.lever:palantir.CANNOT TELL | 7 |
| filter.ashby:openai.REJECT | 887 |
| filter.ashby:openai.KEEP | 17 |
| filter.total.KEEP | 22 |
| filter.total.REJECT | 1292 |
| filter.total.CANNOT TELL | 7 |

## Checks (S6)

- recompute_diff: greenhouse:gleanwork pass, lever:palantir pass, ashby:openai pass
- location_verbatim: 22/22 KEEP locations supported verbatim
- rescore (same code, determinism only): 0 mismatches
- liveness: run
- Ashby liveness: same-source only (no independent endpoint)
  - greenhouse:gleanwork 4006734005 claim=live (KEEP) status=200 -> supported
  - greenhouse:gleanwork 4428090005 claim=live (KEEP) status=200 -> supported

## Watchers (S4)

- notes `out/notes.md` version 12 -> 14, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v12 wrote v13
  - W2: ok=True attempts=1 read v13 wrote v14

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
