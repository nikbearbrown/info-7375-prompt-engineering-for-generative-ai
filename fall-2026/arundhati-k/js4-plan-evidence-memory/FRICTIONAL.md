# FRICTIONAL — Job-Search Agent 4 (honest log)

Entries are dated, written on the day, in my own words. Claude Code wrote only these prompts.
For each entry: what I tried · what happened · what I changed · pointer (file + commit).

> **Authorship note:** The decisions, judgments, and predictions in this section are mine. I used ChatGPT to help organize and revise some of the wording. See `SOURCES.md` for the AI assistance disclosure.

*Entries below typed by me in chat on 2026-11-30 and copied here unedited.*

## 2026-11-30

### Early planning commit

I made an initial commit (`faa534ed`) while some sections of PLAN.md and PREMORTEM.md were still blank. This was too early to count as the completed planning gate. I kept the commit in the history rather than rewriting it, so the sequence of my work remains visible.

### Review changed my plan

*Revised by me in chat 2026-11-30 (replaces my first version of this entry), copied unedited.*

Claude's review identified two important failure cases: a failed Notion board being counted as 174 removed postings, and 155 previously known postings being incorrectly labelled as new after the board recovered.

I ran both reproduction checks myself on November 30, using temporary copies of the project after the gap-rule fix. I did not reproduce the original bugs because these checks were testing the fixed code.

In R1, the diff reported 914 kept, zero added, zero removed, and zero changed postings. Notion was reported as incomplete because its saved response could not be parsed. This showed that the failed board was not being treated as if all its postings had disappeared.

In R2, in a seeded simulation using a temporary copy of the project, the November 9 scenario continued with the other boards while preserving Notion's remembered postings. On November 10, the 155 Notion postings were classified as returning after an unverified gap, rather than new. The counter showed 918 false values and 155 returning-after-gap values, with no `True` new claims.

The review also raised limited liveness-check coverage and the need to document budget changes. I added the budget change rule and recorded the liveness coverage as a limitation to monitor.

My checks are saved in `evidence/review/02-my-checks.md`. They confirm the behavior of the fixed code for these two scenarios; they do not prove that the original bugs never existed.

### What I modified from the review

*Typed by me in chat 2026-11-30, copied unedited.*  
**Pointer:** `PLAN.md` §5 (rule added after review R4), §7, §8; gate commit `e399cdc9`

I modified the plan based on the review rather than accepting every suggestion as written. I turned the R4 budget-documentation finding into an explicit rule in PLAN.md, and rewrote §7 to explain the Notion failure counterexample and its effect on the two-day diff instead of repeating an existing rule. These changes reflect decisions I made after reviewing the failure cases.

### Unresolved

*Typed by me in chat 2026-11-30, copied unedited.*  
**Pointer:** `evidence/runs/11a-recheck-silent-first-version.txt`, `11b-recheck-silent-sense-aware.txt`, `evidence/runs/FINDINGS.md`

The sponsorship checks improved coverage, but 40 of the 50 claims that an employer mentioned sponsorship were incorrect. This remains an unresolved reliability issue: keyword-based checks can identify relevant language, but they do not necessarily establish what an employer's sponsorship policy actually is.

### Checking the sponsorship-mention defect myself

*Typed by me in chat 2026-12-01, copied unedited.*  
**Pointer:** the 50 'mentions' quotes in `out/day-2026-11-30/claims.json`; C-MENTIONS results in `out/silent-check-2026-11-30/mentions.json` (run 11b)

I investigated some of the incorrect sponsorship-mention claims by opening the original job postings. One example used "executive sponsorship" to describe building relationships with senior business decision-makers, not visa sponsorship. This helped me understand why matching keywords alone can produce incorrect results

**Postings I opened:** `stripe:8319488`, https://stripe.com/jobs/search?gh_jid=8319488 (typed by me in chat 2026-12-01, copied unedited):

Yes, I opened it. The listing is still available on Stripe's careers website; it has not been taken down. Account Executive- Enterprise Grower

