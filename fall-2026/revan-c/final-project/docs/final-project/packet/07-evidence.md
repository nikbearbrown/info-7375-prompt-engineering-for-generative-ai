# 7. Evidence

Previous: [premortem](06-premortem.md) · Next: [artifact](08-artifact.md)

Each item has one of four labels: **code inspection**, **fixture output** (tests, seeded or scripted runs),
**model output** (a real Claude response) or **human observation** (what a person saw).

## A. Commands run on 2026-12-20 (fixture output)

Claude ran the following checks at revision `3db280c`. Codex repeated them on a clean clone at `4064583` with cached dependencies. See the [commands, outputs and scope of each run](../evidence/README.md).

Toolchain: macOS (arm64), Python 3.12.16, uv 0.13.17, Go 1.27.3, Node v26.0.0.

| Command (directory) | Observed result |
|---|---|
| `uv run --locked pytest -q` (`agent/`) | 268 passed in 1.71 s |
| `printf 'approve\n' \| uv run --locked python -m reminx_agent.demo` (`agent/`) | Proposal labeled `SEEDED DEMO`, SHA-256 `3c0be334…41ea4fa`, "Alert saved", check outcome `preview` for quote 900001, "dry run: nothing was sent" |
| `uv run --locked python -m evals.controlled_failure --offline --no-recovery` (`agent/`) | Answer shown with `117.49` and `0.13`; independent check lists both; 2 passes |
| `uv run --locked python -m evals.controlled_failure --offline` (`agent/`) | First answer flagged `117.49`, `0.13`; one repair pass; shown answer has no flagged number; status `repaired`; 3 passes |
| `go test -count=1 ./...` (`backend/`) | all packages `ok`; 143 `--- PASS` lines with `-v`; 0 skips |
| `npm test` (`web/`) | 11 files, 117 tests passed |
| `npm test` (`ingestion/`) | 141 tests, 141 pass, 0 fail |

The seeded demo and the scripted controlled failure use a fake model. They do not show Claude's behavior.

The [recorded offline runs](../evidence/runs/) include the 19:18:53 UTC examples with and without repair.

## B. Model output (real Claude responses, Haiku 5.5)

| Run (folder in `agent/evals/out/`) | Date (UTC) | Result | Source |
|---|---|---|---|
| dev set, runs from 2026-12-17 (folders `20261217T…`) | 2026-12-17 | first scoring 42/50; 49/50 after corrections to the checks, with the same answers | [agent README](../../../agent/README.md), [review evidence](../review-evidence.md) |
| held-out set, `20261220T012511Z-heldout-claude-haiku-5-5-medium` | 2026-12-20 01:25 | **38/42 first result**; 41/42 after two check fixes judged false positives (rescore, no new model call) | agent README |
| controlled failure live, `controlled-failure-live-20261220T015153Z` | 2026-12-20 01:51 | 0 of 5 answers flagged; all 5 refused to compute a percent; $0.0115 | [controlled-failure.md](../controlled-failure.md) |
| three live web questions | 2026-12-17 | HTTP 200, $0.0044 in total; q1 numbers matched `POST /v1/compare` | [implementation log](../../implementation-log.md) |

The [evaluation export](../evidence/README.md) includes dated model answers and checks. Private message histories were excluded. The web runs are documented in the implementation log.

## Separate check of the scripted recovery

Codex ran [verify_evidence.py](../evidence/verify_evidence.py) against the exported output. It reads the synthetic quote rows directly. The two amounts differ by 117.49 INR, or 0.13% rounded. Both figures are mathematically plausible but violate the instruction to use only reported payouts. The first answer adds both. The repaired answer retains the two quoted amounts and drops both calculations. [Recorded check](../evidence/offline/cross-check.txt). This check is specific to this example and postdates the original prediction.

## C. Code inspection

| Claim | File |
|---|---|
| The model never gets a `write` or `send` tool | [policy.py](../../../agent/reminx_agent/policy.py) |
| Loop limits: 6 passes, 8 tool calls, 4 at the same time, 60 s, 4,000 output tokens | [loop.py](../../../agent/reminx_agent/loop.py) |
| The approval ticket lives 2 minutes and is single use | [review.go](../../../backend/internal/httpapi/review.go) |
| The Go request log has no body and no IP address | [middleware.go](../../../backend/internal/httpapi/middleware.go) |
| The checker misses a number copied from the wrong row | [grounding.py](../../../agent/reminx_agent/grounding.py) (it compares values, not their source) |

## D. Human observation

Revan C. reported on 20 December 2026 that he received a real Telegram alert from the locally running app. Production delivery was never configured. The observation is self-reported. No personal chat screenshot, bot token or recipient ID is included. The exact revision of the delivery test is unknown. The [limited sign-off](05-gates.md) also covers the reported scripted recovery example. The original experiment separately records the owner running the live trigger.

## Not checked

From [review evidence](../review-evidence.md), still true on 2026-12-20:

- Live Telegram delivery after the review changes, the deployed web application at this commit, and a live Claude repair pass.
- An installation by an independent user on a machine with an empty dependency cache.
- Whether every amount belongs to the correct provider.
- Behavior when a person can write to both local log files.
