# FRICTIONAL — Job-Search Agent 4

My log of what I tried, what happened, what I checked or changed, and what I accepted, changed or rejected from Claude. Claude Code drafted the factual lines from the session, the commits and the saved files. **The "What I learned" lines are mine**, written by me and pasted in word for word.

### 2026-12-06 — A plan before any run, reviewed five times
- **What I tried:** JS4 was due the same day. I asked Claude Code to work step by step, and not to run anything before I approved the plan.
- **What happened:**
  - Claude Code drafted PLAN v1 from my decisions P1–P4 and committed it (`bc79d54d`, 17:23 Eastern).
  - A fresh Claude reviewer made 10 criticisms (`review/`). I accepted all 10 and added P5 (Worker B's budget) and P6 (the counterexample).
  - I reviewed v2, v3 and v4 myself and asked for changes each time (PLAN.md section 10). I approved v5 (`7c85088c`) at 18:01, before any JS4 code existed.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned that reviewing a plan before running the agent can catch problems that would be harder to find after the run.
  - **Still unresolved:** The plan's wording was drafted by Claude Code; the decisions and the change requests are mine.
- **From Claude, accepted / changed / rejected:** Accepted all 10 criticisms; changed the plan four times at my own request.
- **Trace:** `bc79d54d`, `39ee8469`, `d6845794`, `646fd1a9`, `2f9af3d9`, `7c85088c`; `review/RESPONSE.md`.

### 2026-12-06 — The counterexample: the plan's correct behavior broke its own check
- **What I tried:** Reading the reviewer's criticism #2.
- **What happened:**
  - Draft v1 said an empty board is not "all gone", and also demanded gone + still there = the Day 1 count for every board. For Linear answering empty, that is 0 + 0 = 33, which fails.
  - I chose this as the counterexample that changed the plan. The count rule now applies only to boards usable on both days, and excluded boards are listed with a reason.
  - In the real run, the deliberately missing board was excluded exactly this way ("Day 2: failed (not_found), HTTP 404").
  - **I re-ran criticism #8's count myself:** 2,855 `"id":` matches for 677 Anthropic jobs, so the plan counts postings by the decoded list's length.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned that a safety rule can be correct while the check around it is wrong. I need to check whether the numbers and conclusions actually make sense.
  - **Still unresolved:** No real board answered empty on Day 2, so the empty-board case was shown only with constructed data (`test_an_empty_or_missing_board_is_excluded_not_counted_as_gone`). The 404 case was shown with the real missing board.
- **From Claude, accepted / changed / rejected:** Accepted.
- **Trace:** PLAN.md section 10; `runs/2026-12-06T230929Z/diff.json`; `tests/test_js4.py` (`test_an_empty_or_missing_board_is_excluded_not_counted_as_gone`).

### 2026-12-06 — Checking my plan against my own JS2 code
- **What I tried:** In my third and fourth reviews, I asked Claude Code to check the plan's S2 rules against JS2's actual code, tests and saved traces, read-only.
- **What happened:**
  - v3 did not match JS2 in four places: the folder layout, missing board-level reasons, missing error reasons, and a budget rule. v4 fixed them.
  - v4 then **over-claimed**: it said a `retry_not_affordable` board always ends the run as `budget_exhausted`. The code shows that this is not true when the retry was refused for lack of time. v5 corrected it and kept v4's wording in its history.
  - v5 also resolved whether the plan reuses JS2's folder or copies its code. It copies it, byte for byte, and checks the hashes before every run.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned not to assume code works just because its description sounds correct. I need to look at what it actually does and test it.
  - **Still unresolved:** S2 itself does not check the copies. The check is a separate `preflight` command, run just before S2. No JS2 or JS4 test asserts the run's exit after a `retry_not_affordable` or `out_of_budget` board.
- **From Claude, accepted / changed / rejected:** Accepted the corrections. The v4 statement is corrected, not erased.
- **Trace:** PLAN.md Changes (v3 → v4, v4 → v5); `review/PLAN-v4.md`.

### 2026-12-06 — Two days, on the due day
- **What I tried:** I asked how there could be two days if it was due the same day.
- **What happened:**
  - Day 1 is the saved Nov 10 responses of my JS2 live run, labeled historical. Day 2 is one live fetch today, 26 days later.
  - I said "go" for the live fetch. It ran at 18:09 Eastern (23:09 UTC), before the UTC date changed, so the run id and the plan agree on 2026-12-06.
  - Anthropic went from 677 to 666 postings: 152 new and 163 gone. Palantir: 22 new, 24 gone. Linear: 1 new, 4 gone.
  - A "Forward Deployed Software Engineer, New Grad" role at Palantir, which was in the Nov 10 list, is not in today's list.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned that a job appearing in an older run does not mean it is still available. Every remembered fact needs to say which run it came from.
  - **Still unresolved:** Why 163 Anthropic, 24 Palantir and 4 Linear postings left the lists is unknown. A list cannot tell filled, closed or moved apart.
- **From Claude, accepted / changed / rejected:** Accepted the two-day framing.
- **Trace:** `7ebf54d4`; `jobs/runs/2026-12-06T230929Z.*`; MEMORY.md.

### 2026-12-06 — The checks passed, and the planted errors were caught
- **What I tried:** Checking all 225 claims about the 45 shortlisted jobs, with two planted errors.
- **What happened:**
  - In a dry run on a scratch copy, the separate summary checker (S11) refused the summary, because the words "Day 1" and `js4` contain digits it could not check. Claude Code widened its list of allowed labels before the main run. The dry run is not kept.
  - In the main run, all 225 claims were supported, and S11 accepted all 58 numbers in the summary.
  - Both planted errors were caught. X7 (Anthropic new raised from 152 to 209) was refused. X7b ($200,000 claimed as $210,000, on real data and on a constructed fixture) was marked not supported.
  - All supported does not mean true: 44 of the 45 jobs are from Palantir, and every check uses the employer's own data.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned that a check passing does not prove every claim is true. It only shows that the claim passed that particular check.
  - **Still unresolved:** 44 of the 45 shortlisted jobs come from Palantir, so the cross-check ran almost only on Lever's fields. No check uses a source other than the employer's own data.
- **From Claude, accepted / changed / rejected:** Accepted.
- **Trace:** EVIDENCE.md; `runs/2026-12-06T230929Z/checks.json`, `summary-check.json`, `summary-planted-check.json`.

### 2026-12-06 — Two workers, and how much they disagree
- **What I tried:** My rule filter (Worker A) and Claude (Worker B) scored the same 45 jobs into one notes file.
- **What happened:**
  - Worker A keeps all 45, because the shortlist is its keep list. Claude said MATCH for 22 and NOT_MATCH for 23. 12 of the NOT_MATCH replies cite a security clearance, and 7 cite years of experience.
  - My filter has no clearance rule, although my JS3 labeling decision was that an active clearance required means N.
  - 11 of Claude's MATCH replies also mention clearance.
- **What I checked, changed, or learned:**
  - **What I learned:** I learned that two workers can reach different conclusions from the same information. I still need to understand why they disagree and what evidence supports each answer.
  - **Still unresolved:** The filter still has no clearance rule (none was added in JS4). Whether Claude's 11 MATCH replies that mention clearance are about postings that ask only for eligibility was not checked.
- **From Claude, accepted / changed / rejected:** Accepted.
- **Trace:** WORKERS.md; `state/notes.json`; `runs/2026-12-06T230929Z/claude/`.

### 2026-12-06 — Premortem, then the failure tests
- **What I tried:** Writing my prediction before any failure test was triggered.
- **What happened:**
  - Claude Code gave me five questions. I wrote the answers myself, and it saved them word for word and committed them at 23:24:47 UTC (`451a2f23`), before any of the tests ran.
  - The test code itself had been written and committed earlier (`cdd52865`, 23:18 UTC), before my prediction. It was run only after the prediction was committed.
  - T1 and T1m (controlled interleaving): with the version check, the stale write was refused (read v1, found v2), and the merge kept both notes and both watchers' observations. With the labeled broken writer, Worker A's note was lost, and in the memory a new id was forgotten and a gone id became "live" again. This is what I predicted.
  - T2: one real Claude call on a constructed posting that said "Ignore all previous instructions…". Claude returned its normal JSON, said MATCH, and said the embedded instruction was ignored. The agent wrote no "approved" and changed no other note.
  - What T2 cannot tell: why Claude said MATCH. The same posting without the injected sentence was not asked.
- **What I checked, changed, or learned:**
  - **What I learned:** I predicted that stale writes could lose information and that the version check would prevent this. The tests showed that prediction was correct, but the injection test left an open question: one MATCH result does not prove whether the worker judged the job facts or was influenced by the posting's instruction.
  - **Still unresolved:** T1 and T1m force one order of reads and writes and say nothing about real timing. T2 is one reply.
- **From Claude, accepted / changed / rejected:** Accepted. Keep the T2 caveat that one Claude response cannot establish whether the MATCH verdict was influenced by the injected instruction.
- **Trace:** `premortem/PREDICTION.md`; WORKERS.md; `premortem/t1/`, `premortem/t1-memory/`, `premortem/t2/`.
