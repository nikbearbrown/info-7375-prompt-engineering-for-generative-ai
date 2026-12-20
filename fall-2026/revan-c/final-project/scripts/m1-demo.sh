#!/usr/bin/env bash
# M1 demo: fixture runs only (no provider calls), then the read-only SQL proof.
#   DATABASE_URL must point to reminx_dev (the script refuses anything else).
#   Usage: scripts/m1-demo.sh            (from the repository root, tunnel open)
set -euo pipefail
cd "$(dirname "$0")/.."

: "${DATABASE_URL:?DATABASE_URL is not set}"
db="${DATABASE_URL##*/}"; db="${db%%\?*}"
if [ "$db" != "reminx_dev" ]; then
  echo "refusing: the demo writes fixture rows and runs only on reminx_dev (got '$db')" >&2
  exit 64
fi

run() { # prints the CLI summary line and returns the run ID in $RUN_ID
  local out
  out=$(cd ingestion && node src/cli.ts collect "$@" 2>&1) || true
  echo "$out" | grep -E '^run '
  RUN_ID=$(echo "$out" | sed -n 's/^run \([0-9a-f-]\{36\}\):.*/\1/p')
}

echo "## 1. Tests"
(cd ingestion && npm test 2>&1 | grep -E '^ℹ (tests|pass|fail)')
(cd ingestion && npm run typecheck >/dev/null && echo "typecheck: 0 errors")

echo; echo "## 2. Migrations"
(cd ingestion && node src/cli.ts migrate | grep -v '^database:')

for job in remittance:wise remittance:western_union fx network-fees; do
  echo; echo "## 3. Two fixture runs: $job"
  run --job "$job" --fixture
  run --job "$job" --fixture
done

echo; echo "## 4. Reprocess the last run (same run ID): expect stored 0"
run --job network-fees --fixture --run-id "$RUN_ID"

echo; echo "## 5. SQL proof"
psql "$DATABASE_URL" -X -q -f database/proofs/m1-proof.sql 2>&1 | grep -v '^psql: warning'
