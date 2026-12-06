# Two-day diff: JS3 import (2026-11-22) vs JS4 live run (2026-12-04)

- **Day 1:** JS3 run `run-20261122T042828Z-07c6f0`, observed `2026-11-22T04:28:28Z` (UTC run
  start), imported into JS4 memory as v1 on 2026-12-04. The import is the baseline; it is not a
  new observation. Files: `evidence/import/source-js3-live-text-1/raw/…`, `evidence/runs/live-day2/memory/v1.json`.
- **Day 2:** live run `run-20261204T175113Z-77684b`, run by Tushar in Terminal. Listings were
  observed at `2026-12-04T17:51:13.54Z` (Stripe, Linear) and `17:51:13.76Z` (Notion); the Stripe
  lookups ran from `17:51:13.96Z` to `17:51:15.96Z`. Files:
  `evidence/runs/live-day2/run-20261204T175113Z-77684b/`.
- **Scope:** "new" means new to JS4 memory since the imported JS3 baseline. It does not mean
  newly published, or unseen in JS1/JS2. "Gone" means HTTP 404 from the Stripe single-job
  lookup at that moment. "Unknown" means absent from an accepted listing and not confirmed gone.

| Board | Day 1 | Day 2 | new | absent | reappeared | gone (404) | unknown | lookup_live |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| greenhouse/stripe | 777 | 749 | 79 | 107 | 0 | 20 | 87 | 0 |
| ashby/notion | 170 | 175 | 16 | 11 | 0 | n/a (no Ashby lookup route) | 11 | n/a |
| ashby/linear | 32 | 31 | 1 | 2 | 0 | n/a (no Ashby lookup route) | 2 | n/a |

Identities per board: day 2 = day 1 − absent + new (Stripe 777 − 107 + 79 = 749; Notion 170 − 11 + 16 = 175;
Linear 32 − 2 + 1 = 31). Absent = gone + unknown + lookup_live (Stripe 20 + 87 + 0 = 107).

## Where each count comes from

Every count was produced twice: once by the production report and once by a recount that does not import `agent/`.

| Count | Production source | Independent source |
|---|---|---|
| Day 1 | `memory/v1.json`; `evidence/import/manifest.json` `counts` | `evidence/import/independent-recount.txt`; `checks/live-day2/two-day-recount.txt` |
| Day 2 | `summary.json` `boards[*].unique_ids` (749 / 175 / 31) | `checks/live-day2/listing-gate.txt`; `two-day-recount.txt` |
| new | `summary.json` `new` and `new_ids`; `diff.json` `boards[*].new` | `checks/live-day2/new-count-recount.txt` (79 / 16 / 1, match); `two-day-recount.txt` |
| absent | `summary.json` `absent`; `diff.json` `absent` lists | `two-day-recount.txt`; `summary-check-clean-control.txt` (recomputed, equal) |
| reappeared | `summary.json` `reappeared` = 0 | `summary-check-clean-control.txt`; 0 by construction, since every v1 record was `live` |
| gone (404) | `summary.json` `confirmed_gone`; `lookups.results` (20 × "gone") | `checks/live-day2/stripe-liveness-ab.txt` (20 rows: A absent and B 404); files `run-…/lookups/greenhouse/stripe/<id>/attempt-1.meta.json` and `.raw` |
| unknown | `summary.json` `unresolved` (87 / 11 / 2); `memory/v3.json` status `unknown` | `two-day-recount.txt` (`v3_status_unknown`); `checks/live-day2/memory-history.txt` (100 unknown in total); `ashby-membership.txt` (absent_unknown 11 and 2) |
| lookup_live | `summary.json` `lookup_live` = 0 | `stripe-liveness-ab.txt` (no 200 responses) |

Paths in the second column are relative to `evidence/runs/live-day2/run-20261204T175113Z-77684b/`;
paths in the third column are relative to `evidence/checks/` unless they say otherwise.

## Limits

- **Stripe coverage:** only 20 of the 107 absent Stripe IDs were looked up, because of the
  20-target cap. The 20 are the numerically lowest absent IDs, so they are not a random sample.
  All 20 returned 404. The other 87 remain unknown; that is not a claim that they are open or
  closed.
- **Ashby:** absence stays unknown. There is no Ashby single-job route, and nothing was
  marked gone.
- **Both checks share a provider:** the Stripe listing and lookups are two observations from the same
  provider about 0.4–2.4 s apart. They are not independent confirmation of the provider's own
  accuracy.
- **No completeness claim:** passing the listing gate (749 ≥ 621.6 for Stripe) does not show that
  any feed is complete.
- **Changed fields** (not in the table above): Stripe 24 postings (title, location, offices),
  Notion 3 (title, location, address), Linear 0. See `diff.json` `boards[*].changed`.
