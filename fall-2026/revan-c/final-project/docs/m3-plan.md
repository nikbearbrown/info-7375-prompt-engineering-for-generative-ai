# M3 plan: Go read-only API

Status: approved by the owner (2026-12-16), including the pgx download.

## 1. Goal

A Go service in `backend/` that reads the Reminx database and gives the data as JSON. It is read-only. It runs on the laptop only. No deploy in M3 without separate approval.

## 2. Endpoints

| Endpoint | What it gives |
|---|---|
| `GET /healthz` | The process is alive. |
| `GET /readyz` | The database answers (2 s timeout). |
| `GET /v1/providers` | Providers (slug, name, source type, enabled). |
| `GET /v1/corridors` | Corridors (code, countries, currencies). |
| `GET /v1/quotes` | The latest quote per provider, corridor, amount and method. Filters: `corridor` (required), `amount`, `basis`, `provider`, `pay_in`, `pay_out`. Cursor pagination. |
| `GET /v1/quotes/history` | Quotes for one corridor and amount in a time range. Maximum range: 31 days. Cursor pagination. |
| `GET /v1/data-status` | Last run and last success per job, and if the data is stale. |

`POST /v1/compare` (M4) and `POST /v1/agent/chat` (M5) are not in M3.

## 3. Rules for every response

- Money values are decimal strings (for example `"8312.45000000"`), never JSON numbers.
- Times are UTC ISO 8601.
- Each quote has `observed_at`, `quote_type`, `expires_at`, `source`, and `stale` (true when older than 2 hours).
- Errors use one format: `{"error": {"code", "message", "request_id"}}`. No stack traces, no SQL, no secrets.
- Each response has an `X-Request-Id` header.
- Page size: default 50, maximum 200.
- Only `live` data by default. Fixture data is never shown.
- Missing data is explicit (for example `null` fee, not `0`).

## 4. Technical choices

| Item | Choice | Why |
|---|---|---|
| Language | Go 1.27 (installed) | Design §8 |
| HTTP | Standard `net/http` (built-in routing with methods and path patterns) | No framework needed |
| Database driver | `pgx` v5 (`jackc/pgx`), the only new dependency | Common, fast, supports `NUMERIC` as text |
| SQL | Plain parameterized SQL in a repository package | Same style as ingestion |
| Schema | `database/migrations/` (no new migrations planned) | One source of truth |
| Config | Environment: `DATABASE_URL`, `PORT`, `CORS_ORIGINS` | No secrets in code |
| Tests | `go test`. Integration tests use the local PostgreSQL 17: a temporary database is created, migrated, seeded, and dropped. | Real Postgres, offline |

Before public exposure (later, with approval): CORS allowlist, rate limits, and a deploy plan.

## 5. Files

```text
backend/
  go.mod, go.sum
  cmd/api/main.go           # start, config, graceful shutdown
  internal/httpapi/         # handlers, middleware (request ID, logs, errors), routing
  internal/store/           # SQL queries (pgx)
  openapi.yaml              # API contract
  internal/.../*_test.go    # unit and integration tests
  README.md                 # how to run and test
```

## 6. Steps (I show results after each one)

1. Skeleton: module, config, `/healthz`, `/readyz`, error format, request ID, logs. Tests.
2. `/v1/providers`, `/v1/corridors`, `/v1/data-status`. Tests.
3. `/v1/quotes` with filters and pagination. Tests.
4. `/v1/quotes/history`. Tests.
5. OpenAPI file, README, implementation log. Demo on a local database with fixture data.

## 7. Approval needed

- Download the `pgx` v5 module (and its small dependencies) from the Go module proxy.
- This plan (scope, defaults: 2-hour stale limit, 50/200 page size, 31-day history limit).

No cost. No production access. No deploy. No commit without your approval.
