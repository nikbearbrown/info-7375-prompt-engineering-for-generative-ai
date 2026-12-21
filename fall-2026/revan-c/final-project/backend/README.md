# Reminx API (Go)

Read-only HTTP API over the Reminx database. M3. Live on Railway: `https://api-production-3e0814a7.up.railway.app` (service `api`, read-only database user `reminx_api`, `CLIENT_IP_HEADER=X-Real-IP`). Deploy plan: [`../docs/m3-deploy-plan.md`](../docs/m3-deploy-plan.md). Build: [`Dockerfile`](Dockerfile).

- Contract: [`openapi.yaml`](openapi.yaml)
- Plan: [`../docs/m3-plan.md`](../docs/m3-plan.md)

## Endpoints

| Endpoint | What it gives |
|---|---|
| `GET /healthz` | The process is alive. |
| `GET /readyz` | The database answers (2 s timeout). |
| `GET /v1/providers` | All providers. |
| `GET /v1/corridors` | All corridors. |
| `GET /v1/data-status` | Newest run, last success, last data (success or partial), `stale` and `issues` per job. |
| `GET /v1/quotes?corridor=US-IN` | The latest quote per provider, amount and variant (last 7 days). |
| `GET /v1/routes/history?corridor=US-IN&amount=100` | Reconstructed hourly stablecoin payouts, oldest first. Defaults to 24 hours. Maximum 7 days. |
| `GET /v1/quotes/history?corridor=US-IN&amount=100` | Quotes in a time range (default 24 hours, maximum 31 days), newest first. |
| `POST /v1/compare` | Ranked comparison for one corridor and amount (M4). JSON body, for example `{"corridor":"US-IN","amount":"100"}`. See below. |
| `POST /v1/agent/review` | Register an explicit approval of the exact request digest. |
| `POST /v1/agent/chat` | Ask the AI agent one question; the answer streams as server-sent events (M5). See below. |

Rules: money is a decimal string; `null` means unknown; times are UTC; only live data; errors are `{"error": {"code", "message", "request_id"}}`; pages use `limit` (1–200, default 50) and `cursor` (`next_cursor` of the previous page).

## Compare (M4)

`POST /v1/compare` takes the latest quote per provider and variant, and a reference FX rate (USD → destination). For each quote, with B = sender total, R = recipient amount and F = reference rate:

| Field | Formula |
|---|---|
| `effective_rate` | R / B |
| `benchmark_recipient` | B × F |
| `implied_cost_pct` | 100 × (1 − R / (B × F)) |
| `implied_cost` | B − R / F (source currency) |

- Rank: `effective_rate`, highest first. This is fair for "fee inside" and "fee on top" quotes.
- Not comparable → `excluded`, with a reason (stale, unknown sender total, no reference rate within 2 h, …).
- `implied_cost` is a benchmark estimate, not the provider fee. Nothing is stored. Exact math: `internal/engine`.

```bash
curl -s -X POST localhost:8080/v1/compare -H 'Content-Type: application/json' -d '{"corridor":"US-IN","amount":"100"}'
```

### Stablecoin routes (M4b)

Add `"include_routes": true` to get `routes`: estimated routes USD → USDC/USDT on Coinbase → send on a chain → sale on a local exchange. Default off: M4a clients see no change.

| Leg | Data |
|---|---|
| On-ramp | `onramp_fees` (Coinbase ACH or card fee and spread, static) |
| Transfer | `send_fees` (free, flat, or gas × ETH/USD × markup); gas from `network_fee_observations`; ETH/USD = Mercado Bitcoin ETH-BRL bid ÷ USD→BRL reference |
| Off-ramp | newest `exchange_bids` best bid; `offramp_fees` (trade fee, taxes, withdrawal fee, stamp duty, minimum); `ramp_chains` |

- One result per funding method, asset and exchange: the cheapest chain. Other chains are in `alternatives`.
- `direct_rank`: the rank the route would have among the direct results.
- Each leg lists its evidence (`table:id`). Every route has the flag `estimated`. Math: `internal/engine/routes.go`.
- The API role needs `SELECT` on `exchange_bids`, `network_fee_observations`, `onramp_fees`, `send_fees`, `offramp_fees`, `ramp_chains`.

### Historical stablecoin payouts

Pass optional RFC 3339 `from` (inclusive) and `to` (exclusive). The response contains the destination currency and a flat list of `route_id`, `as_of`, `sender_total` and `recipient_amount`. Each UTC hour uses the latest live bid in that hour and the available gas, ETH and reference inputs as of its cutoff. Partial hours use the requested boundaries. The same engine, freshness and liquidity checks apply as in a current comparison. Missing bids produce gaps. Alternate networks keep their own IDs.

These estimates use **current fee schedules and network support** with historical market inputs. They do not establish what fees applied at the time. No provider calls or database writes are needed.

