# EVIDENCE — the tool evidence matrix

Riya Kapadnis · v1.0 · 2026-11-30, **written before the checks were coded**. Results of the checks that ran are in §3.
"Generator" = the code that produces the claim (S3). "Check" = the code that tests it (S4/S7).

## 1. The claims I would rely on, and their checks

| Claim (per posting) | Generator (S3) | Check | What failure the check catches | Why it fails differently from the generator |
|---|---|---|---|---|
| **live**: the posting is still open | it is in today's board list | **C-LIVE**: GET the single posting `boards-api.greenhouse.io/v1/boards/<b>/jobs/<id>`. 200 = pass, 404/410 = fail (gone), timeout/5xx = `not run: transient` | the list is cached or lags behind removals; a job closed after the list was built; my parser kept an id the list did not really have | a **separate endpoint and a separate request at a later time**, judged by HTTP status, not by my parser. Greenhouse only. Ashby: `not run` (no per-posting endpoint on the allow-list), stored unverified |
| **still live (remembered)**: memory says it was live | memory `status: live` from an earlier version | **C-GONE**: is it in today's list? If not, and it is a Greenhouse posting in the sample, C-LIVE on it | **fresh is not true**: memory keeps saying "live" for a job that has closed | memory is a past observation; the check is a fresh lookup against the source |
| **new**: not seen before | `new_since_v{N}`: id not in the snapshot taken at S0 | **C-NEW**: reload `memory/versions/v{N}.json` **from disk** (sha256-verified) and test membership; also compare with the posting's own `first_published`/`publishedAt` | the agent compared against the wrong version (e.g. its own just-written memory, so "new" = 0); a set bug; "new to me" vs "new on the board" (reposts, old jobs seen for the first time) | a different code path (file + hash, not the in-process snapshot), plus an **employer-supplied date**, which my memory never wrote |
| **US location / remote** | JS3 `location_state` on the parsed location string | **C-LOC**: re-read the raw JSON for that id from the saved gzip (`location.name`, or Ashby `location` + `secondaryLocations` + `isRemote`/`workplaceType`) and recompute | my parser dropped a field (e.g. secondary locations, `isRemote`), or the claim was attached to the wrong posting | reads the **raw source**, not the parsed record. **Not independent in the rule**: both use the same `location_state` words, so a rule blind spot ("SF / London") passes both. I say so in the sign-off |
| **work authorization / sponsorship**: what the employer says | phrase rules on the posting text → `says_no_sponsorship`, `says_sponsorship`, `requires_authorization`, `mentions`, or `silent`, with the quote | **C-QUOTE**: the quote must appear **verbatim** in the plain text recomputed from the raw body | a quote made up, paraphrased, cut, or taken from another posting | string search in the source, not a re-run of the phrase rules. **It does not check polarity**: a real quote can still be classified wrong ("we are not unable to sponsor"). Listed under Not checked |
| **pay**: the stated range | Ashby `compensation` summary, or a `$N – $M` pattern in the text | **C-PAY**: every number in the claim appears verbatim in the raw source text/field, and min ≤ max | a number mistyped or carried over from another posting; min/max swapped | a lookup of each number in the source. It doesn't catch the wrong currency or wrong period (hourly/annual), which are Not checked |
| **the summary's numbers** (boards read, postings, new, gone, checks passed/failed) | S7 report writer | **C-TRACE**: recount from the **raw files and verdict records** with separate code, and compare to every number in the summary | a summary that says something the run did not do: **"42 in the trace, 99 in the claim"** | a separate recount from the evidence, not a reread of the summary's own totals (PLAN review #17) |

## 2. Which checks run, and the planted error

All seven checks are coded. Required by the brief: at least three run, one catching a planted error.

- **Planted error 1 (C-TRACE):** after a real run, a copy of the summary gets one number changed (the count of new
  postings, to 99) and is checked. Expected: C-TRACE fails, and the report is withheld with "summary says 99, recount
  says N".
- **Planted error 2 (C-QUOTE):** a copy of one real sponsorship claim gets one word changed in its quote. Expected:
  fail.
- **Planted error 3 (C-NEW):** "new" is recomputed against the version the run just wrote instead of `v_read`.
  Expected: C-NEW fails, because its reading of the real `v_read` file disagrees.

Planted copies are labeled `PLANTED` in their file names. They never replace the real report.

## 3. Results

*Added after the runs. §1–§2 above are as committed in `5627809`, before the checks were coded.*

**All seven checks ran** on Day 0 (SEEDED), Day 1 (live) and Day 2 (live, under PLAN v1.2). Counts are per claim, from `runs/runs/<run>/report.md`,
recounted by C-TRACE from the files.

| Check | Day 0 (SEEDED, 2,576 postings) | Day 1 (live, 2,567 postings) | Day 2 (live, 2,558, v1.2) | What a pass means, and what it does not |
|---|---|---|---|---|
| C-LIVE | 2,576 not run (no lookups: replay) | **2,567 not run** (see F1) | **4 pass** (HTTP 200), 2,554 not run | Day 1 spent all 10 lookups on "gone?" candidates, so no listed posting was checked. Amended for Day 2 (PLAN §11 A1) |
| C-GONE | 0 candidates (first day) | **10 fail = confirmed gone (HTTP 404)**, 410 not run | **6 fail** (404), 445 not run | "fresh is not true": 10 postings that memory listed as live on 2026-11-10 are **gone**, confirmed by the source. 410 more are missing from today's lists but unverified |
| C-NEW | 2,576 pass | 2,567 pass | 2,558 pass | the claim matches the sha-verified v{read} file on disk. It doesn't show the posting is new on the board; that's `published_*` (F4) |
| C-LOC | 2,576 pass | 2,567 pass | 2,558 pass | parser = raw fields. **Not independent in the rule**, so a pass says nothing about rule blind spots |
| C-QUOTE | 731 pass, 1,845 not run (silent) | 718 pass, 1,849 not run | 726 pass, 1,832 not run (includes Notion's 7 now `says_no_sponsorship`) | the quote is really in the source. **Not that the label is right**: all of F2's mislabels passed |
| C-PAY | 1,077 pass, 1 **fail**, 1,498 not run | 1,718 pass, 1 **fail**, 848 not run | 1,706 pass, 1 fail (the same "$250 - $1B"), 851 not run | the fail was a **real generator error** (F3): "($250 - $1B revenue)" read as pay |
| C-TRACE | pass | pass | pass | every summary number = the recount from the files |

### Planted errors (EVIDENCE §2), all caught

Run: `python3 tools/plant.py --run runs/runs/20261130T200933Z-day1-live`. Output:
`runs/runs/20261130T200933Z-day1-live/PLANTED-checks.json`, `PLANTED-output.txt`, `PLANTED-WITHHELD.md`.

| Plant | Check | Result |
|---|---|---|
| P1: summary `total_new` changed **411 → 99** | C-TRACE | **caught.** Mismatch `total_new: summary 99, recount 411`; the report is withheld (`PLANTED-WITHHELD.md`). Control (unplanted summary): 0 mismatches. This is the brief's "42 in the trace, 99 in the claim" case, with 411 |
| P2: a real Anthropic quote "do sponsor" → "do not sponsor" | C-QUOTE | **caught**: real quote pass, planted quote fail |
| P3: "new" computed against v4 (the version Day 1 wrote) instead of v2 (read) | C-NEW | **caught: 411 of 411** wrong claims fail against the v2 file on disk |

### What the checks could not catch (seen in the real data)

- **F2:** C-QUOTE passed real quotes with the wrong label. "requires authorization to work in the United States
  without employer sponsorship" → `mentions` (Notion, 7 postings); "OpenAI will sponsor the clearance process" →
  `says_sponsorship` (2). Fixed in the rule for Day 2 (PLAN §11 A2). The offline recheck of Day 1
  (`RECHECK-v1.2-sponsorship.json`) moves exactly those 9, and C-QUOTE passes the 9 new quotes.
- **F3:** C-PAY caught "$250 - $1" only because min > max. A revenue range with min < max ("$10M - $50M revenue")
  would pass. Hourly ranges ($33–$38) pass with `interval: null`; 17 Day-1 pay claims have max < 1,000.
