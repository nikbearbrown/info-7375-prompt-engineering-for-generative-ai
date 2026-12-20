# M3 deploy plan: Go API on Railway

Status: **done (2026-12-16).** API live at `https://api-production-3e0814a7.up.railway.app`. Details: `docs/implementation-log.md`.

## 1. Goal

Run the read-only Go API (`backend/`) as an always-on Railway service in the `reminx` project. It reads the production database `reminx` over the private network.

## 2. What we build first (local, then commit)

The design (§8) asks for these protections before public access:

| # | Change | Why |
|---|---|---|
| 1 | **Rate limit**: maximum 60 requests per minute per client IP, in memory. Over the limit: 429 `rate_limited`. | Stops one client from overloading the API and the database. |
| 2 | **CORS**: `CORS_ORIGINS` variable. Empty (now) = no browser access from other websites. | The frontend (M6) does not exist yet. |
| 3 | **Database safety on each connection**: `default_transaction_read_only=on` and `statement_timeout=5s`. | Even a bug cannot write. A slow query stops after 5 s. |
| 4 | **Dockerfile** in `backend/`: build the Go binary, run it in a minimal image as a non-root user. | Same build on the laptop and on Railway. |

Tests for 1–3. No new dependencies.

## 3. Read-only database user

- Make a PostgreSQL role `reminx_api` with `SELECT` only on the 4 tables the API reads (`providers`, `corridors`, `ingestion_runs`, `quote_observations`), and no other rights. More tables get access only when an endpoint needs them.
- The API connects as `reminx_api`, not as `postgres`. So the database refuses all writes, even if the code is wrong.
- This is a write to the production database (`CREATE ROLE`, `GRANT`). **Needs approval.**
- Password handling: generated on the laptop (`openssl rand -hex 24`), sent to Railway with `railway variable set --stdin` (not on the command line), and given to `psql` from an environment variable (`\getenv`). It is never printed or stored in a file.

SQL (run as `postgres` on `reminx`, in one transaction):

```sql
CREATE ROLE reminx_api LOGIN PASSWORD :'pw' CONNECTION LIMIT 10;
ALTER ROLE reminx_api SET default_transaction_read_only = on;
ALTER ROLE reminx_api SET statement_timeout = '5s';
GRANT CONNECT ON DATABASE reminx TO reminx_api;
GRANT USAGE ON SCHEMA public TO reminx_api;
GRANT SELECT ON providers, corridors, ingestion_runs, quote_observations TO reminx_api;
```

## 4. Railway setup

| Item | Value |
|---|---|
| Service name | `api` |
| Source | GitHub `revan1010/reminx`, branch `main`, root `/backend`, watch path `/backend/**` |
| Build | `backend/Dockerfile` |
| Region | US East (same as Postgres) |
| Restart | On failure |
| Health check | `/readyz` (a deploy with a bad database setting fails and the old version stays) |
| Variables | `DATABASE_URL` = reference to the `reminx_api` user on the private network, database `reminx`. `PORT` is set by Railway. |
| Public access | See decision 1 in §6. |

## 5. Cost (estimate)

- Prices (ADR 0003): RAM $10 per GB-month, CPU $20 per vCPU-month, egress $0.05/GB.
- A small idle Go service uses about 20–30 MB RAM and almost no CPU: **about $0.30–0.50 per month**, plus egress (very small at low traffic).
- The Hobby plan includes $5 of usage. I will check real usage after 1 week (Workspace → Usage) and suggest a usage limit.

## 6. Decisions for the owner

1. **Public access**
   - **A. Public URL now** (`*.up.railway.app`, HTTPS), with the rate limit. Anyone with the URL can read the data. The data is public prices only. *(recommended: you can test it from anywhere, and the frontend needs it later)*
   - B. Private only. Only other Railway services can call it. Nothing to test from outside until M6.
2. **Read-only database user** (§3): yes or no. *(recommended: yes)*

## 7. Steps (each one needs approval)

1. Build §2 locally. Run the tests. Commit and push. **Done (`efbb2a4`).**
2. Make an empty `api` service (no source, so no build and no cost). Store the new password in its variable `API_DB_PASSWORD`. Make the `reminx_api` role on `reminx` (production write). Check: `reminx_api` can read the 4 tables and cannot write.
3. Set the `api` service: source, root, watch path, region, restart, health check, and `DATABASE_URL` = `postgresql://reminx_api:${{API_DB_PASSWORD}}@${{Postgres.RAILWAY_PRIVATE_DOMAIN}}:5432/reminx`. No deploy yet.
4. Deploy. Check `/healthz`, `/readyz`, and each endpoint. Check the logs.
5. Make the public domain. Check it with HTTPS. Find the client IP header that Railway sends, then set `CLIENT_IP_HEADER` and check the rate limit.

## 8. Rollback

- Remove the public domain: the API is private at once.
- Remove the `api` service: no more cost. The database is not changed.
- Drop the `reminx_api` role (production write, needs approval): `REVOKE ALL ...; DROP ROLE reminx_api;`
