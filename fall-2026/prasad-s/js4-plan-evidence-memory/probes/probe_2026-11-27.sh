#!/bin/bash
# JS4 pre-Run-1 probe, PLAN.md v2.1 §0 step (1). Run by Prasad with curl, outside the agent.
# Run from the JS4 folder: bash probes/probe_2026-11-27.sh
set -euo pipefail
UA='js2-loop-tools-diff/0.7 (INFO 7375 course project)'
OUT=probes/2026-11-27
BASE=https://boards-api.greenhouse.io/v1/boards/duolingo/jobs
mkdir "$OUT"

get() {
  local name=$1 url=$2 code
  code=$(curl -sS --proto '=https' --max-time 10 -A "$UA" \
    -D "$OUT/$name.headers.txt" -o "$OUT/$name.json" -w '%{http_code}' "$url")
  echo "$name $code $url" | tee -a "$OUT/requests.txt"
}

get list "$BASE"

LIVE=$(python3.13 - "$OUT/list.json" vault/final_heldout_ids.tsv <<'PY'
import json, sys
jobs = json.load(open(sys.argv[1]))["jobs"]
sealed = {f.strip() for line in open(sys.argv[2]) for f in line.split("\t")}
print(next(str(j["id"]) for j in jobs if str(j["id"]) not in sealed))
PY
)
FAKE=999999999
python3.13 - "$OUT/list.json" "$FAKE" <<'PY' | tee -a "$OUT/requests.txt"
import json, sys
ids = {str(j["id"]) for j in json.load(open(sys.argv[1]))["jobs"]}
print("fake id", sys.argv[2], "in list:", sys.argv[2] in ids)
PY

get "live_$LIVE" "$BASE/$LIVE"
get "fake_$FAKE" "$BASE/$FAKE"

python3.13 - "$OUT/live_$LIVE.json" "$LIVE" <<'PY' | tee -a "$OUT/requests.txt"
import json, sys
d = json.load(open(sys.argv[1]))
print("known-live control: asked", sys.argv[2], "got id", d.get("id"))
PY

python3.13 - "$HOME/js3-snap-runner/evidence/ashby_notion_2026-11-17T195340Z_a1.json" vault/final_heldout_ids.tsv <<'PY' | tee "$OUT/ashby_isListed.txt"
import json, sys
from collections import Counter
jobs = json.load(open(sys.argv[1]))["jobs"]
sealed = {f.strip() for line in open(sys.argv[2]) for f in line.split("\t")}
print("ashby:notion 2026-11-17, isListed values, sealed excluded:", dict(Counter(str(j.get("isListed", "absent")) for j in jobs if str(j["id"]) not in sealed)))
PY

cat > "$OUT/ashby.txt" <<'TXT'
No Ashby per-posting URL was probed. Ashby's public Job Postings API documents one endpoint,
GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}, which returns all of a board's
published postings (https://developers.ashbyhq.com/docs/public-job-posting-api, read 2026-11-27).
Per-posting data (jobPosting.info) belongs to Ashby's authenticated API, and GATE.md §5 never lets the
agent use a credential. So Notion's liveness stays list-only (PLAN.md v2.1 §0, R11).
TXT

(cd "$OUT" && shasum -a 256 *) > "$OUT.SHA256SUMS.txt"
echo "saved: $(ls "$OUT" | wc -l | tr -d ' ') files in $OUT; hashes in $OUT.SHA256SUMS.txt"
