# Transfer reflection: what I will hand over, what I will keep doing myself, and my decision

Written 2026-12-09 (JS5). My decision was chosen on 2026-12-11; the text below is in my own words, written on
2026-12-12 (the earlier wording is in commit `a299fe7`).

## My decision: narrow

I chose narrow instead of ship because the agent demonstrated that it can collect, filter, compare and organize job postings, but some important risks remain. The tests, independent checker and controlled failures provided useful evidence, but they did not prove that every decision is correct.

The manual queue-editing test showed that the independent checker could catch an unauthorized posting even when the gate did not. There are also known limitations in the filter's title and work-authorization rules. I am comfortable using the agent for limited job discovery and preparing proposals, but I do not want to give it unrestricted authority.

## What would change my decision

I would consider allowing broader use after the queue and approval records have stronger protection against manual changes, the known filter weaknesses have been addressed, and more supervised live runs pass independent checks.

I would stop using it immediately if an unapproved posting entered the queue, private information was exposed, or the independent checker reported an unexplained failure. I would review the decision again before using the system with real job applications.

## One task I will hand to an agent more readily after this work

I would hand over collecting public job postings, checking for changes, removing duplicates and preparing a ranked shortlist.

This work is repetitive and time-consuming. I trust the agent with this limited task because it saves the original evidence, applies documented rules and has automated checks to identify some mistakes. It does not need permission to contact employers or apply for jobs.

## One task I will keep practicing myself

I would keep the final judgment about whether a job is worth pursuing and whether its requirements fit my situation.

For example, I deferred the Palantir Environment Platform posting because it required one or more years of mentoring or technical leadership experience that Jane's profile did not confirm. I would also personally investigate unclear export-control or sponsorship requirements rather than allowing the agent to assume eligibility.

These decisions depend on personal circumstances and real-world consequences that cannot always be determined from job-posting text.

## One decision that stays mine

**Whether a posting goes into the queue.** Only I approve (APPROVAL.md rule 2); a yes is bound to the exact postings,
lasts 24 hours and is checked again at use.

## The record behind it

- **What held:** live day 1 put exactly the four postings I approved into Jane's queue, and the independent checker
  passed ([evidence.md](evidence.md), success condition 1); live day 3's unused yes was refused as expired
  ([js5/LIVE-DAY-3.md](../js5/LIVE-DAY-3.md)).
- **The manual queue edit:** [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md); my recovery is APPROVAL.md 1.2, rule 1.
- **The filter's limits:** 5 of 20 cards disagree with my labels and Trick B fooled it
  ([RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md),
  [TRICK-A-RERUN.txt](../js5/eval/2026-12-07T044944Z/TRICK-A-RERUN.txt)); R2, R4 and R5 in [audit-note.md](audit-note.md),
  section 3.
- **The watchers:** [js5/LIVE-DAY-1.md](../js5/LIVE-DAY-1.md), [js5/LIVE-DAY-2.md](../js5/LIVE-DAY-2.md),
  [js5/LIVE-DAY-3.md](../js5/LIVE-DAY-3.md).
- **The Palantir deferral:** live days 1 and 3, in the decision records under `js5/approvals/`.
- **Not built yet:** the gate in my private mode (APPROVAL.md, "Files for the course run").
