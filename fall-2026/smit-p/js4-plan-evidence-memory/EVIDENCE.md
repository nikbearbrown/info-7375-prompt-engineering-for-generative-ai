# The tool evidence matrix

> **Authorship.** Claude drafted this report and wrote every check. Smit decided which checks count as
> independent (last section). Every result cited was produced on 2026-11-28 (US Eastern) by the
> command named next to it; files are under `evidence/` and `runs/live-20261128/`.

## Executive summary

For every fact the agent states about a posting, and that a job seeker would rely on, this table
says which check backs it, what mistake that check catches, and why the check fails in a
different way from whatever produced the fact. Eight checks ran on the live run of 2026-11-28.

The planted error was caught. A copy of Claude's real run summary had its count of new postings
changed from 79 to 99, and the check that recounts from the source flagged it.

Three checks found that the agent itself was wrong:

- The word-matching for sponsorship. Claude's reading put 11 of the 19 sentences it captured as
  not about visas at all ("executive sponsor", "conference sponsorship").
- A posting the agent called "new" had been on the board a month earlier.
- Claude's real summary. After an independent review showed that the first summary check
  recounted only part of the summary from source, the check was rebuilt to recount every number.
  It then failed the real summary: it said 0 postings "cannot be verified", but Linear had 3.
  The first version of the check had passed it, because it read the agent's own memory.

## The matrix

| Claim the agent makes | Produced by | Check that supports it | Failure the check catches | Why it fails differently from the producer | Ran? Result |
|---|---|---|---|---|---|
| **Still live** | the posting is on today's board list (S3) | **single-posting lookup** to the source (`…/jobs/<id>`, `…/postings/<slug>/<id>`) | a posting cached in, or lagging on, the list; a list we parsed wrong | different endpoint, separate request, made after the list was read | **yes**: both kept postings → HTTP 200 (`evidence/live-live-20261128.json`) |
| **Gone** | absent from today's list | single-posting lookup **404** *and* the board list **200** in the same run (rule L1) | a 404 caused by a wrong board name; a board that failed to load | the absence comes from the list; the 404 comes from the posting itself | **yes**: C4 — 36 of 36 gone postings have both (`runs/live-20261128/checks.json`) |
| **New** | not in memory before this run (S3 diff) | compare with an **older saved run** that memory never saw | "new" that only means "new to this memory" | memory's horizon is one earlier day; a saved run from another date is not | **yes, once** (a one-off comparison, output saved in `evidence/new-is-not-new-8274152.txt`): Airbnb 8274152 "Software Engineer, Payments" counted **new** on 11-28, but it was on the board on 10-28 (Job-Search Agent 1's run) and absent on 11-14. See MEMORY.md |
| **Location / remote** | the board's structured field (S6) | the claimed value equals the raw field in the saved response | a value copied from the wrong posting or field | reads the raw file again with separate code | **yes**: 79 of 79 match (`evidence/claims-live-20261128.json`) |
| **Sponsorship stance** (offers / says no / unclear) | word-matching on the sentence (S6) | (a) **quote-in-source**: the quoted sentence occurs in the posting's raw text | a quote stitched from two fields, or invented | reads raw text, not the extractor's output | **yes**: C3 — 45 quotes, all found. In the first replay it caught 2 stitched quotes (FRICTIONAL) |
| | | (b) **Claude reads each quoted sentence** (JUDGMENT, 1 call) | a sentence that uses "sponsor" or "visa" about something else | a model reads context; word-matching does not. It can be wrong in its own way, so it is labeled a judgment | **yes**: 19 sentences. Claude labeled **11 not about visas** ("executive sponsor", "Sponsor a diverse group of talent", conference sponsorship), 5 "requires authorization", 3 "refuses". The word-matching had given a *direction* to 2 of those 11 (one "offers", one "says no"): those are the outright contradictions. The other 9 it had called "mentions it, unclear", which hid that they are not about visas at all (`evidence/sponsorship-live-20261128.json`) |
| **Pay** | money-range pattern in the text (S6) | the claimed numbers occur in the posting's raw text | numbers from another posting, or misparsed | separate normalization of the raw text | **yes**: 43 stated, 0 mismatches (`evidence/claims-live-20261128.json`) |
| **Run summary** ("N new, M gone…") | **Claude** (S9), from code-computed counts only | **recount every number from source** (C1): raw responses, the memory saved *before* the run, the lookups' HTTP statuses in the trace, the board config, and the filter run afresh on the raw postings. No digits allowed in the headline | a model copying a number wrong; a sentence that hides a number; and, since the rebuild, the agent's own counting mistakes | code recounting from source, not the model re-reading its own text, and not the agent's memory | **yes**: **planted** error **CAUGHT**; the real summary **FAILS** on `missing_unverified_total` (0 claimed, 3 recounted) since the rebuild (below) |
| **Memory was updated correctly** | the workers' compare-and-swap writes | C6: accepted versions are consecutive; rejections logged. C5: boards not collected are unchanged | a lost update; a failed board erased | reads the write log and section hashes, not the workers' own reports | **yes**: C6 PASS. C5 had **nothing to compare** on the live run (all boards loaded); exercised in a seeded failure (below) |

