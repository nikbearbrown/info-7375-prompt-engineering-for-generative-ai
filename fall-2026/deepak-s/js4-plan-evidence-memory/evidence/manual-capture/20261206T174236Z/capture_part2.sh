#!/bin/bash
# JS4 Phase 0e, part 2 (Deepak's decision 7): two ids present in evidence/manual-capture/20261110T184001Z
# and absent from runs/20261125T200226Z. One GET each, 2 s apart, https only, no redirects.
# Usage: bash capture_part2.sh <output dir>   (appends to curl_log.tsv)
set -u
OUT="$1"
UA="jobwatch/2 (INFO 7375 coursework; read-only)"
get() {
  name="$1"; expect="$2"; url="$3"
  start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  meta=$(curl --silent --proto '=https' --max-redirs 0 --max-time 10 -A "$UA" -H 'Accept: application/json' \
    -D "$OUT/$name.headers.txt" -o "$OUT/$name.body" -w '%{http_code}\t%{content_type}\t%{size_download}' "$url")
  rc=$?
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$expect" "$start" "$meta" "$rc" "$url" >> "$OUT/curl_log.tsv"
  sleep 2
}
get 06-greenhouse-stripe-6606581 known-gone-by-list "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/6606581"
get 07-lever-palantir-2aa14e4f   known-gone-by-list "https://api.lever.co/v0/postings/palantir/2aa14e4f-d406-486e-9aa8-6ff3358d70a0"
