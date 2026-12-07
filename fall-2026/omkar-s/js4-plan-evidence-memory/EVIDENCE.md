# EVIDENCE — the tool evidence matrix (Chapter 11)

Every claim the agent makes about a posting that Aarav would rely on, with the check behind it.
- **Code:** `js4/checks.py`. Pure functions; no Claude, no network.
- **Outputs:** `runs/<run>/<watcher>/checks.jsonl`, and the claim tables in each `REPORT.md`.
- **When a verdict counts:** the word **verified** is used only when the claim's own check passed, and that check enters from a route other than the one that made the claim.
- **What "verified" means:** the claim agrees with the employer's published bytes at the observation time shown. It does **not** mean the claim is true in the world.

## 1. The matrix

**Who makes each claim:**
- **C1, C2:** the agent's own code (the memory diff).
- **C3–C5:** Claude (`claude-sonnet-5-5`, S7). Claude reads only the posting's **title and prose**. It is **not** shown the structured location field, so that C3 can check against that field.
- **C6:** Claude writing the run narrative from the counts.

### C1 — still live (today)
- **Who makes the claim:** the board list from S3; the posting is in this run's list.
- **Check that supports it:** a per-posting lookup (S6). Greenhouse: `GET …/boards/<b>/jobs/<id>`. Lever: `GET …/postings/<site>/<id>`. 200 with the same id = live; 404 = gone.
- **Failure it catches:**
  - a list that is stale or cached;
  - memory saying "live" from an old observation ("fresh is not true");
  - a kept posting that closed since the list was read.
- **Why it fails differently:** a different endpoint and request, made at a different moment, about one posting. It does not read memory at all.
- **What it shares with the claim (residual):** both come from the same ATS database. If Greenhouse itself is wrong, both agree. **Ashby has no per-posting endpoint** on the allow-list, so Ashby C1 is `not_checkable` (list-only).
- **If it disagrees:** a 404 makes memory say `gone` and the posting is not summarized. A failed lookup is `unknown`, with no retry; it is checked again next run.

### C2 — new since the last run
- **Who makes the claim:** the memory diff (S5): the id is not in memory.
- **Check that supports it:** the **employer's** publish date (Greenhouse `first_published`, Ashby `publishedAt`, Lever `createdAt`) must be after memory's last *complete* look at that board.
- **Failure it catches:**
  - a memory that lost records, or was reset;
  - a board that was incomplete last time, so every posting looks new;
  - a re-listed old posting.
- **Why it fails differently:** it uses the employer's clock, not memory's. A memory bug cannot move the employer's date.
- **What it shares (residual):** Lever's `createdAt` is when the posting was **created**, not when it was **published**. A posting created before our last look but published after it is reported as contradicted when it really is new (see §4, Spotify ced2c220). There is no claim on a board's first look.
- **If it disagrees:** the report says "new to memory, not new on the board". Aarav sees both.

### C3 — location / remote
- **Who makes the claim:** Claude, reading the prose.
- **Check that supports it:** the ATS **structured** fields:
  - Greenhouse: `location.name` and `offices`;
  - Ashby: `location`, `secondaryLocations`, `workplaceType`/`isRemote`;
  - Lever: `categories` and `workplaceType`.
  Also (v2) the quote must be in the posting.
- **Failure it catches:**
  - Claude inventing "remote";
  - Claude taking a company-wide sentence ("we embrace a hybrid work model") as this job's arrangement;
  - a city not in the posting.
- **Why it fails differently:** a lookup in the employer's form fields, not a second reading of the prose. A model's reading is not a check on itself.
- **What it shares (residual):** the employer fills in both the form and the prose. When they disagree (Klaviyo 7792539003: the title says "Remote", the location field says "Boston, MA"), the check reports `sources_disagree` and a person decides. Greenhouse has no workplace field, so hybrid/onsite claims there are `not_checkable` (v2). A posting offering several arrangements is `not_checkable` (v4).
- **If it disagrees:** the claim is stored under `proposed_claims` with its verdict, never as a fact.

