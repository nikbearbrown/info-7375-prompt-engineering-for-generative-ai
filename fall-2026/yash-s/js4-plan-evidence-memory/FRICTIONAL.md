# FRICTIONAL — Job-Search Agent 4

## 2026-11-30: Before the Plan Review and Before Any Run

*The predictions below were recorded before the plan review and before any JS4 run. They are estimates based on my earlier JS2 results, not measured JS4 results.*

### What I Am Building

For JS4, I am extending my previous job-search agents to make their decisions more reliable. JS2 collected job postings, and JS3 filtered and scored them. Now I want the agent to follow a reviewed plan, verify important claims using evidence, and maintain memory across different runs.

I will use Anthropic and OpenAI as two watchers. They will share a versioned memory file and a notes file. I want to make sure they cannot accidentally overwrite each other's updates.

I also want to test whether the agent can detect incorrect summaries, stale memory, and job postings that are no longer available. The goal is not just to collect and score jobs but to make sure the information the agent reports is supported by evidence.

### My Predictions, Written Before the Plan Review and Before Any Run

**1. Postings Gone Since November 10**

My previous saved results contain 677 Anthropic postings and 825 OpenAI postings.

I predict that approximately **30 Anthropic postings and 40 OpenAI postings** will no longer appear in the current listings.

I expect some postings to disappear because companies close positions, fill vacancies, or replace old listings. These numbers are my estimates, not measured results.

**2. New Postings Today**

I predict approximately **20 new postings from Anthropic and 25 from OpenAI**, compared with the November 10 saved results.

Since nearly three weeks have passed, I expect both companies to have added new positions. However, the actual numbers may differ depending on their hiring activity.

**3. The Planted Error**

I predict that my independent consistency checker will catch a deliberately incorrect summary.

For example, if the trace records 42 postings but the summary claims 99, the checker should identify the mismatch by independently reading the saved evidence and comparing the counts.

I expect the check to fail and report the difference rather than silently accepting the summary. I also want to confirm that the check does not rely on the same calculation that produced the incorrect claim.

**4. The Plan Review**

I expect the fresh Claude reviewer to identify a possible problem with the shared-memory update process.

Both watchers might read the same memory version and attempt to write their changes. Without proper version checking, one worker could overwrite information saved by the other.

I also think the reviewer might question whether the dependency graph is executable in practice, even if it has no cycles. A valid graph does not guarantee that every step has the required evidence or permissions when it runs.

**5. The Two Watchers**

I do not consider the Anthropic and OpenAI watchers completely independent.

They process different job boards and use different applicant-tracking systems, but they share the same implementation, scoring logic, and memory-management code.

If the shared implementation contains an error, both workers could make the same mistake. Processing different data sources does not automatically provide independent verification.

### What I Think Could Go Wrong

My biggest concern is that the shared memory could become inconsistent when both watchers attempt to update it.

For example, both workers might read memory version 1. Anthropic could write version 2, and OpenAI could attempt to write another version 2 using outdated information. Without stale-write protection, OpenAI could overwrite Anthropic's changes.

Another concern is that the agent might incorrectly treat a missing posting as permanently removed. A listing could temporarily disappear because of an API failure or an incomplete response. I want the agent to distinguish between a posting missing from a listing and one confirmed unavailable through a separate lookup.

I am also concerned about claims involving salary, work authorization, sponsorship, and remote eligibility. A posting might mention these topics without clearly establishing what applies to a particular role. The agent should report uncertainty instead of making unsupported claims.

Finally, I think the agent could produce a convincing summary containing incorrect numbers. I want the independent checker to catch mismatches between the report and the actual saved evidence.

### What I Will Verify Later

After the plan review and implementation, I will compare my predictions with the actual results.

I will check whether the reviewer identified problems I had not anticipated, whether the planted error was detected, and whether the versioned memory rejected a stale write without losing valid information.

I will also record what Claude suggested, what I accepted or rejected, and any mistakes that remained unresolved.

I will keep my original predictions unchanged so that my final reflection shows what I expected before testing and what actually happened.

---

*My premortem goes in `PREMORTEM.md`. I will write and commit it before triggering the predicted failure.*

---

## 2026-12-06: Measured results against my predictions

*This section was drafted by Claude Code on 2026-12-06 from the committed evidence, at my request. It states measurements only, not my views. My 2026-11-30 predictions above are unchanged. My own reflection is the next section.*

