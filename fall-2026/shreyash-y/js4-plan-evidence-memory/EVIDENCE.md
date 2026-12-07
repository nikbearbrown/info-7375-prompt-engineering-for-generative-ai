# EVIDENCE: the tool evidence matrix, and what the checks found when they ran

*Drafted by Claude Code from the code and the saved runs; every number links to a file. The plan's
"gate version" of this matrix (written before any run) is PLAN.md section 9. Section 4 below and PLAN.md
section 13 (v2.1, v2.2) say what changed after the smoke run and after the independent review of
`ee1ce0b`.*

Every claim below is one the agent makes about a kept posting, and that Alex would rely on. The
**producing route** is the code that makes the claim. The **check** is code that reads something
else — the board again, the saved bytes through a different decoder, a notes version file — and
imports nothing from the producing route (`js4/checks.py`, `js4/sourcetext.py`). A model's reading
is never a check here: no language model runs in the agent at all.

## 1. The matrix

| Claim | Producing route | Check (where it runs) | Failure the check catches | Why it fails differently from the producer | What a pass establishes — and what it does not |
|---|---|---|---|---|---|
| **Still listed** | the board's list response today (P2, `jsagent/providers.py`) | P6: GET the posting's own endpoint at report time (`js4/lookup.py`; Greenhouse `/jobs/{id}`, Lever `/postings/{site}/{id}`); P7 reads the answer | closed since the list was read; the notes repeating an old "listed" (WV4); a cached list | a different resource, asked later; neither the list nor the notes | **the board served this posting at that second** — not that the employer is still hiring. Ashby: no endpoint, so "list only". |
| **New** | today's ids minus the notes' ids for that board (P3) | (a) recount: `jsagent/check.py`'s own `raw_ids` on the saved bytes, minus the ids in the notes version file the watcher recorded reading; (b) the board's own date (`first_published`, `createdAt`, `publishedAt`), compared as a time with the previous check | a diff against the wrong version; a newly watched board making everything "new"; an old job reposted | (a) other parsing code and the recorded version, not the watcher's memory of it; (b) the employer's clock, not the agent's | **new to the notes version N** — and, separately, whether the board's date is after the previous check. "Newly posted" is never claimed without (b). |
| **Location / remote** | filter v1.1 rule 3 (`js3/filtering.py`) through JS3's claim builder | (a) every quote found in the posting as `js4/sourcetext.py` decodes it (Python's `html.parser`, not the producer's regex), in the field it names; (b) a quote about pay cannot support a place claim; (c) every sentence of the **whole** posting searched with its own term list (reside, commut-, hybrid, on-site, in-office, based in, relocat-...) for a place that is not Boston | a made-up or altered quote; JS3's false friend 4 (a "US" in a pay sentence read as remote-US); "Remote" with "must live near New York". Until the review fix of 18:10 the last one was missed when both were in one sentence (section 4) | (c) reads every sentence with a term list rule 3 does not use; (b) catches a quote that exists but does not support. v1 compared the same structured fields rule 3 reads (review F10). | **the posting's own words say Boston or nowhere-else** — not where the job really is. No check here has a source outside the posting. |
| **Work authorization / sponsorship** | sentence search for 8 sponsorship terms in the parsed ad, outside the benefits text | (a) a quoted sentence must be in the decoded posting; (b) "not stated" is checked against **every string in the posting's JSON** with a wider list (also citizenship, clearance, eligible to work, E-Verify, green card, OPT/CPT), skipping non-discrimination boilerplate | "not stated" when the sentence sits in a section the producer skips (legal, EEO, lists); a quote not in the posting | (b) reads every field and section; the producer reads parsed sections with a narrow list | **the posting contains these sentences, or none at all** — what a sentence means for Alex is the agent's reading, labeled unverified. |
| **Pay** | JS3's pay sentence (`js3/claims.PAY_RE`) and the producer's number reading | the sentence must be in the decoded posting; every dollar amount re-read from it by separate code; minimum ≤ maximum | a number changed between sentence and claim (99 for 142); a misread "k"; a range assembled from two sentences | separate code re-reads the saved bytes | **the posting states this range in this sentence** — not what Alex would be paid. |
| **The run's counts** (fetched, new, not listed, gone, returned, lookups), the fresh-is-not-true list, and every claim's result and wording | the watchers and `js4/report.py` | P10 `js4/check_report.py` recounts from the raw bytes (`jsagent/check.py`), `lookups.jsonl` and the notes files. It also re-reads, in both `report.json` and `report.md`: the board table, the exit, each claim's result and line, each pay claim's numbers against the check's recomputation, each "still listed" time against its lookup, and the lookup counts and fresh list. | a summary number that differs from the trace: the planted "178 in the trace, 99 in the claim", and a pay number changed in a claim | it reads only saved files, imports nothing from the report's code, and reads the Markdown separately from the JSON (review F5) | **the report says what the saved files say.** Until the review fix of 18:10 it covered only the board table, the exit and the result words (section 4) |

