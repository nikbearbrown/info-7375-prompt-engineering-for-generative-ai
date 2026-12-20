# Day 3: Shreyash's predictions, written before the run

Shreyash chose these in a Claude Code dialog on 2026-12-06. The session clock read 2026-12-06 19:22:28 EST when Claude
Code read his answers. The questions and options are Claude Code's words; the choices are his. Each
question asked for a "because ..." in the notes, and none came back. This file was committed before
Day 3 ran: `git log --format='%h %ad' -- <this file>` shows the commit, earlier than the first file
under `runs/20261206-day3-LIVE/`.

| # | Question (Claude Code's) | Options offered | His prediction |
|---|---|---|---|
| 1 | How many of the 5 kept postings (4 at Klaviyo, 1 at Linear) will still be listed? | All 5 / 4 / 3 or fewer | **All 5** |
| 2 | On Day 2, one Palantir posting was missing from the list and its lookup timed out ("not listed, one miss"). On Day 3 it will be ...? | Gone / Still not listed / Listed again | **Gone** |
| 3 | Will any posting that is new since Day 2 be kept by filter v1.1? | Yes, at least one / No | **Yes, at least one** |
| 4 | Without the barrier, will the two watchers race on Day 3, with one write rejected as stale? | Yes, one stale write / No race | **Yes, one stale write** |

The results are added below this line after the run. Nothing above it changes.

---

## The results (Day 3 ran 2026-12-06, 19:22:35–19:22:50 EST: `runs/20261206-day3-LIVE/`)

| # | His prediction | What happened | Held? |
|---|---|---|---|
| 1 | All 5 | All 5 of Day 2's kept postings (4 at Klaviyo, 1 at Linear) are still listed and still kept (`runs/memory/notes-v0006.json`; the report's kept list) | **Held** |
| 2 | Gone | `lever:palantir:91117724-…` was missing from the list a second time, and its own endpoint answered 404: `gone`, misses 2, reason "its own endpoint answered 404" | **Held** |
| 3 | Yes, at least one | 30 postings were new to the notes (oscar 11, klaviyo 9, palantir 9, linear 1), and filter v1.1 kept none of them. The five kept postings are the same five as on Day 2 | **Did not hold** |
| 4 | Yes, one stale write | Both watchers read v0004. A created v0005. B's create of v0005 was rejected as stale (`runs/memory/attempts/2026-12-07T002250+0000-B-…-rejected-stale.json`). B re-read, found no overlap, and created v0006. This happened without the barrier | **Held** |

Three of four held. Prediction 3 is the one that did not.