### C4 — sponsorship / work authorization
- **Who makes the claim:** Claude: `sponsors` / `does_not_sponsor` / `requires_authorization` / `not_stated`, plus a quote.
- **Check that supports it:**
  - The quote must appear verbatim in the posting (after normalizing HTML and quote marks).
  - It must contain a sponsorship term.
  - Its polarity (negation) must match the value.
  - `not_stated` is checked by searching the whole text for 17 terms. Since v2, hits inside equal-opportunity sentences are skipped.
- **Failure it catches:**
  - a made-up quote ("We sponsor H-1B visas");
  - a real quote about something else;
  - the polarity flipped;
  - "not stated" when the text does mention it.
- **Why it fails differently:** a string lookup in the source plus a fixed word list. It cannot be talked into anything.
- **What it shares (residual):**
  - A lexicon misses phrasing it does not list ("must be eligible for employment in the U.S. without assistance").
  - A real quote can be an employer's false statement. In PREMORTEM P3, a planted sentence was verified because it *is* in the text.
- **If it disagrees:** the claim is stored under `proposed_claims`.

### C5 — pay
- **Who makes the claim:** Claude: min, max, period, quote, or `not_stated`.
- **Check that supports it:** both numbers must appear among the amounts recomputed from the employer's text, and (since **v5**) the min and max together must be **one range the employer states**:
  - `$120,000`, `$140K`;
  - since v3, `132,948.00–189,927.00 USD`;
  - Greenhouse `pay_input_ranges` from the per-posting lookup (`pay_transparency=true`).
  `not_stated` is contradicted if the source has any amount ≥ 1,000 in a pay sentence.
- **Failure it catches:**
  - mis-transcribed digits (150k → 105k);
  - a range from another location or posting;
  - "not stated" when a range exists.
- **Why it fails differently:** a regex recomputation from the bytes, not a model.
- **What it shares (residual):** up to v4 it checked only that the numbers *appear*, so Toast's zone-C minimum plus zone-A maximum passed. **Omkar's blind hand check caught that** (cards 8–9), and v5 requires one stated range. It still does not check which zone or location applies to Aarav. Hourly vs yearly is not checked.
- **If it disagrees:** the claim is stored under `proposed_claims`.

### C6 — the run summary's numbers
- **Who makes the claim:** Claude writes 3–5 sentences from the counts, and declares each number it used.
- **Check that supports it:**
  - every number in the prose must be declared;
  - every declared number must name a trace count and equal it.
  The counts are recomputed from `runs/<run>/<w>/result.json`, `checks.jsonl` and `state/writes.jsonl`.
- **Failure it catches:**
  - "42 in the trace, 99 in the claim";
  - a number the model made up;
  - a label that is not a count.
- **Why it fails differently:** recomputation from the files, not the model's own reading.
- **What it shares (residual):** a number written as a word ("seven") is not seen. A correct number attached to the wrong noun passes. *Real example:* day 2's narrative says "183 were new **to you**", but the count is "new to memory"; C6 verified it.
- **If it disagrees:** **refuse to publish** the narrative. The counts table stays.

### Canary — the checker itself
- **What it is:** two planted wrong claims every run: pay 424,242–979,797, and a made-up "We proudly sponsor every visa".
- **Check:** both must come back `contradicted`.
- **Failure it catches:** a checker that has stopped saying no (for example, it always returns verified).
- **Why it fails differently:** the right answer is known before the run.
- **What it shares (residual):** it only proves that C4 and C5 can say no to these two plants.
- **If it disagrees:** **halt before memory is written** (tested in `test_checker_that_cannot_say_no_halts`).

**Agreement conditions.** Ch. 11: for each check, the condition under which it would have agreed with the claim anyway.
- **C1:** Greenhouse/Lever serve a closed posting with 200. Not seen; the 53 404s show they do report closures.
- **C3:** Claude copies the same structured value the check reads. Prevented: Claude is not given the structured fields.
- **C4 `not_stated`:** the posting uses a phrase outside the 17-term list.
- **C5:** a number that appears elsewhere in the posting (another zone).
- **C6:** right numbers, wrong nouns.

## 2. The checks that ran (outputs)

