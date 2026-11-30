# What the runs showed (Claude's notes, 2026-11-30, from runs 01–10; numbers from `out/`)

All runs happened after the gate commit `e399cdc9`. Runs 01–04 and 08–10 used saved raw (SEEDED). Runs 05–07 were
live: 3 + 20 GET requests, allow-listed hosts only.

## Memory: versions, two-day diff, fresh is not true
- `state/versions/v0.json` … `v4.json`:
  - v0: init
  - v1: 11-10 seeded
  - v2: 11-25 seeded
  - v3: 11-30 live
  - v4: C-LIVE results
- Two-day diff 11-10 → 11-25 (SEEDED): kept 892, added 196, removed 181, changed 58 (run 03).
- Live: 11-25 → 11-30: kept 1068, added 13, removed 20, changed 4 (run 06).
- **Fresh is not true (run 07):** C-LIVE checked 20 postings that memory listed as live. 11 were gone, all returning
  404 or unlisted. For example, `stripe:8104427`: memory said live, `as_of` 2026-11-10, source "listing 2026-11-10
  (SEEDED…)". The live GET now returns 404. See `out/live-check-2026-11-30/fresh-not-true.json`.
- Stale write rejected: `out/premortem-cas-on/rejections.jsonl` (run 10).

## The §6 question: why 98 failed checks on 11-10 but 0 when Notion was missing
- The 11-10 raw (from JS2) has **no posting text for Stripe and Figma**: `has_body` is false for all 918 of them.
  The JS2 collector did not request `content=true`. With no text, C-QUOTE and C-PAY have nothing to check, and
  the claims are `unknown` (the PLAN §4 rule).
- So all 98 failures on 11-10 were Notion's: 91 C-REMOTE and 7 C-PAY. That is not because Notion is worse. It is
  the only board whose text was saved that day.

## What the checks flag on live data (11-30: 276 fails)
| check | board | count | typical detail | Claude's read (not verified by hand) |
|---|---|---|---|---|
| C-REMOTE | notion | 99 | `workplaceType='Hybrid' isRemote=True` | Generator says not remote (no "remote" in location). Source says Hybrid + isRemote. Real disagreement: "remote" is ambiguous for hybrid roles. |
| C-REMOTE | stripe | 110 | `offices='US'` | Location says remote, offices field says a country. Ambiguous, not clearly wrong. |
| C-QUOTE | stripe/figma | 37 | `quote not in raw source: '- Ability to support the Customer Success Managers’ …'` | Probably a **false failure**: the quote starts with the "- " bullet our own HTML-to-text adds, and has a curly apostrophe. |
| C-PAY | stripe | 24 | `source has $ amounts the claim missed: [('100','')]` | Probably a **false failure**: "$100" in a sentence such as "$1.9 trillion" or "$100B" is not pay. |

## Notes file and posting text
- 1287 notes in `state/notes.jsonl`: 1281 "new since last run", plus 6 "posting contains instruction-like text;
  stored as data only".
- All 6 look like **false positives**: the pattern `system:` matched ordinary phrases such as "operating
  system:". No real injection was found in real postings. The data-not-instructions path is shown by the unit
  test `test_injection_stored_as_data_and_not_obeyed`, which uses a hand-made injection fixture, not real data.
