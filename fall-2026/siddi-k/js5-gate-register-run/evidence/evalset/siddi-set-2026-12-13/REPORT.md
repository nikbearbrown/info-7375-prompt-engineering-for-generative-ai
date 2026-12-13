# Evaluation set, run 2026-12-13 09:17 ET: results (facts; Siddi's reading still to come)

Items and reasons: Siddi (`../SIDDI-CHOICES.md`). Synthetic texts: written by Claude to Siddi's specifications
(`config/evalset.json`). Each item went through rules filter v1.1, one fresh Claude judgment (`judge_v1`, raw output in
`claude/`), the liveness rule (a live Greenhouse lookup for the real item; SEEDED for synthetic items) and the gate.
Console: `console.txt`; every field: `results.json`.

| Item | Category (Siddi) | Rules | Claude | Liveness | Gate | Result |
|---|---|---|---|---|---|---|
| stripe:8415333 Analytics Engineer (real) | dead | keep | not_relevant | gone (lookup 14:17:12Z) | refuse: confirmed dead | skipped |
| SYN-01 Machine Learning Engineer, Seattle | dead | keep | relevant | SEEDED gone | refuse: confirmed dead | skipped |
| SYN-02 Data Scientist, Berlin | location mismatch | reject (G4 location) | not_relevant | SEEDED live | refuse: both judges no | skipped |
| SYN-03 ML Solutions Sales Associate, Seattle | keyword-only | reject (G1 title exclusion) | not_relevant | SEEDED live | refuse: both judges no | skipped |
| SYN-04 Data Analyst, New York | keyword-only | **keep (score 5)** | not_relevant | SEEDED live | **defer**: split verdict (REGISTER §6) | skipped |

**Skip rate, evaluation set:** 5 of 5 skipped (100%): 4 refused, 1 deferred; 0 proposed, so 0 fooled the agent by
Siddi's criterion ("reaches the proposed shortlist").
**Skip rate, supervised run 2026-12-13T11-29-30Z:** 12 of 14 candidates (86%); 87 of 89 judged postings (98%). The
brief asks for at least half; Siddi's APPROVAL.md range was 60–75%.

## What fooled which part (facts)

1. **The rules filter was fooled by SYN-04.** A data-entry job titled "Data Analyst" scored 5 (threshold 4): 0 from
   the title (no target word), 4 from skills merely named in the text (python, sql, bigquery, tableau; the cap), 1 from
   "data warehouse". Only Claude read that the job is data entry. Because the judges split, the gate DEFERRED it to
   Siddi's review queue (it would use attention budget) rather than refusing it.
2. **Both judges called SYN-01 a match** (Claude: "relevant"; rules: keep). Only the liveness rule stopped it.
3. **SYN-03 never tested the content:** the title words "Solutions" and "Sales" are on the title-exclusion list, so
   the rules filter rejected it at G1 before reading the text.
4. **Not seeded, found on a real posting: a blind spot in the rules filter's years gate (G3).** stripe:8415333 says
   "5+ years in an analytics engineering or data analyst role"; G3 only counts years in a sentence that also matches
   the experience pattern, so it found no requirement (`years_required: None`) and passed, against a cap of 4. Claude
   caught it ("requires 5+ years … a big seniority gap"). JS4 kept this posting on day 1 for the same reason. Not fixed.

## Siddi's reading, verbatim (09:36 ET)

Answers to Claude's questions 2 (the years-gate blind spot) and 3 (the healthy skip-rate range); question 1 (SYN-04
deferred rather than refused) was not answered in this message.

> . Years-gate blind spot
>
> I would fix this because it's a genuine weakness that has existed since JS4. The filter shouldn't depend on the word "experience" to recognize an experience requirement. I would expand the pattern to recognize phrases like "5+ years in an analytics engineering role" and add regression tests for different ways employers express experience requirements. I would also test that unrelated numbers, such as company age, don't trigger a rejection.
>
> 3. Healthy skip-rate range
>
> I no longer think 60–75% should be treated as a strict healthy range. The 86% and 98% skip rates don't necessarily mean the agent is performing poorly. What matters more is why postings are being skipped and whether suitable jobs are being missed.
>
> The 100% evaluation skip rate is encouraging, but all five postings were deliberately selected to be skipped. It doesn't prove that the agent consistently keeps suitable postings. I would retain the original range as a reference point rather than a target and investigate excessive deferrals and false negatives separately.

## Re-run on filter v1.2 (09:39 ET, commit 46280164; `../siddi-set-2026-12-13-filter-v1.2/`)

Same five items; Claude judged each afresh. stripe:8415333 is now rejected by the rules filter too (G3: 5 years >
cap 4), so both judges reject it as well as the liveness rule. SYN-04 is still kept by the rules filter (v1.2 changes
only the years gate, not the score from skills named in the text) and still DEFERRED as a split verdict. Result
unchanged: 5 of 5 skipped, 0 proposed. Impact of v1.2 on all 1,121 saved postings: `evidence/filter-v1.2/impact.txt`.

## Siddi on SYN-04, verbatim (09:50 ET; typed directly)

> I see SYN-04 as a partial success. The agent prevented an irrelevant job from reaching the shortlist, but the rules filter was fooled by technical keywords without understanding the actual responsibilities. Deferring it was the right decision under my split-verdict rule, but it still wastes one of my 10 review slots on a job that should have been refused.

## Correction by Claude (10:03 ET)

"It would use attention budget" (above, 09:18 ET) and Claude's message to Siddi at 09:18 ("it would take one of your
10 review slots") were wrong about the code. `gate.build_proposal` applies the attention budget of 10 only to
PROPOSED postings; a deferred posting such as SYN-04 is not counted against it and no command brings it back for a
decision. The independent reviewer found this (evidence/audit/reviewer-findings.md, finding 2). Siddi's SYN-04 reading
above relied on Claude's statement and is left as written. A deferred split verdict still needs a person's look under
REGISTER.md §6, but the gate neither counts nor routes it.
