# Job-search run 20261208T161424Z (LIVE)

## Needs your attention

Nothing needs your attention.

## Result

- Exit: **finished** (code 0)
- Boards file: `config/boards_openai.json`
- This is the agent's own report, not an independent check. Independent check: `python3 -m checks.independent_check out/runs/20261208T161424Z`
- Succeeded: openai
- Failed: none
- Never tried: none

## Boards

| board | ATS | status | HTTP | attempts | postings seen | duplicates | new |
| --- | --- | --- | --- | --- | --- | --- | --- |
| openai | ashby | ok | 200 | 1 | 886 | 0 | 0 (baseline) |

## New postings

- openai: baseline run; every current id was recorded and none is reported as new.
- No new postings on any board that succeeded.

## Budget use

- Requests: 1 of 8
- Boards started: 1 of 4
- Elapsed: 0.545 s of 90 s (per request: 20 s)
- Claude calls: 0 of 0

## Notes

- A 200 with zero postings fails the board (`empty_after_nonempty`) if its saved state had postings; with no saved state, or an empty one, it is a valid empty board (GATE.md error-policy log, 2026-11-10).
