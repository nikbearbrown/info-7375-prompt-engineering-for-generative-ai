# Evidence index

## Model evaluations

The questions are synthetic. Each results file keeps the original model answer, case ID, tool names and arguments, usage and first scores. The export omits the private `messages` field, including tool payloads and conversation history. Reports retain their original scoring dates in the folder names. Rescoring reused the same responses. Full transcript-based rescoring requires the local originals.

| Run in UTC | Answers and tools | Original scoring | Same answers rescored |
|---|---|---|---|
| 20261217T204001Z-claude-haiku-5-5-medium | [Results](runs/20261217T204001Z-claude-haiku-5-5-medium/results.jsonl) | [First](runs/20261217T204001Z-claude-haiku-5-5-medium/report.md) | — |
| 20261217T204044Z-claude-haiku-5-5-medium | [Results](runs/20261217T204044Z-claude-haiku-5-5-medium/results.jsonl) | [First](runs/20261217T204044Z-claude-haiku-5-5-medium/report.md) | [Rescore](runs/20261217T204044Z-claude-haiku-5-5-medium/report_rescored.md) |
| 20261217T220502Z-claude-haiku-5-5-medium-stream | [Results](runs/20261217T220502Z-claude-haiku-5-5-medium-stream/results.jsonl) | [First](runs/20261217T220502Z-claude-haiku-5-5-medium-stream/report.md) | [Rescore](runs/20261217T220502Z-claude-haiku-5-5-medium-stream/report_rescored.md) |
| 20261220T012511Z-heldout-claude-haiku-5-5-medium | [Results](runs/20261220T012511Z-heldout-claude-haiku-5-5-medium/results.jsonl) | [First](runs/20261220T012511Z-heldout-claude-haiku-5-5-medium/report.md) | [Rescore](runs/20261220T012511Z-heldout-claude-haiku-5-5-medium/report_rescored.md) |

The held-out run contains 21 cases repeated twice. The cases were written after development tuning and committed after the first run. The initial 38/42 is the relevant observation. The later 41/42 describes revised scoring. See [audit judgments](../packet/09-audit-note.md).

## Controlled failure

[Five live responses](runs/controlled-failure-live-20261220T015153Z/runs.jsonl) and [summary](runs/controlled-failure-live-20261220T015153Z/summary.md) show zero flags. [Scripted runs](runs/) are labeled offline. [Before](offline/before.txt) and [after](offline/after.txt) show the repair path separately. Neither the scripted examples nor the live refusals establish live repair performance.

## Clean local clone

Codex ran the commands below on 20 December 2026 on macOS using cached packages and a fresh clone of the original Reminx repository at `4064583`. These are automated observations. The outputs replace the absolute working directory with `<clone>`. No external model or Telegram call was made.

```sh
cd agent
uv sync --locked --offline
uv run --locked --offline pytest -q
for choice in approve refuse defer; do
  printf '%s\n' "$choice" | uv run --locked --offline python -m reminx_agent.demo
done
uv run --locked --offline python -m evals.controlled_failure --offline --no-recovery
uv run --locked --offline python -m evals.controlled_failure --offline
cd ../backend
GOPROXY=off go test -count=1 -v ./...
cd ../ingestion
npm ci --offline --no-fund --no-audit && npm test
cd ../web
npm ci --offline --no-fund --no-audit && npm test
```

[Python](offline/pytest.txt) · [Approve](offline/approve.txt) · [Refuse](offline/refuse.txt) · [Defer](offline/defer.txt) · [Go](offline/go.txt) · [Web](offline/web.txt) · [Ingestion, original clone](offline/ingestion.txt)

The course copy excludes raw provider captures because redistribution permission has not been established. Their parser tests are preserved in `ingestion/test/live-fixtures.optional.ts`, outside the default test glob. The original 141-test ingestion result includes those cases. The submitted offline suite uses synthetic fixtures.

## Checks on the course copy

Codex repeated the offline sync, Python tests, scripted approval and recovery, and ingestion install and tests on the exported code. This copy passed [268 Python tests](offline/export-agent.txt) and [107 ingestion tests](offline/export-ingestion.txt). The [approval preview](offline/export-preview.txt) and [scripted recovery](offline/export-recovery.txt) use no live services. The application code is unchanged. Excluding raw captures removes 34 ingestion cases from the default run.

A separate [Python check](verify_evidence.py) reads the saved outputs and the two synthetic quote rows. From the project root run `python3 docs/final-project/evidence/verify_evidence.py`. It recomputes the difference and rounded percentage, then checks which decimal values appear in each displayed answer. It also counts saved outcomes. This narrow check was added during packaging and does not call the agent's number checker. It cannot establish general accuracy or reproduce private tool histories. [Observed output](offline/cross-check.txt).
