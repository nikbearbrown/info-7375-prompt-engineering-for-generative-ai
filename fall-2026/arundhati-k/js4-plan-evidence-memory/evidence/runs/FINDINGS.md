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

## Work authorization: the audit gap and what it found (runs 11a, 11b; 2026-11-30)

- **Gap:** on 11-30, 1,031 of 1,081 postings had the claim "work_auth: silent". C-QUOTE can only test a claim that
  carries a quote, so all 1,031 were `unknown`, and no check covered them.
- **C-SILENT, first version (run 11a, `120d934d`):** all 1,031 passed. But the planted test (the 50 "mentions"
  postings relabelled silent) failed 49 of 50, and **47 of those were the word "sponsor"**, e.g. "builds executive
  sponsorship". The check shared the generator's blind spot.
- **Reading the 50 "mentions" quotes:** only about 10 are about work authorization. The other 40 are "executive
  sponsor", "BIN sponsorship", event "sponsorships", or card-network "Visa". **C-QUOTE passed all 50**, because it
  checks that a quote exists, not what it means.
- **Sense-aware C-SILENT + new C-MENTIONS (run 11b, `a8a1133f`, tests first, logs 08 → 09):**
  - C-SILENT: 1,031 pass.
  - C-MENTIONS: **40 of 50 fail**.
  - Planted: C-SILENT fails exactly the 10 real statements.
  - Before → after: work-auth claims checked for meaning went from **50 of 1,081 (existence only) to 1,081 of 1,081**.
    The agent's "mentions" claim was wrong 40 times out of 50.
- **The 1,031 "silent" claims, in three parts (run 11b):**
  - relevant language found: **0**
  - no relevant language in the text checked: **1,031** (121 of them mention citizenship only inside a
    non-discrimination list)
  - unresolved (no raw text to check): **0**
- **What a C-SILENT "pass" means, and what it does not:** it supports only the narrow claim "this posting does not
  mention work authorization or sponsorship in the text and fields checked". It is **not** evidence about the
  employer's sponsorship policy. Many employers that sponsor never say so in a posting.
- **No check changes a claim or memory.** C-SILENT and C-MENTIONS only report verdicts. The generator's claims and
  `state/` are untouched (`recheck-silent` reads only; the planted relabel works on a copy).
- **Limits:** C-SILENT and C-MENTIONS share one word list, so their agreement is by construction. A wording outside
  that list would still be missed by both. One of the 10 (the Sydney visa line) may describe the job, not the
  employer's stance. The generator (`claims.py`) is unchanged, so new runs still make the 40 wrong "mentions" claims;
  the checks now flag them.

## Known misses of the sense-aware check (Claude's test, 2026-12-01; pinned as tests in `KnownMisses`)

| sentence (hand-made) | C-SILENT | why |
|---|---|---|
| "You build executive sponsorship with customers." | pass | correct: business sense, no longer flagged (the case Arundhati checked on `stripe:8319488`) |
| "We are unable to sponsor candidates for this role." | **pass (missed)** | "sponsor" has no immigration word next to it, so the pattern does not fire |
| "Pay with Visa cards. You will need a visa to relocate." | **pass (missed)** | the card filter skips any "visa" within ~60 characters of "card" |
| "…requires authorization to work without employer sponsorship." | fail | correct |

Arundhati's decision (FRICTIONAL): accept the fix **with these limitations documented**, not as complete.
