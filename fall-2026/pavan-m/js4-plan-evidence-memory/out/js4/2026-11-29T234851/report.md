# JS4 run 2026-11-29T234851

Live run

- S2 source: `out/runs/2026-11-29T234851` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 1 | 121 | 63d04b8cf780 |
| lever:palantir | out/memory/lever_palantir.json | 1 | 301 | f6adf655d1a8 |
| ashby:openai | out/memory/ashby_openai.json | 1 | 877 | 444e5403e6b5 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 121 | 0 | 0 | 121 | written v2 |
| lever:palantir | ok | 301 | 0 | 0 | 301 | written v2 |
| ashby:openai | ok | 877 | 0 | 0 | 877 | written v2 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 2 |
| requests.total | 6 |
| postings.greenhouse:gleanwork | 121 |
| diff.greenhouse:gleanwork.new | 0 |
| diff.greenhouse:gleanwork.gone | 0 |
| diff.greenhouse:gleanwork.still | 121 |
| postings.lever:palantir | 301 |
| diff.lever:palantir.new | 0 |
| diff.lever:palantir.gone | 0 |
| diff.lever:palantir.still | 301 |
| postings.ashby:openai | 877 |
| diff.ashby:openai.new | 0 |
| diff.ashby:openai.gone | 0 |
| diff.ashby:openai.still | 877 |
| filter.greenhouse:gleanwork.REJECT | 116 |
| filter.greenhouse:gleanwork.KEEP | 5 |
| filter.lever:palantir.REJECT | 294 |
| filter.lever:palantir.CANNOT TELL | 7 |
| filter.ashby:openai.REJECT | 860 |
| filter.ashby:openai.KEEP | 17 |
| filter.total.KEEP | 22 |
| filter.total.REJECT | 1270 |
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

- notes `out/notes.md` version 2 -> 4, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=2 read v2 wrote v4
  - W2: ok=True attempts=1 read v2 wrote v3

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
