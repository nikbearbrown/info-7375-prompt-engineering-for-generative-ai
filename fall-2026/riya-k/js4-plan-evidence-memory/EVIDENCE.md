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

*(filled in after the runs, with the output files)*
