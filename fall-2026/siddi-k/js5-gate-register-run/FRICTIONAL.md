# FRICTIONAL.md — Job-Search Agent 5

*Provenance (Claude, 10:12 ET): pasted by Siddi at 10:10 ET. An earlier version, pasted at about 10:04 ET, was
introduced as "a first-person draft based on today's reported events. Personal reactions should be revised to reflect
what you actually experienced" (a ChatGPT draft; SOURCES.md); Claude did not save that one. Whether this version is
Siddi's own rewrite is for Siddi to confirm. Corrections Claude applied at Siddi's direction are listed at the end.*

December 13, 2026 — Supervised run
Unexpected crash — 06:26 ET (run 2026-12-13T11-26-29Z), 2dc935ae

The first run crashed because a previously collected posting was no longer present in either collection searched by the liveness check. This exposed an assumption in the earlier implementation. The failed run was preserved, and Claude implemented a fix before rerunning the agent.

Controlled failure — 68060da9

The gate accepted the modified Radar posting even though its liveness had changed from live to gone. The independent check detected the changed fingerprint, but the incorrect release had already been written. This showed me that detecting a problem after release isn't the same as preventing it.

Recovery and overwritten evidence — 56078aae, 1264ec0d

The controlled failure also overwrote the legitimate release file. I wanted previous releases to remain available for auditing. The recovery therefore included recomputing fingerprints and preventing release files from being overwritten. The incorrect output was preserved instead of being deleted.

False alarm — 68056240, 34d0c710

After the recovery, the independent check incorrectly flagged the original proposal. It was comparing the proposal against the newest approval rather than its corresponding approval.

This was another unexpected problem. The independent check was intended to detect failures, but it had a weakness of its own. The revised implementation distinguishes between real and seeded approvals and matches them to the corresponding proposal.

Evaluation set — 8bfc2db9

All five evaluation postings were skipped, but SYN-04 still fooled the rules filter. It scored above the threshold by mentioning technical skills even though the actual job was data entry.

The split-verdict rule prevented it from reaching the shortlist, but it still entered the review queue. I wouldn't describe this as a complete success. SYN-04 would require a review slot if reviewed. I cannot claim that I actually spent a slot reviewing it.

Experience-filter regression — 46280164, 2b554dcd

Claude's first attempt to expand the years filter introduced a regression, identified during that initial experiment. It lowered the detected experience requirements for 12 postings; for 6 of them the requirement fell to 4 years or fewer, so they would have passed the years gate, although other gates still rejected all of them and no verdict changed (evidence/filter-v1.2/impact-first-attempt.txt).

Claude caught the regression before committing the corrected implementation. The final version was tested against 1,121 saved postings. This showed me the importance of testing changes against existing data instead of relying only on newly written test cases.

Unsupported claim — 851b4721

The three-city location claim for Radar was not supported by saved evidence. The claim graph identified the problem, and the claim was removed. I shouldn't rely on an AI-generated factual statement when I cannot trace it back to a source.
What I accepted, changed or rejected from Claude
Accepted: Claude's implementation of the fingerprint recomputation, approval matching, seeded-scenario separation, regression tests and evidence organization.

Changed: The recovery scope was expanded to include preventing release files from being overwritten. The healthy skip-rate range was also reconsidered because the actual results showed that skip percentage alone isn't enough to judge the agent's usefulness. ChatGPT assisted with both recommendations.

Rejected: I would not retain the unsupported Radar location claim or describe the 100% evaluation skip rate as proof of overall agent accuracy.
What remains unresolved
The experience filter still has known phrasing limitations. Keyword matching can produce irrelevant candidates, and the evaluation set doesn't establish how frequently suitable postings are missed. I also haven't personally reviewed every implementation change.

The main lesson I take from JS5 is that an agent, its approval gate and its independent verification mechanism can all have weaknesses. Each needs its own evidence and tests.

---

*Corrections applied by Claude at Siddi's direction (21:38 ET). Siddi's instructions, pasted at about 21:35 ET, verbatim:*

> | Issue | Correction |
> |---|---|
> | Crash time | Use the actual timestamp from the crash console rather than the time it was reported. |
> | be10ede2 | Verify the correct commit reference against Git history before citing it. |
> | Six would have passed | Describe this as a regression identified during Claude's initial filter experiment, using the exact counts supported by the impact file. |
> | Consume my attention budget | SYN-04 would require a review slot if reviewed. I cannot claim that I actually spent a slot reviewing it. |

*What was changed: the crash heading now gives 06:26 ET, the start of run 2026-12-13T11-26-29Z (its console has no
clock time; the run id is its UTC start); be10ede2 became 34d0c710, the check fix at 09:06 ET in the git log; the
years-filter sentence uses the counts in impact-first-attempt.txt; the attention-budget sentence uses Siddi's words.
Claude's note: the gate's attention budget of 10 counts only proposed postings, so a deferred posting does not take
one of those 10 (REPORT.md correction, 10:03 ET).*
