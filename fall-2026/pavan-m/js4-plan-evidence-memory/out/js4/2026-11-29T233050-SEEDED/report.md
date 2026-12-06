# JS4 run 2026-11-29T233050-SEEDED

**SEEDED RUN** — SEEDED: replay of saved responses in out/runs/2026-11-29T175540; no network

- S2 source: `out/runs/2026-11-29T175540` (SEEDED replay)
- Filter: FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)
- Exit code: **1** (priority 3>2>4>1>0)

## Memory loaded (S1)

| board | origin | version on disk | live before | sha256 |
|---|---|---|---|---|
| greenhouse:gleanwork | data/js3_state_nov25/greenhouse_gleanwork.json (migrated from JS3 state (Nov 25), run unknown) | 0 | 143 | 5d8708e5510e |
| lever:palantir | data/js3_state_nov25/lever_palantir.json (migrated from JS3 state (Nov 25), run unknown) | 0 | 318 | f3e2d9b54238 |
| ashby:openai | data/js3_state_nov25/ashby_openai.json (migrated from JS3 state (Nov 25), run unknown) | 0 | 1012 | 0d4bf9b0b1a6 |
| greenhouse:pavan-js2-no-such-board | none (no JS4 memory, no JS3 state): baseline | 0 | 0 | - |

## Boards

| board | fetch | postings | new | gone | still | memory |
|---|---|---|---|---|---|---|
| greenhouse:gleanwork | ok | 121 | 0 | 22 | 121 | written v1 |
| lever:palantir | ok | 301 | 0 | 17 | 301 | written v1 |
| ashby:openai | ok | 877 | 3 | 138 | 874 | written v1 |
| greenhouse:pavan-js2-no-such-board | failed | - | - | - | - | skipped (fetch failed; memory untouched) |

## Counts

| field | value |
|---|---|
| requests.s2 | 0 |
| requests.liveness | 0 |
| requests.total | 0 |
| postings.greenhouse:gleanwork | 121 |
| diff.greenhouse:gleanwork.new | 0 |
| diff.greenhouse:gleanwork.gone | 22 |
| diff.greenhouse:gleanwork.still | 121 |
| postings.lever:palantir | 301 |
| diff.lever:palantir.new | 0 |
| diff.lever:palantir.gone | 17 |
| diff.lever:palantir.still | 301 |
| postings.ashby:openai | 877 |
| diff.ashby:openai.new | 3 |
| diff.ashby:openai.gone | 138 |
| diff.ashby:openai.still | 874 |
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
- liveness: not_run_seeded — SEEDED replay: no liveness requests
- Ashby liveness: same-source only (no independent endpoint)

## Watchers (S4)

- notes `out/notes.md` version 0 -> 2, entries this run: W1, W2
- W1 and W2 run the same code on different boards: not independent opinions.
  - W1: ok=True attempts=1 read v0 wrote v1
  - W2: ok=True attempts=1 read v1 wrote v2

## Exit reasons

- [1] greenhouse:pavan-js2-no-such-board: fetch failed (bad_board)
