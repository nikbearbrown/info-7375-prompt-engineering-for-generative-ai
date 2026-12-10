# Two days of one board

`greenhouse:reddit`, the same endpoint, eleven days apart. Both captures are real
responses with hashes recorded before this run read them — `V1` and
`V2` check them, and `R-BYTES` / `R-GIVEN` stop the run on a mismatch.

| | version | observed | live postings |
|---|---|---|---|
| day 1 | 1 | 2026-10-31 | 163 |
| day 2 | 2 | 2026-11-11 | 157 |

## The diff

- **23 gone** — in the board's response on 2026-10-31, not in its response on 2026-11-11
- **17 new** — the other way round
- **140 in both**

`163 - 23 + 17 = 157`

The 23 are not deleted from memory. Each one is written as
`seen/<id>/live = false` at version 2, with the reason. Deleting the key
would lose that I had ever seen the posting; leaving it `true` is the
next section.

## Fresh is not true

A posting my memory lists as live, which is gone.

- **id** `7954598`
- **title** Senior Business Engineer - Ads
- version 1 holds `live = True`, observed **2026-10-31**, written **2026-12-07**
- version 2 holds `live = False`, because the board's own response of 2026-11-11 does not contain it

> version 1 says live and was written minutes ago. Without the retraction in version 2, latest() would still answer True, and a shortlist built from it would send me at a posting that is not there.

Asked for that key today, the store returns a `Stale` wrapping the value `False`, 26 days past its `max_age_days`.

So there are two separate failures here and the store distinguishes them:
the value was **wrong** (the posting had closed), and the observation is
**old** (eleven days before the second capture, and weeks before today).
A store that only tracked age would have reported the first one as fresh
for the eleven days in between.

## What this is not

a count of roles filled. A posting can be unpublished, reposted under a new id, or moved between boards, and nothing in this repository can tell those apart.

`seen/<id>/live = false` means exactly "absent from the board's response on
2026-11-11". It does not mean filled, withdrawn, or closed to applicants, and
the claims matrix abstains on all three.

## The postings that went

| id | title on 2026-10-31 |
|---|---|
| `7954598` | Senior Business Engineer - Ads |
| `8017242` | Senior Client Account Manager, Global Strategic Accounts (Tech/AI) |
| `8022260` | Senior Business Engineer - Ads |
| `8022441` | Senior Software Engineer, Core Platform |
| `8022446` | Senior Software Engineer, Core Platform |
| `8022447` | Senior Software Engineer, Core Platform |
| `8022448` | Senior Software Engineer, Core Platform |
| `8022449` | Senior Software Engineer, Core Platform |
| `8048988` | Staff Software Engineer, Media Experience |
| `8074846` | Senior, Business Risk & AI Automation |
| `8074860` | Senior, Business Risk & AI Automation |
| `8077785` | Senior GTM Insights Automation Manager |
| `8120503` | Senior Product Manager, Ads -  Shopping Catalogs |
| `8120566` | Staff Product Designer, Presence |
| `8127002` | Staff Android Engineer, Brand Ad Formats |
| `8157580` | Senior Data Scientist, Ads Integrity |
| `8187652` | Staff Machine Learning Engineer, App Ads Modeling |
| `8211850` | Senior iOS Engineer, Media Experience |
| `8214910` | Software Engineer, Ingestion Platform |
| `8238227` | Staff Product Manager, Youth |
| `8244090` | Senior Client Partner, Large Customer Sales (Tech) |
| `8249469` | Lead Client Partner, Global Strategic Accounts (Tech) |
| `8319536` | Machine Learning Engineering Manager -  Core Ads Ranking |

