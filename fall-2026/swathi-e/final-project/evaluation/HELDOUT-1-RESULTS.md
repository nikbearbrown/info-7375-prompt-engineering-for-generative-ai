# HELDOUT-1 results

**Date:** Dec 17, 2026

Aggregate results only: no company names and no individual label values. The run
folder and the score file stay outside the repository
(`~/INFO7375/data/final-project/`, packet/DATA-BOUNDARY.md section 8).

This is the one designated held-out evaluation (packet/PLAN.md section 7, step 6).
It was run exactly once and scored exactly once, before any review decision. It
will never be rerun, and its run folder and score file will never be overwritten.

## Checks before the run

- Frozen implementation: all 14 file hashes recorded in IMPLEMENTATION-FREEZE.md
  matched the files used for the run (`agent/`, `evaluation/score.py`,
  `config/manifest.json`); these files were unchanged since the frozen commit
  `0ff90d73`. Repository HEAD at run time: `94845592`.
- Manifest: the slim file and `heldout.csv` matched `config/manifest.json`.
- Pre-flight record and CLI version matched (see below).

## Run

| Item | Value |
|---|---|
| Run ID | `HELDOUT-1` |
| Mode | live (`claude -p`, model `claude-opus-5-5`, CLI 2.1.308), owner's `--live` go-ahead |
| Inputs | the 40 held-out inputs (`heldout.csv`, SHA-256 `3350a6acebaa63d900fc1fb94d2a0f45b9e9433106d15e3f3bd8775068d60d1b`) |
| Dataset | slim file, SHA-256 `7c4e3bb4652e0fc5fdb4943f9d28b38e4b5453fa8636f3039ded36d2405e4467` |
| Pre-flight record | run `20261217T031005Z`, summary SHA-256 `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c` |
| Model calls | 2026-12-17, 22:18:35 to 22:23:27 UTC |
| Stop reason | `all_processed` (40 of 40); run state `stopped` |
| Active runtime | 303.4 s (limit 1,800 s) |

## Budget usage

| Limit (PLAN.md section 3) | Used | Limit |
|---|---:|---:|
| Employers per run | 40 | 40 |
| Tool calls (retrieval queries) per run | 40 | 400 |
| Tool calls per employer, highest | 1 | 10 |
| Model calls per run | 40 | 80 |
| Model calls per employer, highest | 1 | 2 |

No retries were needed: all 40 model responses were valid on the first attempt.

## Isolation and independent checks

- Isolation: every live call passed the per-call isolation checks in
  `agent/model.py` (init event present, no tools, no MCP servers, working
  directory equal to the new empty temporary directory, no `tool_use` block).
  A failed check would have stopped the run with `validation_failure`; it did not.
- All 40 evidence records are labelled `execution_mode: "live"` and
  "actual model response (claude-opus-5-5, 2026-12-17...)".
- Independent checks (`agent/checks.py`): 40 of 40 passed; 0 check failures.
- End-of-run duplicate-attribution check: 0 conflicts; 0 blocked results.
- Candidate evidence was truncated (more than 10 entities or more than 30
  Certified filings) for 18 of the 40 inputs.

## Review queue

10 proposals referred, all from the model's own ambiguous answers; 0 from failed
checks; 0 from invalid responses. No gate decision had been made when the run
was scored.

## Scores

Scored by `evaluation/score.py` with `labels_heldout.csv` (SHA-256
`43f6a7867aeb5ee7699f4a6d3198c98b1cbed5ab528d80014827e4a1a5e51a48`, see
LABEL-SPLIT.md), using pre-gate classifications (PLAN.md sections 10 and 11).

| Measure | Result |
|---|---:|
| Inputs scored | 40 |
| P1 correct | 31 / 40 |
| P2 incorrect matches | 1 |
| Occupation errors | 1 |
| Match where legal_entity is Unresolved | 0 |
| P3 model ambiguous | 10 |
| Referrals: model ambiguous | 10 |
| Referrals: check failed | 0 |
| Referrals: invalid model response | 0 |

Two other matches against an ambiguous reference label appear in the 3x3 table
below (pre-gate match, label ambiguous). Under PLAN.md 10.2 a match is reported
as a match on an ambiguous label only when legal_entity is Unresolved; these two
cases have a named legal_entity, and their cited filings belong to that entity
(otherwise they would count under P2), so they are not counted in any summary
measure above. PLAN.md 10.6 adds the 3x3 table so that disagreements like these
stay visible.

### 3x3 comparison (rows: pre-gate classification; columns: reference label)

| Pre-gate \ Label | match | no match | ambiguous | Total |
|---|---:|---:|---:|---:|
| match | 18 | 1 | 2 | 21 |
| no match | 0 | 9 | 0 | 9 |
| ambiguous | 4 | 1 | 5 | 10 |
| Total | 22 | 11 | 7 | **40** |

The diagonal adds up to 32, but P1 is 31: one match/match case cites a filing
of a different legal entity from the labelled legal_entity. Under PLAN.md 11.3
a match is correct only when every cited filing belongs to the labelled
legal_entity, so that case is not P1-correct; it is the one P2 incorrect match
(PLAN.md 10.2 and 11.2). The one match/no match case is the occupation error
(PLAN.md 10.3).

### Score file

`~/INFO7375/data/final-project/evaluation-results/HELDOUT-1/score.json`,
SHA-256 `e3a65880dddf069ea97b04ed18d3d274ae26a09574c9f5a9caaa1e53ed6114bb`
(written once by the scorer at 2026-12-17T22:23:43Z; never to be overwritten).
