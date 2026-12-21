# M2 step 3 plan: hourly cron services on Railway

- Date: 2026-12-16
- Status: **Done** (2026-12-16). Results: `docs/implementation-log.md`. The network-fee service is named `reminx`, not `ingest-network-fees`.
- Prerequisites done: first push (`fa2a9d1`), production migrations on `reminx` (0001–0004, proof P1 passes).

## 1. Services

| Service | Schedule (UTC) | Start command | Typical run time |
|---|---|---|---|
| `ingest-remittance-wise` | `0 * * * *` | `node src/cli.ts collect --job remittance:wise --live` | about 5 min |
| `ingest-remittance-wu` | `0 * * * *` | `node src/cli.ts collect --job remittance:western_union --live` | about 2 min |
| `ingest-fx` | `5 * * * *` | `node src/cli.ts collect --job fx --live` | under 1 min |
| `ingest-network-fees` | `5 * * * *` | `node src/cli.ts collect --job network-fees --live` | under 1 min |

- The start command calls `node` directly, not `npm run`. This keeps the exit code and the log clean.
- Each job stops at `RUN_DEADLINE_MS` (default 20 min), so a run always ends before the next hour.
- Railway skips a run if the previous run still runs. The advisory lock also stops overlap (exit code 3).

## 2. Deploy source: GitHub repo (recommended)

| Setting | Value |
|---|---|
| Repo and branch | `revan1010/reminx`, `main` |
| Root directory | `ingestion` |
| Watch paths | `/ingestion/**` (a change in `docs/` does not redeploy) |
| Builder | Railpack (default). Node version comes from `engines.node` (`>=26` → 26). Node 26 is an LTS version. |
| Build command | None. Node runs the `.ts` files directly. |

Why GitHub and not `railway up`:
- The code writes `RAILWAY_GIT_COMMIT_SHA` into `ingestion_runs.code_version`. With `railway up`, every run shows `+local`, and you cannot trace a row to a commit.
- A deploy comes only from a commit that is on GitHub, not from local files that are not committed.
- `railway up` needs 4 manual uploads for each change.

Owner action needed first: the Railway GitHub app must have access to `revan1010/reminx`. This is a GitHub setting, so you must do it. I will check if it is already done.

## 3. Variables (the same on all 4 services)

| Variable | Value |
|---|---|
| `DATABASE_URL` | `postgresql://${{Postgres.PGUSER}}:${{Postgres.PGPASSWORD}}@${{Postgres.RAILWAY_PRIVATE_DOMAIN}}:5432/reminx` |
| `RAILPACK_NODE_VERSION` | `26` (pins the major version) |

- The value is a Railway **variable reference**. The password is never in the repo, and I never see it or type it.
- `Postgres.DATABASE_URL` cannot be used as it is, because it points to the database `railway`. The reference above uses the same user and password, but the database `reminx`.
- Traffic goes on the private network. It is free and does not use the public TCP proxy.
- If you rotate the password, the reference updates. The next run uses the new value.
- The other settings (`HTTP_TIMEOUT_MS`, `MAX_ATTEMPTS`, `REQUEST_DELAY_MS`, `RUN_DEADLINE_MS`) keep their defaults. `WU_SENDER_STATE` is `MA` in the code.

## 4. Restart policy: **Never** (important)

- The default restart policy is **On Failure, up to 10 restarts**.
- Our jobs exit with 2 (partial) or 3 (lock held) in normal conditions. Railway sees a non-zero exit as a crash.
- With the default, one partial run can restart up to 10 times. That sends up to 10 extra sets of live requests to the providers, and it can cause blocks.
- So each service gets restart policy **Never**. The next hourly run is the retry.
- Note: a partial run shows as "Crashed" in the Railway cron list. The real status is in `ingestion_runs`.

## 5. How I make the services

- **Not with IaC (`.railway/railway.ts`).** In single-file mode, `railway config apply` deletes every resource that is not in the file, for example the Postgres service. Also, the docs show no keys for a cron schedule or a restart policy.
- **Not with `railway.json`.** Config as code is deprecated. New services cannot use it, and the hard cutoff is 2027-01-01.
- **Plan:**
  1. `railway add --service <name> --repo revan1010/reminx --branch main --variables ...` for each service.
  2. Set root directory, start command, cron schedule, restart policy and watch paths with the Railway public API (`railway api`). Before I use it, I read the API schema (read-only) to confirm the field names.
  3. If the API does not support a setting, you set it in the dashboard. I give you the exact values.
  4. I read back all settings (`railway service status`, API read) and show them to you.

## 6. Rollout in stages (each stage needs approval)

| Stage | Action | Live provider calls |
|---|---|---|
| A | Make `ingest-network-fees` only. Trigger 1 run with `railway cron run`. Check the run in `reminx` (read-only). | 9 requests to public chain RPCs |
| B | Make `ingest-fx`. Trigger 1 run. Check it. | about 18 requests to exchanges |
| C | Make `ingest-remittance-wise` and `ingest-remittance-wu`. Trigger 1 run each. Check them. | Wise 90 tasks, WU 90 tasks |
| D | Let the hourly schedules run. After a few hours, do step 6 (evidence). | hourly |

Stage A uses the job with the lowest risk. It tests the build, the variable reference, the private network, the exit and the restart policy before the remittance providers get any traffic.

## 7. Cost (estimate from ADR 0003, not measured)

- 4 cron services: about 96 hours of run time per month in total, **about $0.5 per month**.
- Postgres always-on and volume: about $3–4 per month.
- Total usage is inside the $5 that Hobby includes, so the **bill stays about $5 per month**.
- A cron service costs nothing between runs.
- I will check the real cost with `railway metrics` after the first week.

## 8. Risks

| Risk | Control |
|---|---|
| A provider blocks Railway's IP addresses (HTTP 403, HTML, CAPTCHA) | The job stops that provider for the run (M1 rule). No user-agent tricks, no proxies. I report it to you. |
| Each push to `main` redeploys the 4 services | Watch paths limit it to `ingestion/**`. A deploy does not start a job; only the schedule does. I will confirm this in stage A. |
| A run hangs and blocks later runs | Job deadline of 20 min, HTTP timeout of 15 s, the CLI closes the database pool. |
| Storage fills in about 4–5 months | M2 step 5 (retention plan). |
| The password was exposed once in a chat | Rotate it before or after stage A. The reference updates. |

## 9. Approvals needed

1. Approve this plan.
2. Give the Railway GitHub app access to `revan1010/reminx` (only if it does not have access).
3. Approve stage A: make 1 paid service and send 1 live run.
4. Then approve stages B, C and D, one at a time.

## Sources

- docs/adr/0003-database-hosting-local-vs-railway.md (pricing and cron facts, read 2026-12-15)
- https://docs.railway.com/cron-jobs
- https://docs.railway.com/deployments/restart-policy
- https://docs.railway.com/config-as-code
- https://docs.railway.com/infrastructure-as-code
- https://railpack.com/languages/node/
