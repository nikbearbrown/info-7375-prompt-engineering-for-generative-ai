# FRICTIONAL — Job-Search Agent 4: The Plan, the Evidence, and the Memory

Dated entries, written as the work happened. Times are local (America/New_York).

Each entry says what I tried, what happened, what I accepted, changed, or rejected from Claude, and the commit, prompt, or test it traces to. This log summarizes my Claude Code sessions. It does not paste transcripts: those stay on my machine, as the brief's privacy rules require.

## 2026-11-30 — Read the brief, set up the folder
- **What I did:** pasted the JS4 brief and its privacy section into Claude Code, and asked for its reading of the assignment.
- **Where JS3 ended:** submitted 2026-11-25 as branch `atharva-h/js3-filter-tool-score`, commit `6c2dde8`, in `fall-2026/atharva-h/js3-filter-tool-score/`. Filter v1.2 keeps 9 of 4,240 postings (held-out precision and recall 2/2). My reject audit found 10/10 wrong keeps under v1.0. JS3 also has the claims checker and the read-only MCP server.
- **What Claude created:**
  - the local branch `js4-plan-evidence-memory`, cut from `6c2dde8`
  - this folder, `js4-plan-evidence-memory/`
  - this log
  - a `PLAN.md` with only the section headings the brief asks for
  - a `.gitignore` copied from JS3
- **Nothing built yet:** no plan content, no code, no runs.
- **Due:** Tuesday 2026-12-01, 11:59 pm ET.
- **Still to decide:** the PLAN.md interview answers. Claude gave the questions as one list.

## 2026-11-30 — PLAN.md interview and draft
- **The interview.** Claude gave all 25 PLAN.md questions as one list, with a recommendation for each. I answered all 25 in my own words, more specifically than the recommendations in several places:
  - **Dates:** separate baseline dates per board (11-20 for 12 boards, 11-25 for Axios and FanDuel), not one "day 1".
  - **Network:** the `claude -p` step makes its own network connection, so not all network use is limited to the board hosts.
  - **Budgets:** separate limits for collection and claims, with no whole-run cap claimed.
  - **Pay:** never inferred or converted.
  - **"Present in today's response"** instead of "still live".
  - **Memory writes:** a file lock and atomic replacement for the stale-write check.
  - I said to use the recommended answer wherever one of mine didn't make sense.
- **What Claude checked before writing the plan:**
  - the board counts: 14 boards, 9 on Greenhouse, so 23 requests before retries
  - the 2-second retry, which matches JS2
  - **the board-list trap I had found:** reusing JS3's 12-board `state/seen.json` with the 14-board config is refused. Claude re-ran this in a scratch copy, outside the repo: exit `error`, 0 requests, "not approved: change the board list". The plan discloses it as found before the review.
- **One answer replaced:** my #24 said "SQLite, carrying forward JS3". JS3 never used SQLite, and my #18 already asks for a file lock and atomic file replacement. Per my instruction, the plan uses the recommended standard-library JSON files, and the version history says so.
- **`PLAN.md` v1.0 (draft)** was written by Claude from my answers. It is not committed yet.
- **The review:** a fresh Claude reviewer was started. It has only `PLAN.md` and the JS3 code, read-only, and none of this conversation. I'll verify its criticisms myself before accepting any.

## 2026-11-30 — The review, my decisions, PLAN v1.1
- **The reviewer's report:** 10 findings and 3 minor points. It is saved verbatim in `review/2026-11-30_claude_review_of_PLAN_v1.0.md`.
- **What Claude re-ran in my session before I decided:**
  - #1, the policy root: confirmed, and worse than reported. With JS3's root, a JS4 run could write into JS3's `runs/`.
  - #2: 562 score-only rejects, confirmed.
  - #3: 49 of 2,581 quotes aren't literal substrings of the raw JSON; all 2,581 are found in the parsed text.
  - #5: `loop.run` writes both state and its own `report.md`, confirmed.
  - **Not re-checked:** #4 and #6–10. The review file says so.
- **One false line Claude caught in its own draft of the review file:** it said #4 and #6–10 had been "checked against the code lines cited, by reading only". That wasn't done, and Claude corrected it to "not independently checked yet" before I saw the file.
- **My decisions:**
  - **Accepted as proposed:** #1–4, #9, and #10.
  - **Accepted the problem but revised the fix:** #5–8.
    - **#5:** separate collection from JS3's `loop.run`, with a static preflight plus a runtime write audit, because a preflight can't inspect a future trace.
    - **#6:** E8 covers committed writes plus logged rejections. The demonstration must show the merge. A real unsafe merge may stay rejected.
    - **#7:** 23 baseline files, not 18, frozen from commit `6c2dde8`.
    - **#8:** reuse a claim only on an exact prompt match. New records store hashes. The timeout is the remaining stage time.
  - **#9:** S6 is optional.
  - **The counterexample I chose: #10.** I set the suspect rule before running: 0 postings from a non-empty baseline, or a drop over 80% with a baseline of at least 20. Such a snapshot is suspect and `incomplete`, with no absence claims.
  - **The minor points:** accepted, each with a test.
