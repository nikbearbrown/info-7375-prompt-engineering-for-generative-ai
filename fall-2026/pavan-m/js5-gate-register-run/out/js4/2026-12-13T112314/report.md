# JS4 run 2026-12-13T112314

Live run

- S2 source: `out/runs/2026-12-13T112314` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 5 | 108 | 05d76cbe6441 |
| lever:palantir | out/memory/lever_palantir.json | 5 | 309 | eae68fabd2c1 |
| ashby:openai | out/memory/ashby_openai.json | 5 | 905 | bae1ce7d7d69 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 108 | 0 | 0 | 108 | written v6 |
| lever:palantir | ok | 309 | 0 | 0 | 309 | written v6 |
| ashby:openai | ok | 904 | 0 | 1 | 904 | written v6 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 0 |
| requests.total | 4 |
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
| diff.ashby:openai.gone | 1 |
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
- liveness: nothing_to_check
- Ashby liveness: same-source only (no independent endpoint)

## Watchers (S4)

- notes `out/notes.md` version 10 -> 12, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v10 wrote v11
  - W2: ok=True attempts=2 read v10 wrote v12

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
