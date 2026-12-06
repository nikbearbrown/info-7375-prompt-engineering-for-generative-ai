#!/bin/bash
# JS4 Phase 0e manual capture. One GET each, 2 s apart, https only, no redirects, allow-listed hosts only.
# Usage: bash capture.sh <output dir>
set -u
OUT="$1"
UA="jobwatch/2 (INFO 7375 coursework; read-only)"
printf 'name\texpectation\tstart_utc\thttp_code\tcontent_type\tbytes\tcurl_exit\turl\n' > "$OUT/curl_log.tsv"
get() {
  name="$1"; expect="$2"; url="$3"
  start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  meta=$(curl --silent --proto '=https' --max-redirs 0 --max-time 10 -A "$UA" -H 'Accept: application/json' \
    -D "$OUT/$name.headers.txt" -o "$OUT/$name.body" -w '%{http_code}\t%{content_type}\t%{size_download}' "$url")
  rc=$?
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$expect" "$start" "$meta" "$rc" "$url" >> "$OUT/curl_log.tsv"
  sleep 2
}
get 01-greenhouse-stripe-8405746 expected-live   "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8405746"
get 02-greenhouse-stripe-5416444 expected-gone   "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/5416444"
get 03-lever-palantir-4a9e0649   expected-live   "https://api.lever.co/v0/postings/palantir/4a9e0649-a925-4b25-914d-1eea058a3e01"
get 04-lever-palantir-5168e8fd   expected-gone   "https://api.lever.co/v0/postings/palantir/5168e8fd-fec1-4fea-b7a1-81bdaea65850"
get 05-ashby-linear-list-comp    list-with-pay   "https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true"
