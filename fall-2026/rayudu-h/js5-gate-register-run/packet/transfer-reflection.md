# 10. Decision and transfer reflection

> Part of the JS5 packet (Chapter 15). **A link is a claim**: `python -m js5.packet links` checks every link below.

## The decision: **narrow** (Hemanth, Dec 16, 2026, 12:27 PM: "approve ef432942, agree, narrow, defaults")

Drafted by Claude Code from Claude's recommended default, which Hemanth accepted as written.

**What I'll use it for:** a daily watch of the three boards. It proposes at most 10 live, US-located postings with no explicit authorization blocker, and **I read every one** before approving it. The approval step stays: nothing reaches my tracker without my yes to that exact fingerprint.

**What I won't use it for:**
- **Deciding relevance.** 3 of the 5 keyword-only postings I had marked "not relevant" passed every check, and so did 3 of the 7 fake postings, including "Toronto, CA" and a sales job stuffed with ML words. Two of today's 10 ("GTM Engineer, Growth" and "Business Systems Engineer") look like the same kind of match.
- **Deciding sponsorship or work authorization.** The checks are text patterns whose coverage I never measured (review finding F7). The real questions, like the Fellows program, have to go to a person.

**Why not ship:** the gate can't prove that I'm the one who approved (F4), and the location reader has known false friends.

**Why not stop:** the parts that are checked held up on real data:
- every dead posting in the eval set was skipped;
- a dead posting on a valid yes was refused at release;
- a one-character change voided the yes;
- the run skipped 93.3% of what it evaluated, and every number in the report traces to a record.

- [the eval results](../evals/should-skip-report.json) says: "passed every check (embarrassment)"
- [the review findings and my verdicts](audit-note.md) says: "agrees with Claude's verdict"
- [the controlled failure](../CONTROLLED-FAILURE.md) says: "**Matched the prediction:** yes, on every point."

## Transfer

- **One task I'll hand to an agent more readily after this:** checking whether postings are still open, and recounting numbers from saved records. Code did both better than my memory: the release-time check caught a dead posting that the notes called live, and the claim graph caught a claim with no record ("every shortlisted job is live").
- **One I'll keep practicing myself:** judging whether a role is the right *kind* of job. That's where the agent failed most (the keyword-only class), and where my own JS3 labels changed the most once I read the full requirements.