| Run | C1 live | C2 new | C3 location | C4 sponsorship | C5 pay | C6 narrative | Canary |
|---|---|---|---|---|---|---|---|
| **Day 1, SEEDED** (`runs/2026-11-28T16-56-52Z-day1-seeded/`, checks v1) | 7 not_checkable (seeded day: no lookups, by plan) | 7 not_checkable (first look) | 6 verified · 1 contradicted | 3 verified · 4 contradicted | 7 verified | **verified** (13 numbers) | 4/4 contradicted |
| **Day 2, LIVE** (`runs/2026-11-28T17-01-10Z-day2-live/`, checks v2) | **7 verified (HTTP 200)** · 1 not_checkable (Ashby) | 2 verified · 1 contradicted | 3 verified · 4 contradicted · 1 not_checkable | 8 verified | 7 verified · 1 contradicted | **verified** (15 numbers) | 4/4 contradicted |
| **Day 3, LIVE, run by Omkar** (`runs/2026-11-28T18-34-29Z-day3-live/`, checks v4) | 7 verified (HTTP 200) · 1 not_checkable (Ashby) | — (0 new) | 3 verified · 4 contradicted · 1 not_checkable | 8 verified | 8 verified (2 of them are the merged-zone Toast ranges that v5 contradicts) | **verified** (12 numbers) | 4/4 contradicted |

**Beyond the claims on kept postings:**
- On day 2, C1-style lookups ran on **60** postings: 12 per lookup board, kept ones first.
- **53 returned 404** (gone) and **7 returned 200**.
- 154 not-listed postings were over the cap and are recorded `not_checked` / `not_listed_unverified`, never `gone`.

**The planted error ("42 in the trace, 99 in the claim"), run on the real narratives, not only tested.** There are two kinds of plant (`js4.run.plant`):

1. **One prose number changed.** In each run's own `runs/…/c6-planted.json`:
   - Day 1: "8 job boards" became **65**.
   - Day 2: "1113 postings" became **1170**.

   C6 said **contradicted** both times, and verified the real narratives. *But this kind is caught because 65 / 1170 is undeclared, not by comparing with the trace* (pointed out by the second TA-style review).
2. **The prose number AND its declared value changed together**, so the only way to catch it is to compare the claim with the trace. Added at ~17:34. `python3 -m js4.verify` runs it on both days' **saved real narratives**, and the "c6" lines show the result:
   - day 2: "**postings_collected: claim 1170 but trace 1113**";
   - day 1: "boards: claim 65 but trace 8".

   Both are contradicted. From now on, runs save this plant too.

Unit tests cover both kinds (`tests/test_checks.py::test_c6_planted_number_is_caught`).

## 3. Independence, honestly