- **The baseline, frozen (Claude ran this; I had given the 23-file count):**
  - **What's in it:** 23 compressed raw files from commit `6c2dde8`, 14 job responses and 9 Greenhouse identity responses.
  - **How they were checked:** all 23 matched three ways. The JS3 working copy equals the committed blob, each size equals the `stored_bytes` JS3's own trace recorded at collection time, and each decompressed size equals the trace's `bytes`.
  - **Where they are:** copied byte for byte into `baseline/`, with each run's `run.json` and `trace.jsonl`, and listed in `config/baseline_manifest.json`.
- **`PLAN.md` v1.1:**
  - **The review table:** each finding's status (re-checked fact, reviewer-verified, or argument), my decision, the change, and the test still to run. No fix is called verified until its test passes.
  - **The board-list trap** stays in its own section, as found before the review.
  - **Reopened decision:** the permission root.
- **`plan.json`:** the step table in machine form. A sync test comes with the code.
- **`config/boards.json`:** the 14 boards, copied from JS3's two config files.

## 2026-11-30 — Build (no live run yet)
- **What I asked for:** build the code and the tests PLAN v1.1 names.
- **What Claude built:**
  - **Copied from JS3 commit `6c2dde8`, each with a one-line note:** `adapters.py`, `text.py`, `tools.py` (only the User-Agent changed), `policy.py`, `loop.py`, and `filter.py` (v1.2, frozen). The JS3 saved claims are copied into `baseline/js3_claims/`. Because each module finds its own folder, the policy root is now this folder.
  - **New modules:**
    - `preflight.py` (S0, six checks)
    - `snapshot.py` (S1, S3: the manifest check, an independent count and schema reading, the identity audit)
    - `collect.py` (S2, using JS3's `Run.fetch_board` but never `loop.run`)
    - `diff.py` (S4, the suspect rule)
    - `claims_step.py` (S6: the JS3 prompt template, exact-prompt reuse, the caps, the schema check)
    - `checks.py` (C1–C4, E5, and the pay, location, and sponsorship claims)
    - `store.py` (a lock, a version check, and atomic replace)
    - `memory.py` (provenance, and the two workers with a scheduled interleaving)
    - `tracing.py`
    - `agent.py` (S0–S10, the report, and S10's write audit)
- **What the code found in the plan:**
  - **The plan's own inconsistency:** on its first run, the preflight refused the committed plan: "S1 needs write:runs but is not given it". S1 produces the baseline snapshot, which belongs in the run folder as evidence, but v1.1 gives S1 only `read` and `write:state`. **Claude proposed v1.2 (give S1 `write:runs`); it waits for my decision.** Until then, every real run is refused at E0, which is the preflight working as intended.
  - **The filter's recorded evidence isn't always a quote:** in an offline smoke run in a scratch copy, C3 failed on two FanDuel "Product Analyst" postings. Filter v1.2 records a bare "analyst" title signal as the label "analyst", not as the title's own text. The filter is frozen, so C3 now checks that one signal as FILTER.md defines the match (whole word, case-insensitive), and says so.
- **Tests: 28** in `tests/test_review.py`. T1–T10, Ta–Tc, a concurrent-writers store test, the planted 42-vs-99 error (constructed), and three injection tests. In a scratch copy with the proposed v1.2 change applied, all 28 pass. In this folder, the end-to-end ones fail until v1.2 is adopted, because preflight refuses.
- **What the tests found in Claude's own code:**
  - **T7, the manifest-tamper test,** found a real bug. A changed baseline file was flagged, but then parsed anyway, and the parse crashed (`BadGzipFile`) before E1 could report. It is fixed: a board whose files fail E1 is never parsed.
  - **Two mistakes in the tests themselves:** T1 checked a folder name, and T8's fake clock never ran out of time. Both were fixed.

## 2026-11-30 — v1.2, the live run, the demonstrations, the write-ups
- **What I decided:** "Yes, v1.2 and run".
- **`PLAN.md` v1.2:** S1 gets `write:runs`, logged under "Reopened decisions" as found by the preflight before any run. It was committed (`19634c5`) before the run. With it, the preflight passes and all 28 tests pass in this folder.
- **The live run** (`runs/2026-11-30T144719Z_day2`), exit `finished`:
  - **Collection:** 23 requests in 15 s, all 14 boards ok, none suspect.
  - **Against the frozen baseline:** 244 new postings, and 265 absent from today's response.
  - **Claims:** 1 live `claude -p` call, for a Stripe posting that is new on the kept list. 8 claims were reused on an exact prompt match.
  - **Checks:** C1 14/14, C2 14/14, C3 95/95, C4 pass. The write audit passed (54 writes).
  - **The two workers:** the scheduled lost-update case happened for real. W-AL's stale write was rejected on both files, then re-read, merged, and committed. Memory is at revision 3, notes at revision 2.
- **Fresh is not true, on a posting I had judged:** Zoox's part-time student worker, my JS3 audit's wrong keep #34, is absent from today's response. Memory says so, with its last-seen date of 2026-11-20.
- **What reading the report found that no check did:**
  - The pay extractor reported "$0" (from "as low as $0 per paycheck") and "$100" (a stipend).
  - "company-sponsored social events" was flagged as a sponsorship mention.
  - The one live claim labeled "100% Telecommuting permitted." as *supported* for "from the US".
  - C3 passed all of them, because the text exists. `EVIDENCE.md` lists them under "What passed but is wrong". They are not fixed in code.
- **The demonstrations** (`runs/2026-11-30T144913Z_demos`, all labeled):
  - the constructed 42-vs-99 error, which C4 fails
  - the constructed empty Anthropic response, marked suspect with no absences
  - the synthetic injection, which leaves the verdict unchanged
  - **the real-corpus injection search:** 30 hits for the wide pattern, all ordinary job text ("As an AI Solutions Architect…"), and **0** instruction-like hits
- **Drafts, by Claude:** `EVIDENCE.md`, `MEMORY.md`, `review/tests.md`, `README.md`, `SOURCES.md`, and `SIGNOFF.md` (signature blank). **Waiting for my review.**

## 2026-11-30 — Why weren't these there from the start? PLAN v1.3, the re-check, day 3
- **What I asked:** after Claude said the work met the brief but listed two optional quality improvements (the pay and sponsorship false friends, and keeping every memory version), I asked why we hadn't done them from the beginning.
- **Claude's answer:** both were its gaps.
  - **Pay:** it had implemented my pay rule (#14) as "any dollar amount", which is too loose.
  - **Memory versions:** it had not flagged that "the state file's versions" could mean keeping each version's content.
  - **The review re-checks:** it should have asked me to run them myself at the time.
- **What I decided:** "yes do both now".
- **A third problem, found while preparing the second run:** memory marked a posting absent only if it was in the frozen baseline. A posting first seen on day 2 and gone on day 3 would stay "present" forever, which is the "fresh is not true" failure itself. It couldn't show on day 2.
- **`PLAN.md` v1.3** (commit `b608bfc`, before the code): the three reopened decisions are dated and explained, and the day-2 results stand as recorded.
- **What changed in code** (commit `c76f83e`):
  - pay needs a pay word on its line or the line before
  - "sponsor" needs a visa or work-authorization word
  - absence is decided against memory
  - each revision's content is kept in `state/history/`
  - new check **C5** recomputes "since the last run" from the two raw files
- **Tests: 34, all passing** (6 new).
- **A gap the tests found, recorded and not fixed:** the frozen R4 doesn't read "do not sponsor" as a refusal. In day 2's corpus, 12 of 59 refusal-like postings get past R4. The filter is frozen for JS4.
- **The re-check of day 2's saved data** (`runs/2026-11-30T154809Z_recheck_v1.3`): all four "$0" amounts, the "$100" stipend, and "social events" are gone, and every real salary is kept.
- **Day 3, live** (`runs/2026-11-30T154818Z_day3`, about an hour after day 2), `finished`:
  - **Since day 2:** C5 14/14, with 5 newly absent and 6 newly present.
  - **The memory bug fix, on a real posting:** one of the absent postings, Stripe 8404129 "Customer Success Advisor", was first seen on day 2. v1.2 would have kept it present.
  - **History:** memory revisions 4–5 and notes 3–4 are kept in `state/history/`.
- **Not yet done by me:** running the tests and the preflight myself, reviewing the drafts, and signing.

## 2026-11-30 — I ran the tests and the preflight myself
- **My first run,** at `8cb30bf`, in my own terminal: `python3 -m unittest discover -s tests` passed all 34 tests. It also printed several `ResourceWarning: unclosed file` lines.
- **What Claude said and did:** the warnings came from its own test code opening files without closing them. It fixed them (commit `05bee18`), changing only how the tests read files, not what they check, and confirmed the suite still passes with those warnings turned into errors.
- **My second run,** at `05bee18`: 34 tests, `OK`, no warnings. Then `python3 preflight.py` printed `preflight: ok` (order S0–S10; 14 boards need 23 requests).
- **What this means for the review:** the fix for each review criticism I accepted is now checked by a test I ran myself (`review/tests.md`).

## 2026-11-30 — Reviewed, signed, precheck, zip
- **What I did:** reviewed `EVIDENCE.md`, `MEMORY.md`, `README.md`, `SOURCES.md`, and `SIGNOFF.md`, marked them reviewed, and signed `SIGNOFF.md` ("Atharva Hambir, 30 Nov 2026").
- **What Claude fixed in `SOURCES.md`:** a module listed twice, and the "Pending" review row, which now says I reviewed and signed.
- **Precheck (run with AI help):**
  - 34 tests pass, and `preflight.py` prints ok
  - no `.DS_Store`, caches, lock, or temp files are tracked
  - no email address or home path anywhere in the folder
  - no file over 4 MB
  - every JS4 commit touches only `fall-2026/atharva-h/js4-plan-evidence-memory/`
- **The zip:** built from the committed files only (`git archive`) as `Hambir_Atharva_INFO7375_JS4.zip`.
- **Not pushed:** pushing waits for my separate "yes, push".