### Bank fee schedules (M4c)

Add `"include_banks": true` to get `banks`: estimated bank transfer costs (Bank of America, Chase, Wells Fargo wire and ExpressSend, Citi). Default off. Plan: [`../docs/m4c-plan.md`](../docs/m4c-plan.md).

- Data: `bank_fees` and `bank_send_fee_tiers` (migration 0006), copied from the Money Map dashboard (`traditional.json`). No live bank calls.
- Method (Money Map): cost = send fee (flat or by amount tier) + receive fee + SWIFT fee + amount × spread %; recipient = (amount − cost) × reference rate. Min, typical and max; ranked on the typical value. Math: `internal/engine/banks.go`.
- Excluded: `usd_payout` (4 US-DO wires pay USD), `above_maximum`, `below_minimum`, `fees_exceed_amount`.
- Flags: every result has `estimated` and `spread_estimated` (banks do not publish their FX spread); `fee_date_unknown` while the fees have no check date.
- The API role needs `SELECT` on `bank_fees` and `bank_send_fee_tiers`.

## Agent chat (M5)

Follow the [comparison contract](../docs/final-project/comparison-gate.md). The browser shows the exact
messages locally before any chat request. Only after approval, send `{"decision":"approve","sha256":"…"}`
to `POST /v1/agent/review`. Compute the digest over the exact UTF-8 JSON bytes of the chat body.
Use the returned `ticket` in the `X-Chat-Approval` header of `POST /v1/agent/chat`.
Go rejects a missing, changed, expired or reused ticket with HTTP 403 for a valid body.
Tickets expire after two minutes. Both calls must reach the same API process. A restart clears all tickets.
The agent service remains private. The CLI has its own local gate.

For an offline check, run `go test ./internal/httpapi -run 'TestReviewGate|TestTiming'` in `backend/`.

- Body: `{"messages": [...]}`, earlier questions and answers as plain text (roles alternate, last one `user`, at most 20 user messages of 2,000 characters, 64 KB). The same checks run in the agent.
- Events: `tool`, `text`, `done` (full answer text, cost), `fallback`, `error`. See `openapi.yaml`.
- `AGENT_URL` empty → 503 `agent_unavailable` (chat off). Agent not reachable → 503; agent error → 502 `agent_error`.
- The handler sets its own write deadline (95 s), longer than the server `WriteTimeout` (30 s). The agent request ends after 90 s.
- Requests with the correct `X-Agent-Token` skip the normal per-IP limit (the agent's tool calls all come from one private address). The token does not skip the chat limit.

## Run

Requires Go 1.27 and a PostgreSQL database with the migrations in `../database/migrations/`.

```bash
DATABASE_URL='postgres:///reminx_dev?host=/tmp' go run ./cmd/api
```

| Variable | Default | Note |
|---|---|---|
| `DATABASE_URL` | — (required) | Secret. Never commit it. It is never logged. |
| `PORT` | `8080` | Railway sets it. |
| `RATE_LIMIT_PER_MINUTE` | `60` | Requests per minute per client IP. `0` = no limit. Health checks are not limited. |
| `CLIENT_IP_HEADER` | — | Header with the client IP from the proxy (for example `X-Forwarded-For`; the last entry is used). Empty = TCP peer address. |
| `CORS_ORIGINS` | — | Comma-separated browser origins (for example `https://app.example.com`). Empty = no browser access from other sites. |
| `AGENT_URL` | — | Agent service base URL on the private network (for example `http://agent.railway.internal:8000`). Empty = chat off (503). Needs `AGENT_TOKEN`. |
| `AGENT_TOKEN` | — | Secret shared with the agent service (32 characters or more). Never logged. Use a Railway variable reference. |
| `AGENT_RATE_LIMIT_PER_MINUTE` | `6` | Chat questions per minute per client IP. `0` = no extra limit. |

Every database connection is read-only (`default_transaction_read_only=on`) with a 5 s `statement_timeout`.

Stop with Ctrl+C (graceful shutdown, 10 s).

## Test

```bash
go test ./...
```

- Integration tests create a temporary database on a local PostgreSQL server, apply all migrations, and drop it after the test.
- Server: `REMINX_TEST_ADMIN_URL` (default `postgres:///postgres?host=/tmp`, the Homebrew socket). If no server answers, those tests are skipped.
- `openapi_test.go` fails if a route or a quote field is missing from `openapi.yaml`.

## Layout

| Path | Content |
|---|---|
| `cmd/api/` | Start, config, database pool, graceful shutdown |
| `internal/config/` | Environment settings |
| `internal/httpapi/` | Routes, handlers, parameter checks, middleware (request ID, logs, errors) |
| `internal/engine/` | Comparison math (pure, exact `math/big`), golden tests |
| `internal/store/` | Read-only, parameterized SQL (pgx v5) |
| `internal/testdb/` | Temporary test database |
