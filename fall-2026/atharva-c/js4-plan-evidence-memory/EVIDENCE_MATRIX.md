# EVIDENCE_MATRIX.md — tool evidence matrix (Chapter 11)

*Drafted by Claude (Opus 5.5) on 2026-11-30 from the code and run outputs. I (Atharva) review it and rewrite it in my own words before signing.*

**Generator vs check.** `agent/claims.py` makes the claims from `postings.jsonl`, `diff.json`, `liveness.jsonl` and the notes. `agent/verify.py` checks them by going back to the **raw response files**, the **previous run's raw files**, and the **HTTP status codes** of separate requests. It never reads `postings.jsonl`, `diff.json` or the claim-making code. A check that re-runs the generator's own reading is not a check, and the table says so where that is the case.

## Every claim the agent makes that I would rely on

| # | Claim | Check that supports it | Failure the check catches | Why it fails differently from what made the claim | Where it falls short |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Still live** (`live`) | A separate GET to the posting's own API page (`/v1/boards/{b}/jobs/{id}`, `/v0/postings/{b}/{id}`). `live` needs HTTP 200 **and** the body's id equal to the requested id; `gone` needs 404; anything else is `unknown`, never `gone` (`agent/liveness.py`, `verify.check_live`) | memory or the board list saying a posting exists when it does not ("fresh is not true"); "listed" claimed as "live" with no request made | It is a different request to a different endpoint, made later, and answered by the posting's own record, not by our memory or by parsing the list | A 200 from the API does not prove the application form is open. Only 20 of the 38 relevant postings were checked (budget) |
| 2 | **Listed today** | uid is among the ids read straight from this run's last 2xx raw body (`verify.raw_boards`) | parser or diff dropping or inventing a posting | Reads the raw bytes, not `postings.jsonl` | Both sides read the same bytes, so a wrong server response is not caught |
| 3 | **New** (per posting and the `new` count) | Set difference of ids: this run's raw files minus the previous run's raw files (the folder named in the memory version S1 read). It does not use memory's postings map | memory lost or overwritten, so old postings look new (the JS3 loop's own counter would have said 400 new on Day 2) | Recomputed from two sets of raw files, not from the memory store that S4 used | Assumes the previous memory version came from one run. With 2+ earlier runs, `relisted` cannot be recounted, and a nonzero claim fails on purpose |
| 4 | **Counts** in the summary (listed per board, total, not listed, unobserved, liveness live/gone/unknown) | `len(jobs)` from raw bodies; id sets as in #3; HTTP codes in `liveness.jsonl` (`verify.recount`) | a number in the summary that differs from the trace ("218 in the trace, 99 in the claim") | Counted from raw data with separate code, not copied from `diff.json` or `report.json` | Same raw bytes as the generator |
| 5 | **Location** | Equal to the location field read straight from the raw JSON (`location.name` / `categories.location`) | a summary that rewrites or infers a location (e.g. "US" from a company HQ) | Direct lookup in the source, no interpretation | Multi-location strings are compared whole |
| 6 | **Remote** | `true` iff the raw location field contains "remote" | calling an on-site role remote | Lookup in the source field | Remote stated only in the body text is not seen; hybrid is not modeled |
| 7 | **Work authorization / sponsorship** | The quote must be a **verbatim substring** of the raw text and mention sponsor/visa/authorization. A claim of `not stated` **fails** if the raw text mentions any of those words (`verify.check_sponsorship`) | an invented or altered quote; "not stated" when the posting does say something | Substring lookup against the source instead of a re-reading | **It does not check the reading.** `out/gap-sponsorship-misreading.txt`: a flipped claim ("mentions sponsorship") with the real quote "visa sponsorship is not available" **passes**. Only reading it myself catches that |
| 8 | **Pay** | Quote must be a verbatim substring of the raw text, and the two numbers parsed from the quote by a **separate parser** (`verify._quote_nums`) must equal the claim. A claim of "none" fails if the raw text has a `$` range | changed numbers; an invented quote; "not stated" when a range exists | Separate parser on the source quote, plus a substring lookup | "First $ range in the text" may not be the right one (location tiers, base vs total). Not checked |
| 9 | **Worker A keeps it** (shortlist) | Not a fact. It is a judgment. Compared only against my 90 hand labels (`out/independence.txt`) | — | Worker B is **not** a check on A: all 4 of A's errors on my labels are also B errors | Judgment quality is JS3's measurement, not re-done here |
| 10 | **Summary status "verified"** | S8→S9 edge check: one verdict row per claim, and status `verified` iff every row passes (`edges.check_verdict`) | publishing a summary with a failed claim | A structural check on S8's output | — |

## Checks that ran (all outputs committed)

| Check | Run | Result |
| :--- | :--- | :--- |
| All of the above on Day 1 (seeded) | `out/seeded-20261130-044216Z-of-run-20261123-185425Z/verify.json` | 116 claims, 116 pass |
| All of the above on Day 2 (live) | `out/run-20261130-044309Z/verify.json` | 123 claims, 123 pass |
| Liveness (#1), live | `out/run-20261130-044309Z/liveness.jsonl` | 20 GETs: 15 × 200 live, 5 × 404 gone, 0 unknown |
| **Planted:** `count:new` 22 → 99 | `…/planted-count_new/` | caught: `claim 99, re-derived 22` → WITHHELD |
| **Planted:** `count:listed:affirm` 218 → 99; the trace's `ok` event logs `"jobs": 218` | `…/planted-count_listed_affirm/` | caught: `claim 99, re-derived 218` → WITHHELD |
| **Planted:** pay min 130,000 → 199,000 (`affirm:8017340003`) | `…/planted-affirm_8017340003_pay/` | caught: numbers differ from the quote |
| **Planted:** `live` → `gone` on a posting that returned 200 | `…/planted-affirm_8017340003_live/` | caught: `HTTP 200 does not support 'gone'` |
| **Planted:** sponsorship `not stated` → `mentions sponsorship` (no quote) | `…/planted-affirm_8017340003_sponsorship/` | caught: no verbatim quote |
| **Gap demo:** sponsorship reading flipped, real quote kept | `out/gap-sponsorship-misreading.txt` | **passes**: the check cannot see it |
| Claude-written counts checked like any claim | `out/run-20261130-044309Z/claude/` | **did not run:** `claude -p` failed to authenticate; the 1-call budget is spent, so it was skipped, not retried |

Commands: `python3 -m agent.verify out/run-20261130-044309Z` (re-checks), and the same command with `--plant 'count:new=99'` (and the others above). A planted run writes only to `planted-*/` and never touches memory.
