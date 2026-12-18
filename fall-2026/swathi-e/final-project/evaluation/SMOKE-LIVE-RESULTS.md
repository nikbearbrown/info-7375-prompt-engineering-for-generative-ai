# Live smoke run: SMOKE-LIVE-20261217T214845Z

**Date:** December 17, 2026 (run 21:48:45 to 21:49:01 UTC)

Record of the first live run of the agent, made from the existing run folder; the
smoke test was not rerun. It used only the SEEDED synthetic fixtures
(`fixtures/synthetic/`): no real DOL data, no ai-jobs rows and no labels. The
answers below are actual Claude answers, not FIXTURE responses. Facts drawn from
the run folder, which is kept outside the repository, were read by Claude Code
and reviewed by Swathi.

## 1. Run facts

| Item | Value |
|---|---|
| Run ID | SMOKE-LIVE-20261217T214845Z |
| Purpose | first live `claude -p` run, before DEV-1 |
| Authorization | the owner's explicit `--live` go-ahead |
| Mode | live (`execution_mode: "live"` in every evidence record) |
| Code | commit `0ff90d73` (the implementation later frozen in IMPLEMENTATION-FREEZE.md) |
| Claude Code CLI | 2.1.308 (checked with `claude --version` before the run) |
| Model | `claude-opus-5-5` |
| Pre-flight record | run `20261217T031005Z`, summary SHA-256 `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c` (matched before any model call) |
| Inputs | `fixtures/synthetic/inputs.csv`, SHA-256 `e96bb85c7d6b62ce60bf2923d6dd578713affdb34a327bb696fe0a23dcabec18` |
| Filings | `fixtures/synthetic/slim_synthetic.csv`, SHA-256 `1067d34d42ee2e54a4b400903ac00e00436703c3540d247963d67ff2528f0857` |
| Limit | `employers_per_run` = 5 (only the first 5 of the 12 synthetic inputs) |

## 2. Results per input

| Input | Employer / posting title | Model classification | Cited cases | Independent check | Retries | Pre-gate classification | Referred |
|---|---|---|---|---|---:|---|---|
| 001 | Brightwater Robotics, Inc. / Robotics Software Engineer | match | SYN-BWR-0035, SYN-BWR-0034, SYN-BWR-0033, SYN-BWR-0032, SYN-BWR-0031 | passed | 0 | match | no |
| 002 | Northstar Analytics Inc. / Data Analyst | match | SYN-NSI-0003, SYN-NSI-0002, SYN-NSI-0001 | passed | 0 | match | no |
| 003 | Northstar Analytics Group LLC / Marketing Data Analyst | match | SYN-NSG-0002, SYN-NSG-0001 | passed | 0 | match | no |
| 004 | Cedarline Health / Clinical Data Engineer | no match | none | passed | 0 | no match | no |
| 005 | Quarrystone Mobility LLC / Backend Engineer | match | SYN-QSM-0002, SYN-QSM-0001 | passed | 0 | match | no |

Every answer was valid on the first attempt (1 attempt each). The employer names
are synthetic SEEDED names, not real companies.

Compared with the hand-written FIXTURE answers for the same inputs:

- **002:** the live model chose the correct entity, NORTHSTAR ANALYTICS INC, and
  its reasoning names NORTHSTAR ANALYTICS GROUP LLC as a separate legal entity.
  The deliberate wrong-entity FIXTURE answer used for failure case 1 in
  FAILCASES-1 did not occur with the real model (FAILURE-CASES.md).
- **004:** the live model answered "no match" because the only candidate has no
  Certified filings; the FIXTURE answer deliberately cites a withdrawn filing.

## 3. Isolation

Every live call is checked by `agent/model.py` (`_isolation_problems`) against the
pre-flight rules: no tools, no MCP servers, no skills or slash commands, only the
approved built-in plugins and agents, the empty working directory, the expected
model, and no `tool_use` block in the response. A failed check stops the run with
`validation_failure`.

All 5 calls passed: the run processed all 5 inputs and stopped with
`budget_exhausted`, not `validation_failure`. The evidence records do not store
the per-call init events, so this result rests on the run completing, not on a
saved per-call record.

## 4. Usage and stop

| Item | Value |
|---|---|
| Model calls | 5 (one per input; per-employer limit 2) |
| Retrieval tool calls | 9 (2 each for 001, 002, 003 and 005; 1 for 004) |
| Elapsed time | 16.1 seconds |
| Stop reason | `budget_exhausted`: "employer budget exhausted (5 processed)", expected with the limit of 5 |
| Referrals | none (the `review/` and `receipts/` folders are empty) |
| Conflicts | none |
| Blocked | none |

## 5. Evidence hashes (SHA-256)

| File in the run folder | SHA-256 |
|---|---|
| `evidence/001.json` | `e6a0f59c127cb02098e050ed48a64692dd2a8419125f56435f791e7c6c4182a3` |
| `evidence/002.json` | `0a9bca20263338b4a6981d4ee987ba312125ac7573813f107e460ed9971348d1` |
| `evidence/003.json` | `f2d7c18fafb03b804eb72313804f7a7d1a1d06a73c29f24e50f80429c316cf9a` |
| `evidence/004.json` | `d42bb0504cbabe97a5d8894e7aefe897c46d4380f53ecfe8941b9c7c29cb8cd3` |
| `evidence/005.json` | `f6d21c26de96790792424b478213596732b5eda39dd739464c10ee138e4fc8d8` |
| `logs/stop.json` | `82b814202973fae5ecb31e5aaca59b2943ff554bcce9611cd729f5bf79d6a39f` |
| `logs/conflicts.json` | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| `state/run-state.json` | `98868903b64c4bc52a42337393b553063f63248e9a6dd1cd890f433983599a2e` |
| `state/history.jsonl` | `d67a6e85bd179edaa5cbe14f47a2be8c3d5f379261b512c9fc8726949c25d201` |

Prompt SHA-256 recorded in each evidence record:

| Input | Prompt SHA-256 |
|---|---|
| 001 | `171f31b7521d5775c6e2056a10c9095cb78a15f222d979d9f3ae5d7120598579` |
| 002 | `ec9766b096f83adc769eaefaca63b3ab0fb4f7f33e38b9296c6b0013b33f7460` |
| 003 | `0999cd444107eacbc4194774e6d637b4d4c3c9aaf28a536a6152a95f66daa994` |
| 004 | `52952f1dbd09dfe46e63a41797f5a589828e2c9badca82427f01387985e0d04b` |
| 005 | `5a7dd1f7c1cb8c6b83c5f98d0f9b2636c05d6dc0ea146fd7154d7e2817ab43fe` |

The run folder is not committed. The run state was written in 7 versions, each
recorded with its SHA-256 in `state/history.jsonl`.
