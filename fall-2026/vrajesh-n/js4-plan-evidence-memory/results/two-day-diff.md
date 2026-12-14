# Memory diff: version 1 -> version 2

Titles are posting text, shown as data in backticks.

## Totals

| What | Postings |
|---|---|
| gone-404 | 7 |
| gone-weak | 921 |
| new | 806 |
| unchanged (not seen today) | 63 |

## Per board

| Board | In v1 | In v2 | new | gone (lookup 404) | gone (weaker) | unchanged, not seen today |
|---|---|---|---|---|---|---|
| ashby:commure | 84 | 110 | 26 | 0 | 32 | 0 |
| greenhouse:databricks | 901 | 1108 | 207 | 1 | 260 | 0 |
| greenhouse:doordashusa | 439 | 555 | 116 | 1 | 153 | 0 |
| greenhouse:figma | 140 | 182 | 42 | 1 | 49 | 0 |
| greenhouse:gleanwork | 127 | 156 | 29 | 1 | 39 | 0 |
| greenhouse:roblox | 268 | 352 | 84 | 1 | 94 | 0 |
| greenhouse:stripe | 745 | 1005 | 260 | 1 | 254 | 0 |
| greenhouse:twitch | 63 | 63 | 0 | 0 | 0 | 63 |
| lever:palantir | 301 | 343 | 42 | 1 | 40 | 0 |

## Fresh is not true: memory v1 said live, the source says gone (lookup HTTP 404)

- `greenhouse:databricks` #5507088002 `Staff Data Scientist `
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_databricks.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/databricks/jobs/5507088002 HTTP 404
- `greenhouse:doordashusa` #4441676 `Shift Lead - Cherry Hill`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_doordashusa.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/doordashusa/jobs/4441676 HTTP 404
- `greenhouse:figma` #5552560004 `Software Engineer - Growth & Monetization`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_figma.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/figma/jobs/5552560004 HTTP 404
- `greenhouse:gleanwork` #4388073005 `Tech Lead Manager, Connectors`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_gleanwork.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/gleanwork/jobs/4388073005 HTTP 404
- `greenhouse:roblox` #7351202 `Principal Machine Learning Infrastructure Engineer, Ads & Discovery`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_roblox.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/roblox/jobs/7351202 HTTP 404
- `greenhouse:stripe` #5601879 `Data Scientist`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/greenhouse_stripe.json
  - v2 says gone, source: lookup:https://boards-api.greenhouse.io/v1/boards/stripe/jobs/5601879 HTTP 404
- `lever:palantir` #12d13a31-5764-4678-8835-809f0deae49b `Industrial Security Specialist`
  - v1 said live, source: seeded:snapshot-2026-11-01 (replay) data/raw/2026-11-01/lever_palantir.json
  - v2 says gone, source: lookup:https://api.lever.co/v0/postings/palantir/12d13a31-5764-4678-8835-809f0deae49b HTTP 404

## Boards where the drop guard left memory untouched (suspect)

- `greenhouse:twitch`: 63 remembered postings unchanged, no new, no gone recorded
