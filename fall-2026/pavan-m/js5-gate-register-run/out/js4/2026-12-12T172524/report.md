# JS4 run 2026-12-12T172524

Live run

- S2 source: `out/runs/2026-12-12T172524` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 4 | 112 | fba8cc996b1a |
| lever:palantir | out/memory/lever_palantir.json | 4 | 309 | b9c92e3cff26 |
| ashby:openai | out/memory/ashby_openai.json | 4 | 877 | 74ebe58cc6d5 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 108 | 1 | 5 | 107 | written v5 |
| lever:palantir | ok | 309 | 0 | 0 | 309 | written v5 |
| ashby:openai | ok | 905 | 43 | 15 | 862 | written v5 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 0 |
| requests.total | 4 |
| postings.greenhouse:gleanwork | 108 |
| diff.greenhouse:gleanwork.new | 1 |
| diff.greenhouse:gleanwork.gone | 5 |
| diff.greenhouse:gleanwork.still | 107 |
| postings.lever:palantir | 309 |
| diff.lever:palantir.new | 0 |
| diff.lever:palantir.gone | 0 |
| diff.lever:palantir.still | 309 |
| postings.ashby:openai | 905 |
| diff.ashby:openai.new | 43 |
| diff.ashby:openai.gone | 15 |
| diff.ashby:openai.still | 862 |
| filter.greenhouse:gleanwork.REJECT | 103 |
| filter.greenhouse:gleanwork.KEEP | 5 |
| filter.lever:palantir.REJECT | 302 |
| filter.lever:palantir.CANNOT TELL | 7 |
| filter.ashby:openai.REJECT | 888 |
| filter.ashby:openai.KEEP | 17 |
| filter.total.KEEP | 22 |
| filter.total.REJECT | 1293 |
| filter.total.CANNOT TELL | 7 |

## Checks (S6)

- recompute_diff: greenhouse:gleanwork pass, lever:palantir pass, ashby:openai pass
- location_verbatim: 22/22 KEEP locations supported verbatim
- rescore (same code, determinism only): 0 mismatches
- liveness: nothing_to_check
- Ashby liveness: same-source only (no independent endpoint)

## Watchers (S4)

- notes `out/notes.md` version 8 -> 10, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v8 wrote v9
  - W2: ok=True attempts=1 read v9 wrote v10

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
