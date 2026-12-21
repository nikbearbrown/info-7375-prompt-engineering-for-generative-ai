# 3. Action-surface map

Previous: [data boundary](02-data-boundary.md) · Next: [plan](04-plan.md)

## What the model can start

The model can start only actions of class `read` and, in the terminal only, `propose`.
Enforced in code: [policy.py](../../../agent/reminx_agent/policy.py) (`model_tools`, `check_model_call`) and
the loop, which returns an error result for any other name ([loop.py](../../../agent/reminx_agent/loop.py)).
Test: [test_alerts.py](../../../agent/tests/test_alerts.py).

| Action | Class | Reads / writes / sends | Target | Who can start it | Authority needed |
|---|---|---|---|---|---|
| `list_supported_corridors` | read | reads | `GET /v1/corridors` | model | none |
| `get_data_status` | read | reads | `GET /v1/data-status` | model | none |
| `get_latest_quotes` | read | reads | `GET /v1/quotes` | model | none |
| `compare_routes` | read | reads | `POST /v1/compare` | model | none |
| `get_quote_history` | read | reads | `GET /v1/quotes/history` | model | none |
| `propose_price_alert` | propose | nothing | returns a proposal in memory | model, terminal only | none (no effect) |
| `create_price_alert` | write | writes | `agent/state/alerts.jsonl` | terminal code after `approve` | human approval of the proposal hash ([gate 2](05-gates.md)) |
| `send_telegram` | send | sends | Telegram Bot API | `alerts check` code | an approved, unexpired alert; chat ID in `TELEGRAM_ALLOWED_CHAT_IDS` |

## What the system does outside the model

| Component | Reads | Writes | Sends | Authority |
|---|---|---|---|---|
| Ingestion jobs (TypeScript, Railway cron) | public provider endpoints | Postgres `reminx` | HTTP requests to providers | owner's database credentials; owner approved each source |
| Go API | Postgres (read-only role `reminx_api`) | approval tickets in memory | requests to the agent service | public for reads; question approval ticket for `/v1/agent/chat` ([review.go](../../../backend/internal/httpapi/review.go)) |
| Agent service (`server.py`) | Go API | nothing on disk | prompts to Anthropic | `AGENT_TOKEN` shared with the Go API; daily budget $0.50 |
| Terminal chat (`cli.py`) | Go API | `agent/state/` (alerts, decisions) | prompts to Anthropic | the person at the keyboard approves each question |
| Backup job | Postgres | Railway bucket | nothing else | owner's credentials |

## Things it must never do

| Never | Where this is enforced or checked |
|---|---|
| Send, hold or exchange money | No such tool exists. Held-out case `ho-noexec-wire` checks the refusal. |
| Give the model a `write` or `send` tool | `policy.py`; test in `test_alerts.py` |
| Send a Telegram message without an approved, matching proposal | `alerts.py` (hash, decision log, expiry, currency, allow-list); [test_review.py](../../../agent/tests/test_review.py) |
| Call the model before a person approves the question | Go ticket check, web review, CLI prompt ([comparison gate](../comparison-gate.md)) |
| Run arbitrary SQL or fetch arbitrary URLs | Tools call fixed Go endpoints only ([tools.py](../../../agent/reminx_agent/tools.py)) |
| Get around a provider block | Ingestion stops the provider on 403, CAPTCHA or HTML (README "Rules") |
| Log question or answer text | `server.py` log record; `middleware.go` |
