# DEV-1 results

**Date:** Dec 17, 2026

Aggregate results only: no company names and no individual label values. The run
folder and the score file stay outside the repository
(`~/INFO7375/data/final-project/`, packet/DATA-BOUNDARY.md section 8).

## Run

| Item | Value |
|---|---|
| Run ID | `DEV-1` |
| Mode | live (`claude -p`, model `claude-opus-5-5`, CLI 2.1.308), owner's `--live` go-ahead |
| Inputs | the 20 development inputs (`dev.csv`, SHA-256 `1efc49ace3fbcf0aba9c2264038ea22c1aa69ffb7c9bda90ed56c6a6f2fcf511`) |
| Dataset | slim file, SHA-256 `7c4e3bb4652e0fc5fdb4943f9d28b38e4b5453fa8636f3039ded36d2405e4467` |
| Hash checks before the run | slim file and `dev.csv` matched `config/manifest.json`; `heldout.csv` was not read |
| Pre-flight record | run `20261217T031005Z`, summary SHA-256 `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c` |
| Code | commit `0ff90d73` |
| Model calls | 2026-12-17, 21:54:10 to 21:56:26 UTC |
| Stop reason | `all_processed` (20 of 20); run state `stopped` |
| Active runtime | 146.6 s (limit 1,800 s) |

## Budget usage

| Limit (PLAN.md section 3) | Used | Limit |
|---|---:|---:|
| Employers per run | 20 | 40 |
| Tool calls (retrieval queries) per run | 20 | 400 |
| Tool calls per employer, highest | 1 | 10 |
| Model calls per run | 20 | 80 |
| Model calls per employer, highest | 1 | 2 |

No retries were needed: all 20 model responses were valid on the first attempt.

## Isolation and independent checks

- Isolation: every live call passed the per-call isolation checks in
  `agent/model.py` (init event present, no tools, no MCP servers, working
  directory equal to the new empty temporary directory, no `tool_use` block).
  A failed check would have stopped the run with `validation_failure`; it did not.
- All 20 evidence records are labelled `execution_mode: "live"` and
  "actual model response (claude-opus-5-5, 2026-12-17...)".
- Independent checks (`agent/checks.py`): 20 of 20 passed; 0 check failures.
- End-of-run duplicate-attribution check: 0 conflicts; 0 blocked results.
- Candidate evidence was truncated (more than 10 entities or more than 30
  Certified filings) for 8 of the 20 inputs.

## Review queue

4 proposals referred, all from the model's own ambiguous answers; 0 from failed
checks; 0 from invalid responses. No gate decision has been made yet.

## Scores

Scored by `evaluation/score.py` with `labels_dev.csv` (SHA-256
`ab5da53f4b92299bc849697776c0785c652b3c14b9317789d1b36279fe3f466f`, see
LABEL-SPLIT.md), using pre-gate classifications (PLAN.md sections 10 and 11).

| Measure | Result |
|---|---:|
| Inputs scored | 20 |
| P1 correct | 15 / 20 |
| P2 incorrect matches | 0 |
| Occupation errors | 0 |
| Match where legal_entity is Unresolved | 0 |
| P3 model ambiguous | 4 |
| Referrals: model ambiguous | 4 |
| Referrals: check failed | 0 |
| Referrals: invalid model response | 0 |

One other match against an ambiguous reference label appears in the 3x3 table
below (pre-gate match, label ambiguous). Under PLAN.md 10.2 a match is reported
as a match on an ambiguous label only when legal_entity is Unresolved; this
case has a named legal_entity, and its cited filings belong to that entity
(otherwise it would count under P2), so it is not counted in any summary
measure above. PLAN.md 10.6 adds the 3x3 table so that disagreements like
this one stay visible.

### 3x3 comparison (rows: pre-gate classification; columns: reference label)

| Pre-gate \ Label | match | no match | ambiguous | Total |
|---|---:|---:|---:|---:|
| match | 10 | 0 | 1 | 11 |
| no match | 0 | 4 | 1 | 5 |
| ambiguous | 3 | 0 | 1 | 4 |
| Total | 13 | 4 | 3 | **20** |

### Score file

`~/INFO7375/data/final-project/evaluation-results/DEV-1/score.json`,
SHA-256 `acca08bd264bc1ceaba18b32d18ebbd584daab4c2079388e6fdf014cdf06f1d8`
(written once by the scorer at 2026-12-17T21:56:40Z; not modified since).

PREDICTIONS.md P1 to P3 concern the 40 held-out cases, so these development
results do not test them.

## Tuning decision (Swathi, December 17, 2026)

I decided not to tune the agent because the development sample contains only 20 employers, and further tuning may lead to overfitting. I want to evaluate the existing implementation honestly on the 40 unseen held-out employers, even if the results do not meet my predictions.