I found the phrase "builds executive sponsorship" in the Who you are section. In context, it refers to building support and relationships with senior executives to grow existing customer accounts. It is not about immigration sponsorship.

**My decision on the fix (`a8a1133f`), typed by me in chat 2026-12-01, copied unedited:** accept the improvement with limitations. It correctly avoids flagging this business use of "sponsorship," but the two missed cases you tested show that it can still overlook genuine work-authorization requirements. I would document those limitations rather than describe the fix as complete.

### Planning gate commit

After completing the review response, counterexample, and premortem predictions, I committed PLAN.md and PREMORTEM.md together as `e399cdc9`. This keeps the planning and prediction evidence ahead of the implementation and real test results.

---

## Entries 1–4

*Typed by me in chat 2026-11-30, copied unedited (blanks in Entry 3 marked for me to fill after my lookup).*

### Entry 1 — Writing PLAN.md and the review counterexample

**Date:** 2026-11-30  
**Pointer:** `PLAN.md`, commits `e399cdc9` and `e2f746b3`

The hardest part was deciding how the agent should handle a board failure without treating missing data as removed postings. The review made this issue more concrete. It identified a case where 174 Notion postings could appear removed and another where 155 previously known postings could be incorrectly labelled as new after recovery.

I accepted the underlying problems and changed the plan to compare against the last successful snapshot after a board failure. I also added the rule that previously known postings should be labelled as returning after an unverified gap, not new.

### Entry 2 — The premortem

**Date:** 2026-11-30  
**Pointer:** `PREMORTEM.md`, commit `e399cdc9`, results in `evidence/runs/08-premortem-cas-off-s6-first.txt`, `09-premortem-cas-off-live-first.txt`, and `10-premortem-cas-on.txt`

I predicted that when S6 and C-LIVE read the same memory version, one writer could overwrite the other's changes if compare-and-set was off. The results confirmed this in both write orders. Both writes reported success, but the final memory lost either the 1,088 day-run postings or the 40 liveness results.

With compare-and-set on, the stale C-LIVE write was rejected after S6 wrote version 2. I expected the rejection, but I had not fully considered that the 40 liveness results would not be saved anywhere by that rejected write. They need to be collected again by rerunning C-LIVE against the latest memory version.

One limitation is that C-LIVE used a seeded stand-in based on saved listing data, not real requests to the job boards.

### Entry 3 — The two-day diff / "fresh is not true"

*Revised by me in chat 2026-11-30 (replaces my first version of this entry), copied unedited.*

**Date:** 2026-11-30  
**Pointer:** `evidence/runs/FINDINGS.md`, `out/live-check-2026-11-30/fresh-not-true.json`, run 07

The live check found 11 postings that memory still listed as live but whose individual Greenhouse API endpoints returned 404. I chose `stripe:8170920` to investigate because memory had still listed it as live on November 25, only five days before the November 30 check.

The automated check showed that the posting endpoint returned 404. This demonstrated that a posting being marked live in saved memory does not guarantee that it is still available. The saved status was based on an earlier observation, not a current confirmation.

I also considered how independent this evidence was. The checks used the same Greenhouse API platform, so the 11 results are not 11 independent confirmations. Opening one posting endpoint separately in my browser would provide another look at the same source, but it would not make the evidence fully independent.

**My browser verification:** 2026-11-30, I opened `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8170920` in my own browser. It showed: `{"status":404,"error":"Job not found"}`

### Entry 4 — The independence decision

**Date:** 2026-11-30  
**Pointer:** `evidence/EVIDENCE-MATRIX.md` and `SIGNOFF.md`

I decided that W-GH and W-ASHBY should not be treated as two fully independent opinions. They use the same code and checking logic, so they can share the same assumptions and implementation mistakes. What differs is the board and the source data they check.

I also assessed the individual evidence checks in the matrix. Some use different methods or structured fields instead of generated text, and C-LIVE makes a fresh request rather than relying on the saved snapshot. However, using a different method does not automatically make a check fully independent when it still relies on the same source or system.

I kept the independence decisions as my responsibility because I need to explain what the evidence actually proves, rather than simply accepting the code's description of its checks.
