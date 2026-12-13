# FRICTIONAL.md — Job-Search Agent 5

*Provenance (Claude, 10:12 ET): pasted by Siddi at 10:10 ET. An earlier version, pasted at about 10:04 ET, was
introduced as "a first-person draft based on today's reported events. Personal reactions should be revised to reflect
what you actually experienced" (a ChatGPT draft; SOURCES.md); Claude did not save that one. Whether this version is
Siddi's own rewrite is for Siddi to confirm. Claude's factual notes are at the end; Siddi's text is unchanged.*

December 13, 2026 — Supervised run
Unexpected crash

The first run crashed because a previously collected posting was no longer present in either collection searched by the liveness check. This exposed an assumption in the earlier implementation. The failed run was preserved, and Claude implemented a fix before rerunning the agent.

Controlled failure — 68060da9

The gate accepted the modified Radar posting even though its liveness had changed from live to gone. The independent check detected the changed fingerprint, but the incorrect release had already been written. This showed me that detecting a problem after release isn't the same as preventing it.

Recovery and overwritten evidence — 56078aae, 1264ec0d

The controlled failure also overwrote the legitimate release file. I wanted previous releases to remain available for auditing. The recovery therefore included recomputing fingerprints and preventing release files from being overwritten. The incorrect output was preserved instead of being deleted.

False alarm — 68056240, be10ede2

After the recovery, the independent check incorrectly flagged the original proposal. It was comparing the proposal against the newest approval rather than its corresponding approval.

This was another unexpected problem. The independent check was intended to detect failures, but it had a weakness of its own. The revised implementation distinguishes between real and seeded approvals and matches them to the corresponding proposal.

Evaluation set — 8bfc2db9

All five evaluation postings were skipped, but SYN-04 still fooled the rules filter. It scored above the threshold by mentioning technical skills even though the actual job was data entry.

The split-verdict rule prevented it from reaching the shortlist, but it still entered the review queue. I wouldn't describe this as a complete success because unnecessary deferrals consume my attention budget.

Experience-filter regression — 46280164, 2b554dcd

Claude's first attempt to expand the years filter introduced another problem. It lowered the detected experience requirements for 12 postings, and six previously rejected postings would have passed.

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

*Claude's factual notes (10:12 ET), against the record, for Siddi to correct in Siddi's own words:*
- *Crash:* run `2026-12-13T11-26-29Z` started 06:26 ET; kept in commit 2dc935ae; the fix (5aec2d13) was approved by
  Siddi before the rerun.
- *False alarm:* be10ede2 is the evaluation-set pool. The check fix is 34d0c710 (09:06 ET).
- *Six postings:* they would have passed the years gate (G3) only; other gates still rejected all six, and no verdict
  changed (`evidence/filter-v1.2/impact-first-attempt.txt`).
- *Attention budget:* deferred postings do not count against the budget of 10; only proposed ones do. Claude said
  otherwise at 09:18 and corrected it at 10:03 (`evidence/evalset/siddi-set-2026-12-13/REPORT.md`).
