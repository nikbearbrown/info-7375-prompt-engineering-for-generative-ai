# 8. Artifact

Previous: [evidence](07-evidence.md) · Next: [audit note](09-audit-note.md)

The working system is the final-project folder in this submission. The agent is in [`agent/`](../../../agent/). Language: Python 3.12
(agent), Go (API), TypeScript (ingestion and web).

## Live dashboard

[Open the live Reminx dashboard](https://web-production-d45a6eaa.up.railway.app/) and select $100 to Mexico. For the local approval demo, follow the steps below.

## Run it offline (no account, no key, no database)

Needs macOS or Linux, Python 3.12 through [uv](https://docs.astral.sh/uv/), and the full project folder
(one test reads `ingestion/src/config.ts`). The first `uv sync` needs internet access.

```bash
cd agent
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m reminx_agent.demo
```

In the demo, read the proposal marked **SEEDED DEMO** and type `approve`, `refuse` or `defer`.

Controlled failure, before and after recovery (stay in `agent/`):

```bash
uv run --locked python -m evals.controlled_failure --offline --no-recovery
uv run --locked python -m evals.controlled_failure --offline
```

## Run the other test suites (optional)

| Directory | Needs | Command |
|---|---|---|
| `backend/` | Go | `go test -count=1 ./...` |
| `web/` | Node 26, `npm ci` | `npm test` |
| `ingestion/` | Node 26, `npm ci` | `npm test` (synthetic fixtures in this export) |

## Paid and live parts (the owner's accounts)

The terminal chat, the evals and the live controlled-failure trigger call the Claude API and need
`ANTHROPIC_API_KEY` in `agent/.env`. Telegram delivery needs a bot. See the [agent README](../../../agent/README.md).
The deployed web app is on Railway. Its state at the final commit was not verified ([evidence](07-evidence.md), "Not checked").

## Where to look

| Requirement | File |
|---|---|
| Loop, budget, stop | [loop.py](../../../agent/reminx_agent/loop.py) |
| Tools and permission policy | [tools.py](../../../agent/reminx_agent/tools.py), [policy.py](../../../agent/reminx_agent/policy.py) |
| State | [plan, "Memory and state"](04-plan.md) |
| Human gates | [gates](05-gates.md) |
| Evaluation | [cases.py](../../../agent/evals/cases.py) (dev), [heldout.py](../../../agent/evals/heldout.py) (held-out) |
| Controlled failure | [controlled_failure.py](../../../agent/evals/controlled_failure.py), [controlled-failure.md](../controlled-failure.md) |
