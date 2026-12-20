# Reminx database backups

Railway backups need a Pro workspace. Reminx is on Hobby, so it makes its own backups.

## What runs

| Item | Value |
|---|---|
| Railway service | `backup-reminx` (cron `30 6 * * *`, daily 06:30 UTC, restart Never) |
| Image | `backup/Dockerfile`: `postgres:18-alpine` + `aws-cli` |
| Start command | `/usr/local/bin/backup.sh backup` |
| What it does | `pg_dump` (custom format) of `reminx` → check that every table is in the dump → upload → delete copies older than 14 days |
| Where | Railway bucket `reminx-backups` (US East), folder `daily/`, files `reminx-YYYYMMDDTHHMMZ.dump` |
| Credentials | Railway variable references to `Postgres` and `reminx-backups`. Never in the repo. |
| Cost | Bucket storage $0.015 per GB-month. Uploads and downloads are free. |

## Restore test (proof that a backup can be restored)

Run it in a quiet window (minute :10–:55), so that no ingestion job writes between the backup and the test.

1. Set the start command of `backup-reminx` to `/usr/local/bin/backup.sh restore-test`.
2. Deploy from the current settings. Note: "Redeploy" reuses the old deployment config. Use a new deploy (API `serviceInstanceDeploy` with `latestCommit: true`, or "Deploy latest commit" in the dashboard).
3. Trigger a run: `railway cron run --service backup-reminx --yes`.
4. The log shows live vs restored row counts for each table and "restore test passed". The temporary database `reminx_restore_test` is dropped at the end.
5. Set the start command back to `/usr/local/bin/backup.sh backup` and deploy again.

## Real restore (after data loss)

Ask the owner first. A restore writes to production.

1. Stop the hourly jobs: remove the cron schedules of the 4 ingestion services.
2. Download the chosen dump from the bucket.
3. Restore it into a **new** database first (for example `reminx_restored`) with `pg_restore --no-owner --no-privileges --exit-on-error`, with a PostgreSQL 18 client. Check it with `database/proofs/m1-proof.sql`.
4. Switch over: rename the databases, or point `DATABASE_URL` of the services to the new database.
5. Turn the cron schedules on again.

Data that was collected after the backup time is lost. It cannot be collected again.