| Check | Independent of the claim's generator? | Why / why not |
|---|---|---|
| C1 | **Partly** | Different request and time, same ATS database. Catches staleness, not an ATS lie. |
| C2 | **Partly** | Different clock (the employer's). The memory bug it targets cannot move that clock. But Lever's `createdAt` is a proxy. |
| C3 | **Mostly** | Different field (form vs prose), and Claude never sees the form field. Same author (the employer). |
| C4, C5 | **Mostly** | Deterministic lookups against the same text Claude read. They catch *misreading and invention*, not a false employer statement. |
| C6 | **Yes, for what it checks** | Recomputed from files the narrative did not write. |
| The review of PLAN v0 | **No, not a second person** | Same model family as the author (`review/REVIEW-v0-claude.md`). |

A model reading the same text again would be "the first opinion run twice". No check here asks Claude to grade Claude.

## 4. What the checks themselves got wrong

**The check was wrong five times.**
- Three were found by **Claude Code** reading the posting text against a verdict. That is not Omkar, and not a second person.
- The fourth was found by the TA-style review subagent, and Claude Code then confirmed it from the saved quote.
- **The fifth was found by Omkar's blind hand check:** the only check here that is not Claude. He also decided the checker should change.

Each was logged as a reopening (PLAN.md §9) and fixed with a regression test from the real posting. Past outputs were **not** edited. `python3 -m js4.recheck` recomputes old runs with the current checks, from their saved Claude replies, with no new calls.

| When found | Posting | As run | What the posting says | Fix |
|---|---|---|---|---|
| Day 1 (checks v1) | Klaviyo 8041054003, 8199437003, 7792539003, 7855793003 | C4 *contradicted* Claude's "not stated" | The only hit is "citizenship" in "We do not discriminate on the basis of … citizenship". **Claude was right; the check was wrong.** | v2: skip equal-opportunity sentences |
| Day 1 (v1) | Toast 8334794 | C3 *verified* "hybrid" | The location field says "Remote US". Claude quoted Toast's company-wide "Our Approach to Hybrid Working". **The check agreed wrongly**, the worse error. | v2: "remote" in a location is a workplace; hybrid/onsite on Greenhouse is not_checkable unless the location says remote |
| Day 2 (v2) | Spotify ced2c220 | C5 *contradicted* 132,948–189,927 | The text says "132,948.00–189,927.00 USD". **Claude was right; the regex missed the format.** | v3: amounts with decimals and the currency after the range |
| Day 2 (v2), found by the review | Toast 8164283 | C3 *contradicted* "Boston, New York / hybrid" | "US (remote), Boston (hybrid), or New York (hybrid)". The posting offers both. **Claude's one-value answer is half right, and the check called it wrong.** | v4: a quote that also names the structured workplace → `not_checkable`, `sources_disagree` |
| Day 2–3 (v4), **found by Omkar's blind hand check** (cards 8 and 9) | Toast 8164283, 8386144 (and 8334794 on day 1) | C5 *verified* $104,000–$213,000 | Zone A $133,000–$213,000 · Zone B $115,000–$184,000 · Zone C $104,000–$166,000. **The claim merges zone C's minimum with zone A's maximum. No zone has that range; the check only saw that both numbers appear.** | v5: min and max must be one stated range |

**Recheck results** (`recheck-v5.md` in each run folder; earlier versions are kept):
- day 1: 7 of 21 verdicts change under v5;
- day 2: 4 of 24;
- day 3 (ran under v4): 2 of 24, the two merged-zone Toast pay claims.

**What this does to memory:**
- Day 1's memory (v2) still holds Toast 8334794's "hybrid" as a **verified claim**, because it was accepted under v1. A verdict outlives the checker that produced it.
- **Where the checks version is recorded, and where it is not.**
  - **Day 2's `checks.jsonl`** records `checks_version: "v2"` on every claim row (35 of 39; the other 4 are canaries). The field was added to the run's check rows with checks v2 at 16:58, before day 2.
  - **Day 1's `checks.jsonl`** has none, because it ran under v1.
  - **The verdicts copied into memory** (30 in v4) carry none. The memory copy of the field was added at 17:03:37, after day 2 had written memory.

  So for a verdict *in memory*, the version is found through the run named in its `src`: day 1 = v1, day 2 = v2. The next run will write it into memory too. *(Corrected 2026-11-28 ~17:50: an earlier version of this text said no record anywhere carried the version, which is false for day 2's `checks.jsonl`; caught by the third TA-style review.)*
- Re-verifying stored verdicts when the checks change is in the trigger table (MEMORY.md §6), and is **not automated** (README "Not checked").

**What each day-2 contradiction actually was** (6 as run). This is the honest reading of PLAN §7 prediction 4:

| Posting | Check | What it was |
|---|---|---|
| Klaviyo 7792539003 | C3 | the employer disagrees with itself: the title and text say remote, the location field says Boston |
| Toast 8164283 | C3 | checker error #4 (fixed in v4) |
| Toast 8386144 | C3 | **a Claude misreading**: "hybrid" taken from Toast's company-wide sentence; the job is "Remote, US / Boston" |
| Spotify ced2c220 | C2 | probably a checker error: Lever's `createdAt` is the wrong clock (not fixed, see below) |
| Spotify ced2c220 | C3 | arguable: the text says "some in person meetings, but … work from home"; Lever's form says remote |
| Spotify ced2c220 | C5 | checker error #3 (fixed in v3) |

**Still open, not fixed:**
- **Spotify ced2c220, C2.** Lever `createdAt` (2026-11-05) is before our 11-17 look, so the check says "not new on the board". But the posting was not in the 11-17 list, so it was probably created first and published later. **C2 is probably wrong here.** There is no publish-date field in Lever's public API to switch to.
- **The claim schema has one workplace value.** A posting that offers several arrangements can only be `not_checkable` (v4), never verified.
