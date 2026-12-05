# EVIDENCE_MATRIX.md — Tool Evidence Matrix

## Generator vs. Verifier

`agent/claims.py` generates claims from derived artifacts (`postings.jsonl`, `diff.json`, `liveness.jsonl`, and worker notes). `agent/verify.py` validates every claim by going back to the raw HTTP response files, the previous run's raw files, and the HTTP status codes of dedicated liveness requests. It never reads `postings.jsonl`, `diff.json`, or the claim-generation code. Where both sides read the same underlying bytes, the matrix below notes that limitation explicitly.

## Claim Verification Matrix

| # | Claim | Supporting Check | Failure Mode Caught | Why It Fails Differently from the Generator | Where It Falls Short |
|---|---|---|---|---|---|
| 1 | Still live (`live`) | Dedicated `GET` to the posting's own API endpoint (`/v1/boards/{b}/jobs/{id}` or `/v0/postings/{b}/{id}`). `live` requires HTTP `200` and a matching response `id`; `gone` requires `404`; any other status is recorded as `unknown`, never `gone` (`agent/liveness.py`, `verify.check_live`) | Memory or a board list reporting a posting as active when it has been removed ("fresh is not true"); claiming `live` without a direct request | Separate request to a different endpoint, executed later and answered by the posting's own record rather than memory or list parsing | HTTP `200` from the posting API does not prove the web application form is still accepting submissions; budget capped checks at 20 of 38 relevant postings |
| 2 | Listed today | `uid` appears among the IDs parsed directly from this run's final `2xx` raw response body (`verify.raw_boards`) | Parser or diff step dropping or inventing a posting | Reads raw response bytes instead of `postings.jsonl` | Both generator and verifier read the same raw bytes, so a bad upstream server payload is not caught |
| 3 | New (per posting and `count:new`) | Set difference of IDs between this run's raw response files and the previous run's raw files referenced in the memory version read by S1 (bypasses memory's postings map) | Lost or overwritten memory causing existing postings to be miscounted as new (JS3's counter would have reported 400 new on Day 2) | Recomputed from two raw response directories rather than the memory state used by S4 | Assumes the prior memory version came from a single run; across 2+ prior runs, relisted items cannot be re-derived from two directories alone and any nonzero claim fails by design |
| 4 | Summary counts (`listed` per board, `total`, `not_listed`, `unobserved`, and liveness counts) | `len(jobs)` from raw bodies; ID sets as in #3; HTTP status codes from `liveness.jsonl` (`verify.recount`) | Summary counts that contradict the trace (e.g., 218 logged in trace vs. 99 claimed) | Re-counted directly from raw files by separate code rather than copied from `diff.json` or `report.json` | Reads the same raw bytes as the generator |
| 5 | Location | Exact match against the raw JSON location field (`location.name` or `categories.location`) | Summary rewriting or inferring location (e.g., substituting `"US"` from company HQ) | Direct field lookup without interpretation | Multi-location strings are compared as single opaque strings. Found by hand (2026-12-05) on `wealthfront:f5a0963a-…`: Lever's `categories.location` holds only one city (`Palo Alto, CA`), while the page lists four (`allLocations`), so the claim and the check agree on an incomplete field |
| 6 | Remote | `true` iff the raw location field contains `"remote"` | Labeling an on-site role as remote | Direct check on the raw source field | Misses remote eligibility mentioned only in body text; does not model hybrid roles |
| 7 | Work authorization / sponsorship | Quoted text must be a verbatim substring of the raw posting text containing `sponsor`, `visa`, or `work authorization`; `"not stated"` fails if any of those terms appear (`verify.check_sponsorship`) | Fabricated or altered quotes; claiming `"not stated"` when the posting text mentions sponsorship | Substring lookup against raw text rather than re-parsing | Verifies quote presence, not semantic meaning: `out/gap-sponsorship-misreading.txt` shows a flipped claim (`"mentions sponsorship"`) paired with `"visa sponsorship is not available"` passes. Also covers API posting text only—on `affirm:8017340003`, the HTML application form asks about sponsorship even though the API text does not |
| 8 | Pay | Quoted range must be a verbatim substring of the raw text, and the two bounds extracted by a separate parser (`verify._quote_nums`) must match the claim; `"none"` fails if a dollar range exists | Altered salary numbers; fabricated quotes; claiming `"not stated"` when a range is present | Independent numeric parser plus verbatim substring check | Capturing the first dollar range cannot detect multi-tier pay: on `affirm:8017340003`, `$130,000–$180,000` passed verification, but reading the page showed that tier applies only to CA/WA/NY/NJ/CT while other US states are `$115,000–$165,000`. **Fixed in v1.3** (`40fbc73`): claims list every tier with its label, and `check_pay_tiers` requires the claim to cover every `$` range in the raw text (12 of 16 shortlisted postings had 2–3 tiers) |
| 9 | Worker A shortlist (`keep`) | Treated as a judgment rather than a verifiable fact; benchmarked only against my 90 hand labels (`out/independence.txt`) | — | Worker B is not an independent check on A: all 4 of A's errors on my hand labels are also B's errors | Classification quality was measured in JS3 and is not re-evaluated here |
| 10 | Summary status `"verified"` | S8→S9 edge check: requires one verdict row per claim and sets status to `"verified"` iff every row passes (`edges.check_verdict`) | Publishing a summary containing a failed claim | Structural postcondition check on S8 output | — |