**Which of these checks count as independent is Shreyash's call.** He made it claim by claim, in his
own words, on 2026-12-06 (README.md, "Driver's seat"). He counts the still-listed check as independent
and the other four as partly independent, and says why for each.

## 2. What ran, and what the checks found

All numbers are from `runs/20261130-day1-SEEDED/` (Day 1, SEEDED from the 2026-11-25 bytes) and
`runs/20261130-day2-LIVE/` (Day 2, live, 2026-11-30 22:30–22:31 UTC). Both kept the same five postings
(filter v1.1): four Klaviyo jobs and Linear's Product Engineer.

| Check | Day 1 (SEEDED) | Day 2 (LIVE) | Files |
|---|---|---|---|
| **Still listed** (lookup) | 5 of 5 `not-checked (seeded)`: no lookup can be made as 2026-11-25 (WV6) | **4 verified** (Klaviyo, 200 at 22:30:28Z); 1 `not-checked` (Linear: Ashby, list only). Of the 14 postings that had dropped off their lists, **13 answered 404** (gone) and **1 timed out** after 10 s (stays `not-listed`, one miss) | `*/A/lookups.jsonl`, `*/B/lookups.jsonl`, `*/verified.json` |
| **New** (recount + board date) | 5 of 5 verified new to v0000; "newly posted" not established (no earlier check of these boards) | 5 of 5 verified **already in the notes**; board dates (2026-04-10 to 2026-11-12) are all before the previous check | `verified.json`; E4 in `evidence/day*-edges-and-checks.txt` |
| **Location** | 4 verified; **1 failed: Linear's Product Engineer** — one of its four supporting quotes is the pay sentence "For US-based candidates, the expected cash compensation range for this role is $174,000—$245,000." | the same | `runs/*/B/verified.json` |
| **Sponsorship** | 5 of 5 "not stated" verified across every field of each posting | the same | `verified.json` |
| **Pay** | 5 of 5 verified: Klaviyo $148,000–$222,000 and 3 × $116,000–$174,000; Linear $174,000–$245,000 | the same | `verified.json` |
| **Counts + the planted error** | check-report passed on the real report; the **planted** copies (oscar fetched 178 → 99) **failed**: in the JSON ("the report says 99, the saved files give 178") and in the Markdown ("report.md oscar fetched: 99, report.json says 178") | check-report passed. Planted copies at 18:09: oscar 181 → 99 failed in the JSON and in the Markdown; Klaviyo's pay $148,000 → $99,000 in both copies failed ("says [99000.0, 222000.0], the check recomputed [148000.0, 222000.0]") | `evidence/planted/20261130-day1-SEEDED/check-report-output.txt`, `evidence/planted-day2-check-report-output.txt` |
| **Edge conditions E2–E9** | 16 of 16 hold (8 per watcher) | 16 of 16 hold | `evidence/day1-edges-and-checks.txt`, `evidence/day2-edges-and-checks.txt` |
| **Recheck after the review fixes** (read-only, 18:09) | 16 of 16 edges hold under the stricter E5, E7, E9; no claim result changes; check-report passes | the same | `evidence/recheck-after-review-fixes-2026-11-30.txt` |

**Day 3 (LIVE, 2026-12-06):**
- **The kept postings and their claims:** the same five postings were kept, with the same claim
  results:
  - still listed: 4 verified (the Klaviyo four, 200s at 00:22 UTC on Dec 7), Linear list only;
  - new: 5 verified as already in the notes;
  - location: 4 verified, Linear failed (false friend 4);
  - sponsorship and pay: 5 of 5 verified.
- **Lookups:** 19 in all. A made 12 (8 answered 404, 4 answered 200) and B made 7 (all 404).
- **Fresh is not true:** 15 more 404s. 14 of them the notes had as `listed`, and one as `not-listed`.
- **Checks:** check-report passed, and 16 of 16 edges hold (`evidence/day3-edges-and-checks.txt`).

**A second reader, a day later.** On 2026-12-01 Shreyash asked two of these endpoints himself, with
`curl` (`evidence/commands-run-by-shreyash-2026-11-30.txt`, runs 11 and 15):
- **Head of Sales, ANZ** (gone on Day 2) answered `404`.
- **The kept Klaviyo Senior Software Engineer - Growth** answered with its title and "$148,000 — $222,000".

Both agree with the Day 2 report. The requests went to the same source, the board, so they share
its failures. But the reader and the time are not the agent's.

**The check that found something the producer did not.** The Linear Product Engineer passes every
filter rule, and the producer's location claim says "Alex can do this job from Boston without
moving" — resting on "North America", "Remote" and the pay sentence. JS3 recorded this as false
friend 4 and left it in code. The location check fails the claim, so the report states it as
NOT VERIFIED. The two structured quotes ("Remote", "North America") are consistent with Boston, so
the claim may well be true; the point is that the evidence offered for it is not.

## 3. The planted error, exactly