## The planted error (the "42 in the trace, 99 in the claim" case)

`python3 src/evidence.py plant --run-id live-20261128` → `evidence/planted-live-20261128.json`

| | new postings |
|---|---|
| trace (sum of S3 events) | **79** |
| recomputed from raw files and earlier memory | **79** |
| Claude's real summary (asked 2026-11-28 22:10 UTC, `claude-sonnet-5-5`) | 79 → correct on this field. (C1 as a whole now fails on another field; see the next section) |
| `summary-PLANTED.json` (labeled PLANTED: the same summary with one number changed) | **99** → check C2 **CAUGHT**: `{"field": "new_total", "claimed": 99, "recomputed": 79}` |

A test also changes each number field by one in turn, and puts a digit in the headline; each one
is caught (`tests/test_checks.py`).

## The failed board (the plan's headline counterexample), exercised

`python3 src/failed_board_demo.py` → `evidence/failed-board-SEEDED.json` (**SEEDED**: a hand-written
503 for Figma, Airbnb replayed from the real 11-28 response, a copy of memory v4 in a temp folder).
Worker GH wrote v5 with Airbnb only. Figma's memory section was **unchanged** (hash equal before
and after), and C5 compared 3 untouched boards: all `same`.

## What the first checks missed, and the rebuilt check caught

**Linear's 3 missing postings were labeled `missing_not_checked` instead of `missing, cannot verify`**
on the live run. The cause: worker LA spent its 20 lookups on Spotify, and the budget test came
before the Ashby rule, though Ashby needs no lookup. The agent's count said "0 unverified", and so did
Claude's summary, which copies the agent's counts.

The **first** version of check C1 also said PASS. It recounted only the new postings from source,
and read "gone", "cannot verify" and "kept" from the agent's own memory after the run. A check that
shares its source with the producer cannot catch the producer's mistake. The independent review
(FRICTIONAL F15) pointed this out. C1 was rebuilt to recount every number from source, and
re-checking the saved run then gave `C1_summary: FAIL` with `missing_unverified_total`: claimed 0,
recounted 3. The run's report now withholds Claude's summary, as PLAN section 5 says a failed check
must.

The agent bug was fixed after the run (test `test_ashby_missing_is_cannot_verify_even_with_no_budget_left`,
mutant M5). The live run's memory keeps the old label, as recorded.

## Which checks Smit counts as independent (Smit's decision, 2026-11-28)

| Check | Independent of what made the claim? |
|---|---|
| single-posting liveness lookup | **yes** |
| summary recount from source | **yes**. Smit decided this when the recount covered only the new-posting counts; it now covers every number (rebuilt after the review). |
| Claude's reading of sponsorship sentences | **no**: counted as a second opinion, not an independent check |
| quote-in-source | **no**: it shares the text normalization code with the extractor |
