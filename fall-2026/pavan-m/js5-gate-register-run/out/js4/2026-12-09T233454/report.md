# JS4 run 2026-12-09T233454

Live run

- S2 source: `out/runs/2026-12-09T233454` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 3 | 120 | f7d5b0f9dddc |
| lever:palantir | out/memory/lever_palantir.json | 3 | 299 | 94000101fee8 |
| ashby:openai | out/memory/ashby_openai.json | 3 | 873 | ff4c86a60f98 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 112 | 10 | 18 | 102 | written v4 |
| lever:palantir | ok | 309 | 16 | 6 | 293 | written v4 |
| ashby:openai | ok | 877 | 102 | 98 | 775 | written v4 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 0 |
| requests.total | 4 |
| postings.greenhouse:gleanwork | 112 |
| diff.greenhouse:gleanwork.new | 10 |
| diff.greenhouse:gleanwork.gone | 18 |
| diff.greenhouse:gleanwork.still | 102 |
| postings.lever:palantir | 309 |
| diff.lever:palantir.new | 16 |
| diff.lever:palantir.gone | 6 |
| diff.lever:palantir.still | 293 |
| postings.ashby:openai | 877 |
| diff.ashby:openai.new | 102 |
| diff.ashby:openai.gone | 98 |
| diff.ashby:openai.still | 775 |
| filter.greenhouse:gleanwork.REJECT | 107 |
| filter.greenhouse:gleanwork.KEEP | 5 |
| filter.lever:palantir.REJECT | 302 |
| filter.lever:palantir.CANNOT TELL | 7 |
| filter.ashby:openai.REJECT | 860 |
| filter.ashby:openai.KEEP | 17 |
| filter.total.KEEP | 22 |
| filter.total.REJECT | 1269 |
| filter.total.CANNOT TELL | 7 |

## Checks (S6)

- recompute_diff: greenhouse:gleanwork pass, lever:palantir pass, ashby:openai pass
- location_verbatim: 22/22 KEEP locations supported verbatim
- rescore (same code, determinism only): 0 mismatches
- liveness: nothing_to_check
- Ashby liveness: same-source only (no independent endpoint)

## Watchers (S4)

- notes `out/notes.md` version 6 -> 8, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v6 wrote v7
  - W2: ok=True attempts=1 read v7 wrote v8

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