| My prediction (2026-11-30) | Measured | Evidence |
|---|---|---|
| **1.** About **30 Anthropic and 40 OpenAI** postings gone since 2026-11-10 | **165 Anthropic** (24% of 677) and **188 OpenAI** (23% of 825) **missing** from the Day 1 listing. **Confirmed gone by lookup: 8 of the 8** Anthropic postings sampled; OpenAI cannot be looked up. None reappeared on Day 2 | `checks/day1-2026-12-05-RECORD.md`; `runs/day1-2026-12-05/anthropic/lookups.json` |
| **2.** About **20 Anthropic and 25 OpenAI** new postings | **155 Anthropic** and **247 OpenAI** new on Day 1. Totals barely moved (677 → 667, 825 → 884). Day 1 → Day 2: **0 new and 0 missing** on both boards | `checks/day1-2026-12-05-RECORD.md`; `checks/day2-2026-12-06-RECORD.md` |
| **3.** The checker catches a planted 42-vs-99 summary, without relying on the calculation that produced it | **Caught.** Anthropic's 155 was changed to 99 in a copy of Day 1's summary. S12 reported exactly one problem, recomputed from the raw listing and the memory snapshot, not from the trace or summary | `demo/planted-summary-99/` |
| **4.** The reviewer finds the shared-memory overwrite, and questions whether the graph is executable | **Both.** Counterexample CE1 is the lost update through the lock and the atomic replace, and it changed the plan. Among the executability gaps: D1 (no step built memory version 1) and D3 (worker B's S6 undefined). The two I had found first (O1, O2) came up too, as D2 and D6 | `review/PLAN-REVIEW-2026-11-30.md`; `review/REVIEW-CHECK.md` |
| **5.** The two watchers are not independent | Unchanged. They share code and memory. On both live days they collided on the shared memory, and Day 1's wrong claims came from one author's assumptions applied to both | `README.md` ("Are the two watchers independent?") |

**"What could go wrong," measured:**
- **Overwrite in shared memory:**
  - **Triggered on purpose** after my premortem: v1.0's lock lost an update, and v1.1's rejected the stale write (`demo/ce1-race/`).
  - **It also happened for real on both live days.** The order was the reverse of my example: OpenAI wrote first, and Anthropic was rejected as stale, rebuilt once, and wrote the next version. Nothing was lost.
- **Missing treated as removed:** kept apart. 8 postings were confirmed gone by a 404; 157 + 188 are "listing only".
- **Pay, sponsorship and remote claims:**
  - **18 of Day 1's "not stated" claims were wrong:** 14 GBP and EUR pay ranges, and 4 remote cases.
  - 3 OpenAI postings with export-control eligibility wording were reclassified as "unclear".
  - These were found by an audit after Day 1, not by S12. Fixed in PLAN §10, entry A; Day 1's files were not rewritten (`checks/day1-2026-12-05-KNOWN-ERRORS.md`).
- **A convincing summary with wrong numbers:** S12 passed on both live days and caught the planted 99. But until entry A, S12 did not check "not stated" claims at all.

**Still unresolved:**
- The 18 wrong claims stay in memory as Day 1 facts.
- 345 missing postings are not confirmed gone.
- Day 1 → Day 2 shows no change: the runs were 2.5 h apart, with byte-identical listings.
- The corrected rules never ran on a live new posting.
- S12 shares an author with the agent.
- The review findings marked "Needs verification" in REVIEW-CHECK.md.

**My decision points on Claude's work, from the commits:**

| Date | Decision |
|---|---|
| 2026-11-30 | Reviewer: a fresh Claude session; v1.0 committed first (`9e85a1b3`) |
| 2026-12-05 | CE1 chosen; 41 fixes accepted provisionally; FLAG not BLOCK; time Option B; CE2 snapshots (`4bf5440c`) |
| 2026-12-05 | Premortem written and committed before the race test was enabled (`eac5d175`) |
| 2026-12-05 | CE1 results approved, including the unexpected snapshot behavior (`a8e78c7f`) |
| 2026-12-05 | Day 1 evidence approved (`f1a9ab2e`) |
| 2026-12-05 | Option A after the audit; entry A approved (`ec1850c4`) |
| 2026-12-06 | Day 2 approved; no third live run (`c592dc5e`) |

## 2026-12-06: My reflection after the runs

My initial predictions were much lower than the actual results. I expected around 30 Anthropic and 40 OpenAI postings to disappear, but the live results showed 165 and 188 missing from the listings. I also predicted 20 and 25 new postings, while the actual numbers were 155 and 247. This showed me that estimates based on limited historical observations can be inaccurate. I also learned that a missing posting should not automatically be considered closed without additional evidence.

The shared-memory problem was one of the most important challenges. During the plan review, a race condition was identified where two workers could read the same memory version and potentially overwrite each other's changes. I accepted the stable-lock approach, version checking, and immutable snapshots. The deliberate demonstration showed that the original design could lose an update, while the revised design rejected stale writes and preserved both workers' changes. The same recovery behavior occurred during the live runs.

Another important finding was that S12 initially passed Day 1 despite incorrect absence claims. The additional audit identified 17 definite contradictions and one ambiguous case involving salary formats and remote-work information. I chose Option A to correct the extraction rules and strengthen the independent verification process. This helped me understand that passing automated tests does not guarantee that every claim is correct.

I also accepted the decision to flag suspicious listing drops instead of blocking the entire run, maintain the existing time budget, and preserve historical memory snapshots. I decided against a third live run because the two completed observations demonstrated the required memory behavior. However, their identical listings limited what I could conclude about changes in job availability.

If I worked on this project again, I would test negative claims earlier, include more variations in salary and remote-work descriptions, and examine whether an independent checker could miss errors caused by assumptions shared with the agent. I would also leave a longer interval between observations to make the comparison more meaningful.

Overall, this assignment helped me understand the importance of reviewing plans before execution, preserving reliable evidence, maintaining consistent shared memory, and independently verifying automated results.