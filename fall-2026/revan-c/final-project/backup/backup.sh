#!/bin/sh
# Backup of the reminx database to a Railway storage bucket.
#
#   backup.sh backup        Dump reminx, check the dump, upload it, then delete
#                           copies older than RETENTION_DAYS (default 14).
#   backup.sh restore-test  Restore the newest copy into a temporary database,
#                           compare row counts with reminx, then drop it.
#                           Run it when no ingestion job runs (for example at :30),
#                           or the counts can differ by the rows of a new run.
#
# Environment (Railway variable references, never in the repo):
#   DATABASE_URL           postgresql://…/reminx (the script refuses other databases)
#   S3_BUCKET, S3_ENDPOINT, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION
#   BACKUP_PREFIX          folder in the bucket (default: daily)
#   RETENTION_DAYS         default 14
set -eu

MODE="${1:-backup}"
PREFIX="${BACKUP_PREFIX:-daily}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TEST_DB=reminx_restore_test
WORK=/tmp/reminx-backup
TABLES="schema_migrations providers corridors ingestion_runs ingestion_errors quote_observations fx_reference_rates exchange_bids network_fee_observations onramp_fees send_fees offramp_fees ramp_chains bank_fees bank_send_fee_tiers"

: "${DATABASE_URL:?DATABASE_URL is not set}"
: "${S3_BUCKET:?S3_BUCKET is not set}"
: "${S3_ENDPOINT:?S3_ENDPOINT is not set}"
: "${AWS_ACCESS_KEY_ID:?AWS_ACCESS_KEY_ID is not set}"
: "${AWS_SECRET_ACCESS_KEY:?AWS_SECRET_ACCESS_KEY is not set}"
export AWS_REGION="${AWS_REGION:-auto}"

log() { echo "$(date -u +%H:%M:%SZ) $*"; }
fail() { echo "FAILED: $*" >&2; exit 1; }
s3() { aws --endpoint-url "$S3_ENDPOINT" "$@"; }

db="${DATABASE_URL##*/}"
db="${db%%\?*}"
[ "$db" = "reminx" ] || { echo "refusing: DATABASE_URL must point to the database reminx (got '$db')" >&2; exit 64; }
BASE_URL="${DATABASE_URL%/*}"

mkdir -p "$WORK"

# Prints "table rows" lines, one per table, in a fixed order.
counts() {
  for t in $TABLES; do
    printf '%s %s\n' "$t" "$(psql "$1" -XAtq -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM $t")"
  done
}

do_backup() {
  stamp="$(date -u +%Y%m%dT%H%MZ)"
  name="reminx-$stamp.dump"
  file="$WORK/$name"

  log "dump start: database reminx, pg_dump $(pg_dump --version | awk '{print $3}')"
  pg_dump --format=custom --compress=9 --no-owner --no-privileges --file "$file" "$DATABASE_URL"

  # The dump must be readable and must hold the data of every table.
  pg_restore --list "$file" > "$WORK/toc.txt" || fail "pg_restore cannot read the dump"
  for t in $TABLES; do
    grep -q " TABLE DATA public $t " "$WORK/toc.txt" || fail "table $t is missing from the dump"
  done
  size="$(wc -c < "$file" | tr -d ' ')"
  log "dump ok: $name, $size bytes, $(echo "$TABLES" | wc -w | tr -d ' ') tables"

  s3 s3 cp "$file" "s3://$S3_BUCKET/$PREFIX/$name" --only-show-errors
  s3 s3 ls "s3://$S3_BUCKET/$PREFIX/$name" > /dev/null || fail "upload not found in the bucket"
  log "upload ok: s3://$S3_BUCKET/$PREFIX/$name"
  rm -f "$file"

  # Retention by the time in the file name. The new copy is never older than the cutoff.
  cutoff="$(date -u -d "@$(( $(date +%s) - RETENTION_DAYS * 86400 ))" +%Y%m%dT%H%MZ)"
  old="$(s3 s3 ls "s3://$S3_BUCKET/$PREFIX/" | awk -v c="$cutoff" '$4 ~ /^reminx-[0-9]{8}T[0-9]{4}Z\.dump$/ { if (substr($4, 8, 14) < c) print $4 }')"
  deleted=0
  for key in $old; do
    s3 s3 rm "s3://$S3_BUCKET/$PREFIX/$key" --only-show-errors
    deleted=$((deleted + 1))
  done
  kept="$(s3 s3 ls "s3://$S3_BUCKET/$PREFIX/" | awk '$4 ~ /^reminx-.*\.dump$/' | wc -l | tr -d ' ')"
  log "retention: $RETENTION_DAYS days, deleted $deleted, kept $kept"
  log "backup done"
}

drop_test_db() {
  psql "$BASE_URL/postgres" -Xq -c "DROP DATABASE IF EXISTS $TEST_DB" > /dev/null 2>&1 || true
}

do_restore_test() {
  key="$(s3 s3 ls "s3://$S3_BUCKET/$PREFIX/" | awk '$4 ~ /^reminx-[0-9]{8}T[0-9]{4}Z\.dump$/ { print $4 }' | sort | tail -n 1)"
  [ -n "$key" ] || fail "no backup found in s3://$S3_BUCKET/$PREFIX/"
  log "restore test: $key"
  s3 s3 cp "s3://$S3_BUCKET/$PREFIX/$key" "$WORK/restore.dump" --only-show-errors

  trap drop_test_db EXIT
  psql "$BASE_URL/postgres" -Xq -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS $TEST_DB" -c "CREATE DATABASE $TEST_DB"
  pg_restore --no-owner --no-privileges --exit-on-error --dbname "$BASE_URL/$TEST_DB" "$WORK/restore.dump"
  log "restore ok into $TEST_DB"

  counts "$DATABASE_URL" > "$WORK/live.txt"
  counts "$BASE_URL/$TEST_DB" > "$WORK/restored.txt"
  echo "table live restored"
  paste -d ' ' "$WORK/live.txt" "$WORK/restored.txt" | awk '{ print $1, $2, $4, ($2 == $4 ? "same" : "DIFFERENT") }'
  drop_test_db
  trap - EXIT
  log "temporary database $TEST_DB dropped"

  cmp -s "$WORK/live.txt" "$WORK/restored.txt" || fail "row counts differ (did an ingestion job run after the backup?)"
  log "restore test passed"
}

case "$MODE" in
  backup) do_backup ;;
  restore-test) do_restore_test ;;
  *) echo "usage: backup.sh backup|restore-test" >&2; exit 64 ;;
esac
