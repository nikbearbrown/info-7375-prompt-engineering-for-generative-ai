# ADR 0003: Database hosting, local vs Railway

- Status: **Accepted: Option B, Railway only, starting now** (owner decision, 2026-12-15)

## Decision (added after the owner's choice)
- One Railway project `reminx` on the **Hobby** plan. It has one PostgreSQL service.
- Two databases in that one service, so test runs do not touch production data at no extra cost:
  - `reminx`: production. Only real live runs write here.
  - `reminx_dev`: development. Manual tests, fixture runs and migration trials go here first.
- Laptop access: `railway connect postgres` (psql) or `--tunnel-only` (GUI). `DATABASE_URL` for local commands comes from `railway run` or `.env` (never committed).
- The hourly cron services come at M1 step 5 / M2, after the remittance adapters work. Each one needs a separate approval when it is made.
- Offline tests still use PGlite. `npm test` never connects to Railway.
- Backups (2026-12-16): Railway backups need Pro. Own daily `pg_dump` to a Railway bucket, kept 14 days (`backup/README.md`).
- The local Homebrew database `reminx` is no longer used. It stays installed until the owner decides to remove it.
- Sections 1–5 below are the analysis made before the decision.
- Date: 2026-12-15
- Railway facts: read on 2026-12-15 from railway.com/pricing, docs.railway.com (pricing/plans, cron-jobs, databases/postgresql, reference/backups, reference/private-networking, reference/tcp-proxy, cli). **No Railway resources have been made.**

## 1. Railway facts that apply to Reminx

| Item | Fact |
|---|---|
| Plans | Free Trial: $5 one-time credit, 30 days, no card. Free: $5/month credit, 0.5 GB RAM, **services sleep**, 500 MB volume. **Hobby: $5/month incl. $5 usage, 5 GB volume max.** Pro: $20/month incl. $20 usage, 1 TB volume. |
| Usage prices | CPU $20 per vCPU-month. RAM $10 per GB-month. Volume $0.15 per GB-month. Egress $0.05/GB. Private network traffic is free. Billing is per second, and a stopped service costs nothing. |
| Cron | Standard crontab in UTC. Runs are at least 5 minutes apart. A new run is **skipped** if the last one still runs. The service must exit. Start times are not exact to the minute. |
| PostgreSQL | One-click template. Private `DATABASE_URL` inside the project. Public access through a TCP proxy (`DATABASE_PUBLIC_URL`), and the egress is billed. Has a read-only user. |
| Laptop access | `railway connect postgres` (psql), or `railway connect postgres --tunnel-only` for a GUI such as TablePlus. `railway run <cmd>` adds the project's variables to a local command. |
| Backups | Manual, plus daily (kept 6 d), weekly (27 d) and monthly (89 d) schedules. Pro databases start with schedules on. On Hobby you must turn them on. Billed at volume rates. You can only restore into the same project. **Correction 2026-12-16:** Railway now refuses manual backups and backup schedules on Hobby ("only available for Pro workspaces"). Reminx uses its own daily `pg_dump` job instead: see `backup/README.md`. |

## 2. Reminx load estimate (hourly, all sources)

Data: Money Map history has about 61k rows from about 22 weekly runs, so **about 2,800 remittance rows per run**. FX and network fees add fewer than 50 rows per run.

| Item | Estimate | Note |
|---|---|---|
| Rows per month | 2,800 × 720 runs ≈ **2.0 million** | Wise + WU, Money Map method filters |
| Database growth | about **1 GB per month** (≈500 B per row with indexes) | Measure after the first week |
| **Hobby 5 GB volume limit** | **full after about 4–5 months** | The main limit. See §4. |
| Cron run time | about 96 hours per month in total (Wise 5 min, WU 2 min, FX and fees < 1 min, each hourly) | Mostly waiting on the network |
| Monthly cost, Hobby | Postgres always-on ≈ $2.5–3, cron jobs ≈ $0.5, volume ≈ $0.2–0.8 → **≈ $3.5–4.5 of usage** | Inside the $5 included usage, so the **bill is about $5/month**. This is an estimate, not a measurement. |
| Free plan | Not usable | Services sleep, and 500 MB fills in about 2 weeks |

## 3. Options

| Option | Description | Good | Bad |
|---|---|---|---|
| **A. Local only** | Homebrew PostgreSQL for all work | Free. Fast. Safe to break. | **It cannot run hourly in a reliable way** (the laptop sleeps or is off). It does not meet the hourly requirement. |
| **B. Railway only, starting now** | One Railway database for M1 development and for production | One database. Real data from day one. | Costs from day one and needs a card. Test runs and broken migrations go into production data. Network latency on each test. |
| **C. Local for development + Railway for production** *(recommended)* | M1: build and test against local `reminx`. M2: make Railway Postgres + 3 cron services, and run the same migrations there. | Normal dev/prod split. M1 costs nothing. Production data stays clean. The same code works in both places (only `DATABASE_URL` changes). | Two databases to know about. A short gap before hourly data starts. |

Offline tests use PGlite in all options. They need no database server.

## 4. The storage limit (applies to B and C)
Hourly collection fills 5 GB in about 4–5 months. Choose one before the limit:
1. **Keep fewer rows:** Store only the canonical methods, or fewer amounts (for example 9 → 5 amounts). This gives about 40–50% less data.
2. **Archive:** Each month, export old raw rows to Railway object storage ($0.015/GB-month), and keep hourly summaries in Postgres.
3. **Upgrade to Pro** ($20/month, 1 TB).

Recommendation: start with Hobby. Measure the real growth in the first week of M2. Then choose 1 or 2.

## 5. Recommended decision
Option C:
- **M1:** local `reminx` database (already running). No cost.
- **M2:** Railway Hobby project with these services:
  - `postgres`
  - `ingest-remittance-wise`, cron `0 * * * *`
  - `ingest-remittance-wu`, cron `0 * * * *`
  - `ingest-fx`, cron `5 * * * *`
  - `ingest-network-fees`, cron `5 * * * *`

  Turn on daily and weekly backups. The database has no public proxy by default. You use `railway connect --tunnel-only` when you need a GUI.
- Approval needed before M2: a Railway account on the Hobby plan ($5/month + usage beyond $5), and permission for me to make the resources.

If you want hourly data earlier, M2 can start right after M1 step 5 (the remittance adapters), before the FX and network-fee adapters exist.