## Verification Runs (Committed Outputs)

| Check / Scenario | Artifact Path | Result |
|---|---|---|
| Day 1 (seeded replay) | `out/seeded-20261130-044216Z-of-run-20261123-185425Z/verify.json` | 116 claims, 116 pass |
| Day 2 (live) | `out/run-20261130-044309Z/verify.json` | 123 claims, 123 pass |
| Live liveness checks (#1) | `out/run-20261130-044309Z/liveness.jsonl` | 20 `GET`s: 15 × `200` (`live`), 5 × `404` (`gone`), 0 `unknown` |
| Planted error: `count:new` 22 → 99 | `out/run-20261130-044309Z/planted-count_new/` | Caught: claimed 99, re-derived 22 → `WITHHELD` |
| Planted error: `count:listed:affirm` 218 → 99 | `out/run-20261130-044309Z/planted-count_listed_affirm/` | Caught: claimed 99, re-derived 218 (matching trace `jobs: 218`) → `WITHHELD` |
| Planted error: `affirm:8017340003` pay min 130,000 → 199,000 | `out/run-20261130-044309Z/planted-affirm_8017340003_pay/` | Caught: numbers do not match verbatim quote → `WITHHELD` |
| Planted error: `affirm:8017340003` `live` → `gone` (on HTTP `200`) | `out/run-20261130-044309Z/planted-affirm_8017340003_live/` | Caught: HTTP `200` contradicts `gone` → `WITHHELD` |
| Planted error: `affirm:8017340003` sponsorship without quote | `out/run-20261130-044309Z/planted-affirm_8017340003_sponsorship/` | Caught: missing verbatim quote → `WITHHELD` |
| Known gap demo: flipped sponsorship reading with real quote | `out/gap-sponsorship-misreading.txt` | Passes verification (expected limitation documented in row #7) |
| v1.3 pay tiers, before/after on saved Day 2 (rebuilt after the run) | `out/run-20261130-044309Z/v1.3-pay-tiers/` | v1.2 first-range claims: 12 of 16 fail the tier check; v1.3 claims: 0 of 16 fail |
| `--strict-pay` on the original Day 2 claims | `python3 -m agent.verify out/run-20261130-044309Z --strict-pay` | 111/123 pass → `WITHHELD` (the 12 multi-tier pay claims) |
| Claude summary-writer claim verification | `out/run-20261130-044309Z/claude/` | Did not run (`claude -p` failed OAuth authentication; 1-call budget spent and not retried) |

## Re-running Verification

Run `python3 -m agent.verify out/run-20261130-044309Z` from inside `fall-2026/atharva-c/js4-plan-evidence-memory` to re-check all Day 2 claims, or pass `--plant 'count:new=99'` (or any of the planted mutations above) to test failure detection. Planted runs write exclusively to `planted-*/` subdirectories and never mutate `state/`.
