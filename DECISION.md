# DECISION.md — the decision and the transfer reflection

> **DRAFT for Ethan to rewrite in his own words.** The decision is his. Claude drafted one option from the evidence, and every reason
> below points to a record. Change the decision itself if you see it differently.

## The decision

My decision for my own use of this agent (ship, narrow, defer or stop): **narrow.**

I would use it tomorrow for one job: a first pass over these job boards that hands me a short list of live postings, each with the
facts it relies on. I would always read every posting myself, and approve nothing I haven't read. I would not rely on it to tell me
what I've missed, or whether I'm eligible.

## Why

**What the evidence says I can rely on:**
- **The gate holds.** It refused a shortlist changed by one point (`out/seeded/fingerprint/`). It refused every earlier approval once
  the rules or the filter changed. And when a release-time lookup came back 404, it released nothing until I approved a recovery
  (`FAILURE.md`).
- **Every claim in the report traces to a record** (`CLAIMS.md`, 17 of 17). The released shortlist shows each posting's sponsorship
  status, which is what I wanted to know (`out/2026-12-10-v1.5/approved_shortlist_ded878e9.md`).
- **It looks again at the moment of acting.** All 8 released postings answered 200 when they were released, not just when they were
  collected.

**What stops me shipping it as it is:**
- **Coverage.** 3 of the 10 boards returned nothing on 2026-12-10, and Spotify's jobs moved somewhere the agent may not look
  (REGISTER.md §5). An empty board looks the same as a quiet week unless I read the scope.
- **It matches words, not meaning.** Keyword stuffing and "only American nationals" still get through (APPROVAL.md §9c). FILTER v1.5
  still keeps a part-time student role I judged not relevant. All 113 of the skips came from the filter, not the gate.
- **The approval only proves a name was typed,** and my own approvals took under 90 seconds three times (REPORT.md C18). A gate is
  only as good as the attention behind the yes.
- **The answer path for escalations was fixed after the final release,** and has never been used on a real posting.

**Why not stop or defer:** the parts I'd lean on, the gate and the liveness check at release, worked every time they were tested, on
real requests. What fails is the coverage and the reading, and I can cover both myself by reading every posting it hands me.

## Transfer reflection

**A task I'll hand to an agent more readily now: checking facts against the source at the moment of acting.** That means:
- looking a posting up again before I rely on it
- recounting a number from the raw records
- checking that a link says what it claims

This work showed those checks are mechanical, repeatable and worth automating, and that they catch real mistakes: a stale "v1.4",
"75 minutes" that was 18, a 404 behind an approval.

**A task I'll keep practicing myself: deciding what counts.** Several decisions in this assignment were mine alone:
- whether a job fits me
- whether a sponsorship line should block a job (it shouldn't, by my rule; the first gate got that wrong)
- which check is actually independent
- when a quick yes is really a yes

The two problems I found by reading postings myself in JS4, and the rule I caught being broken in JS5, were things no check was
looking for.