`python3 -m js4 plant runs/20261130-day1-SEEDED` copied the real report twice and changed one number:
oscar's `fetched`, which the trace records as 178 (`runs/20261130-day1-SEEDED/A/collect/20261130-day1-SEEDED-A/trace.jsonl`,
the `board` line for oscar), to 99 — once in `report.json` only, once in `report.md` only
(`evidence/planted/20261130-day1-SEEDED/`, labeled PLANTED). Commands and output:

```text
$ python3 -m js4 check-report runs/20261130-day1-SEEDED
check-report passed: 0 findings                                                         (exit 0)
$ ... --report-json .../report-json-planted.json --report-md .../report-json-planted.md
FAILED CHECK: 2 findings
  report.json oscar fetched: the report says 99, the saved files give 178
  report.md oscar fetched: 178, report.json says 99                                     (exit 1)
$ ... --report-json .../report-md-planted.json --report-md .../report-md-planted.md
FAILED CHECK: 1 findings
  report.md oscar fetched: 99, report.json says 178                                     (exit 1)
```

## 4. Changed after the first smoke run (before any real run)

The first end-to-end run, on a scratch copy outside the repo (`evidence/smoke-run-1/`), showed three
checks were wrong in ways the matrix's own logic forbids: a check must fail on a real problem, not on
noise. Each change was made before the real Day 1, and the first run's output is kept.

1. **Sponsorship:** 4 of 5 "not stated" claims failed on EEO text ("We do not discriminate on the
   basis of race, ethnicity, citizenship, ..."). Non-discrimination text is now skipped; every other
   sentence is still read with the wider list. Test: `test_non_discrimination_text_is_not_...`.
2. **Location:** "This role is open to candidates based in North America" was read as a restriction.
   North America now counts as including Boston; a sentence about how work is done that names no
   place is reported for a person to read (`not-checked`) instead of failing the claim. The pay-quote
   rule (false friend 4) was **added** at the same time.
3. **The instruction-text flag** fired on a real sentence, "You are an AI-native technical leader
   who stays hands-on ..." (Klaviyo). The pattern now needs "you are an AI assistant/agent/model...".

Two more fixes came later, each test-first: the "new" wording for postings already in the notes
(after Day 2; `evidence/new-wording-test-before-fix.txt`), and comparing board dates as times rather
than text (`evidence/clock-test-before-fix.txt`). Neither changed a Day 1 or Day 2 result.

**After the independent review of `ee1ce0b`** (a Claude Code helper agent grading as a strict TA,
17:41–18:02 EST; its report is `evidence/ta-review-2026-11-30.md`). Two of its findings were about this
matrix:
- **The location check excused a restriction elsewhere if the same sentence said "remote" or "US".**
  "This is a remote role, but you must reside within commuting distance of NYC" came back verified.
  Fixed: a restriction that names a place other than Boston fails the claim.
- **check-report covered less than this file claimed:** only the board table, the exit and the result
  words. A pay claim changed to $99,000 in both copies, a lookup count of 99, and a shortened or altered
  fresh-is-not-true list all passed. Fixed, and the planted pay copy above is now caught.

The tests were written first: 12 of the 14 failed (`evidence/review-fix-tests-before-fixes-2026-11-30.txt`)
and all pass now. Re-checked read-only, Day 1 and Day 2 give the same claim results under the fixed
checks (`evidence/recheck-after-review-fixes-2026-11-30.txt`).

## 5. Where the checks and the producers still share a failure

- **The same source.** The list and the lookup are both the employer's board. A board that keeps
  serving a filled job fools both; nothing here can see it.
- **The same bytes.** `sourcetext.py` and the producer decode the same saved file. A sentence the
  employer published misleadingly is "found" by both.
- **The same author.** Claude Code wrote the producers, the checks and most of the tests. The checks
  import nothing from the producers, but a misunderstanding shared by their author can sit in both.
  The one reader who is not Claude Code is Shreyash (README, sign-off).
- **Code reading text.** The location and sponsorship checks are term lists. They find sentences;
  they do not understand them, which is why the report quotes sponsorship sentences instead of
  interpreting them.

## 6. Wrong versions the tests catch

| | Wrong version | Caught by |
|---|---|---|
| WV1 | a store that retries blindly at the fresh version (last-writer-wins) | `tests/test_js4_store.py` `test_T2_...` (it loses an update), and on real data by premortem T2, where E9 halted the run (WATCHERS.md) |
| WV2 | a watcher that marks a failed board's postings gone | `tests/test_js4_pipeline.py` `test_WV2_...` |
| WV3 | a report number copied wrong, in JSON or Markdown | the planted error above; `test_predictions_4_and_7_WV3_...` |
| WV4 | "still listed" confirmed by the notes themselves | `tests/test_js4_checks.py` `test_WV4_...` |
| WV5 | posting text that changes what the agent does | the injection test (WATCHERS.md section 4); `test_text_in_a_posting_is_stored_as_data...` |
| WV6 | a SEEDED run that looks things up or stamps facts with the replay time | `test_WV6_...`, `test_prediction_5_...`, and E9 on every SEEDED write |
