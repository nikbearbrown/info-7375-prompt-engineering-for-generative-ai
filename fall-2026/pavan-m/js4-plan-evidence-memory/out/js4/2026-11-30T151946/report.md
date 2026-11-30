# JS4 run 2026-11-30T151946

Live run

- S2 source: `out/runs/2026-11-30T151946` (incomplete)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | out/memory/greenhouse_gleanwork.json | 2 | 121 | c5300ec18cee |
| lever:palantir | out/memory/lever_palantir.json | 2 | 301 | ca23b0fb0da3 |
| ashby:openai | out/memory/ashby_openai.json | 2 | 877 | afccb9618d77 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 120 | 0 | 1 | 120 | written v3 |
| lever:palantir | ok | 299 | 1 | 3 | 298 | written v3 |
| ashby:openai | ok | 873 | 9 | 13 | 864 | written v3 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 4 |
| requests.liveness | 3 |
| requests.total | 7 |
| postings.greenhouse:gleanwork | 120 |
| diff.greenhouse:gleanwork.new | 0 |
| diff.greenhouse:gleanwork.gone | 1 |
| diff.greenhouse:gleanwork.still | 120 |
| postings.lever:palantir | 299 |
| diff.lever:palantir.new | 1 |
| diff.lever:palantir.gone | 3 |
| diff.lever:palantir.still | 298 |
| postings.ashby:openai | 873 |
| diff.ashby:openai.new | 9 |
| diff.ashby:openai.gone | 13 |
| diff.ashby:openai.still | 864 |
| filter.greenhouse:gleanwork.REJECT | 115 |
| filter.greenhouse:gleanwork.KEEP | 5 |
| filter.lever:palantir.REJECT | 292 |
| filter.lever:palantir.CANNOT TELL | 7 |
| filter.ashby:openai.REJECT | 856 |
| filter.ashby:openai.KEEP | 17 |
| filter.total.KEEP | 22 |
| filter.total.REJECT | 1263 |
| filter.total.CANNOT TELL | 7 |

## Checks (S6)

- recompute_diff: greenhouse:gleanwork pass, lever:palantir pass, ashby:openai pass
- location_verbatim: 22/22 KEEP locations supported verbatim
- rescore (same code, determinism only): 0 mismatches
- liveness: run
- Ashby liveness: same-source only (no independent endpoint)
  - greenhouse:gleanwork 4732667005 claim=gone status=404 -> supported
  - greenhouse:gleanwork 4006734005 claim=live (KEEP) status=200 -> supported
  - greenhouse:gleanwork 4428090005 claim=live (KEEP) status=200 -> supported

## Watchers (S4)

- notes `out/notes.md` version 4 -> 6, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v4 wrote v5
  - W2: ok=True attempts=1 read v5 wrote v6

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
