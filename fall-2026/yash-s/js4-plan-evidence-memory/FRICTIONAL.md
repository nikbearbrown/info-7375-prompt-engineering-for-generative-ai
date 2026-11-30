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