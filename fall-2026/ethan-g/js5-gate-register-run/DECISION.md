# DECISION.md — the decision and the transfer reflection

Ethan Gomes · INFO 7375 · 2026-12-12

## The decision

**Narrow.** For my own use of this agent, I would not ship it as it is, but I would not stop or defer it either.

What I would use it for: a first pass over the ten job boards in my scope. It gives me a short list of postings that were still live
when it released them, and each one comes with the facts it was based on, including the sponsorship line. I read every posting on
that list myself before I approve anything.

What I would not use it for: telling me what I missed, telling me whether I'm eligible for a job, or standing in for my own reading.

## Why

### What held up, and where the record is
- **The approval is tied to exactly what I approved.** A shortlist changed by one point was refused (`out/seeded/fingerprint/`).
  Every earlier approval stopped counting once the rules or the filter version changed: v1.0, v1.1 and v1.5 each needed a new yes.
- **It checks again at the moment of release, and it doesn't guess.**
  - When a posting came back 404 at release, the gate released nothing. Nothing moved until I approved a recovery
    (`FAILURE.md` §2, `out/seeded/stale/`).
  - When a lookup timed out, it deferred and released nothing (`out/seeded/timeout/gate_log.jsonl`). Once every posting answered
    again, it released all 8 on the same approval (`out/2026-12-12/gate_log.jsonl`, `FAILURE.md` §5).
  - It never read "no answer" as a yes or as a no.
- **The released postings were live when it released them.** All 8 answered 200 on 2026-12-10 and again on 2026-12-12.
- **The report is backed by records.** All 20 claims in the final report trace to a record (`CLAIMS.md`, `out/claims/graph_v7.json`),
  and the two claims that couldn't be backed were taken out of the first draft: that the shortlist covers every relevant job, and
  that every shortlisted job is live.
- **The second controlled failure turned up a real bug.** Since JS2, timeouts had been labeled "connection" on Python 3.9. It
  didn't change any decision, because both are retried and both end as "cannot tell". But the records weren't saying what really
  happened. I decided to fix it, and it was fixed test-first (`e8d739b`, then `9d1ecdb`).

### What keeps me from shipping it
- **Coverage is thin, and an empty board looks like a quiet week.** 3 of the 10 boards returned nothing on both run days, and
  Spotify's jobs have moved somewhere the agent may not look (`REGISTER.md` §5). The released shortlist doesn't mention either one.
  It's recorded only in the proposal's scope, so I only know because I read it.
- **The filter matches words, not meaning.** Keyword stuffing and "only American nationals" still get through (`APPROVAL.md` §9c).
  FILTER v1.5 still keeps a part-time student role I judged not relevant. Every skip in every run came from the filter: 113 of 121
  on 2026-12-10 and 111 of 119 on 2026-12-12. The gate's own checks (dead, authorization, deferred) skipped nothing on a real run.
- **My approvals don't prove that I read anything.** The record shows that a name was typed at a terminal, not who typed it or
  how carefully they read. 4 of my 5 approvals came 86 to 95 seconds after the proposal was built, and all 5 notes are empty
  (`REPORT.md` C18, the `approvals.jsonl` files). The gate is only as good as the attention behind my yes, and the record can't show
  that attention.
- **Parts of the gate have never been tested on a real posting.**
  - The escalation answer, the pause switch inside the fetcher and the timeout label were all added after the final release.
  - The two Samsara escalations under v1.0 were never answered; v1.1 changed the rule and released them instead.
  - The attention budget and an authorization skip have never come into play on a real run.

### Why not stop or defer
The parts I'd actually rely on are the fingerprint binding and the liveness check at release. They did the right thing in all four
cases they were tested on: a changed shortlist, changed rules, a posting gone at release, and a board that didn't answer. Three of
those four were SEEDED, but each one made real requests to the real boards. Coverage and reading are the weak spots, and reading
every posting it gives me covers the second. For the first, I go back and look at the empty boards myself.

### What would move me to "ship"
- The released shortlist says when a board returned nothing, so an empty board can't pass for a quiet week.
- A check that doesn't depend on keyword matching catches at least the two seeded attempts that get through now (s1 and s8).
- An escalation gets answered on a real posting, and the gate handles it the way `APPROVAL.md` says it should.
- My approvals carry a note saying what I checked, so the record shows more than a name.

## Transfer reflection

**One task I'll hand to an agent more readily now: checking facts against the source right before acting on them.**
That means looking a posting up again before I rely on it, recounting a number from the raw records, and checking that a link says
what it claims. These checks are mechanical and repeatable, and in this assignment they caught real mistakes that I would have let
through:
- the gate caught a 404 behind an approval
- the link checker caught a stale "v1.4"
- recounting from the records turned "75 minutes" into 18

**One task I'll keep practicing myself: deciding what counts.**
No check could make these calls for me:
- whether a job is actually right for me
- whether a sponsorship line should block a job (by my rule it shouldn't, and the first gate got that wrong)
- which check is really independent of the thing it checks
- whether a 90-second yes is really a yes

The problems that mattered most came from me reading, not from a check: the two I found reading postings in JS4, the rule I caught
being broken in JS5, and the review finding nobody had judged, which came to light when I set out to check the review myself.
