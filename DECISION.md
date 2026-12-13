# DECISION.md — the decision and the transfer reflection

> **DRAFT for Ethan to rewrite in his own words.** The decision is his. Claude drafted one option from the evidence (updated
> 2026-12-12 for the second controlled failure), and every reason below points to a record. Change the decision itself if you see it
> differently.

## The decision

My decision for my own use of this agent (ship, narrow, defer or stop): **narrow.**

I would use it tomorrow for one job: a first pass over these job boards that hands me a short list of live postings, each with the
facts it relies on. I would always read every posting myself, and approve nothing I haven't read. I would not rely on it to tell me
what I've missed, or whether I'm eligible.

## Why

**What the evidence says I can rely on:**
- **The gate holds.** It refused a shortlist changed by one point (`out/seeded/fingerprint/`). It refused every earlier approval once
  the rules or the filter changed. And when a release-time lookup came back 404, it released nothing until I approved a recovery
  (`FAILURE.md` §2). When a lookup timed out, it deferred and released nothing, then released all 8 on the same approval once every
  posting answered again (`FAILURE.md` §5, `out/seeded/timeout/`, `out/2026-12-12/`). It never treated "no answer" as yes or as no.
- **Every claim in the report traces to a record** (`CLAIMS.md`, 20 of 20). The released shortlist shows each posting's sponsorship
  status, which is what I wanted to know (`out/2026-12-10-v1.5/approved_shortlist_ded878e9.md`).
- **It looks again at the moment of acting.** All 8 released postings answered 200 when they were released, on 2026-12-10 and again
  on 2026-12-12, not just when they were collected.
- **A failure I predicted myself found a real bug, and it was fixed test-first.** Timeouts had been recorded as "connection" since
  JS2 (`FAILURE.md` §5). It changed no decision, but the records couldn't show what really happened until it was fixed.

**What stops me shipping it as it is:**
- **Coverage.** 3 of the 10 boards returned nothing on both 2026-12-10 and 2026-12-12, and Spotify's jobs moved somewhere the agent may not look
  (REGISTER.md §5). An empty board looks the same as a quiet week unless I read the scope.
- **It matches words, not meaning.** Keyword stuffing and "only American nationals" still get through (APPROVAL.md §9c). FILTER v1.5
  still keeps a part-time student role I judged not relevant. All 113 of the skips on 2026-12-10, and all 111 on 2026-12-12, came
  from the filter, not the gate.
- **The approval only proves a name was typed,** and 4 of my 5 approvals took between 86 and 95 seconds, every one with an empty
  note (REPORT.md C18, `out/2026-12-12/approvals.jsonl`). A gate is only as good as the attention behind the yes.
- **Three fixes came after the final release** (the escalation answers, the pause switch, the timeout label). No escalation has ever
  been answered on a real posting (the two Samsara escalations under v1.0 were released by v1.1 instead), and the attention budget and
  an authorization skip have never come into play on a real run.

**Why not stop or defer:** the parts I'd lean on, the gate and the liveness check at release, worked every time they were tested: a
changed shortlist, changed rules, a posting gone at release and a board that didn't answer. Three of those four were SEEDED, but each
used real requests to the real boards. What fails is the coverage and the reading, and I can cover both myself by reading every
posting it hands me.

## Transfer reflection

**A task I'll hand to an agent more readily now: checking facts against the source at the moment of acting.** That means:
- looking a posting up again before I rely on it
- recounting a number from the raw records
- checking that a link says what it claims

This work showed those checks are mechanical, repeatable and worth automating, and that they catch real mistakes: a stale "v1.4"
(the link checker), "75 minutes" that was 18 (the reviewer, recounting from the records), a 404 behind an approval (the gate).

**A task I'll keep practicing myself: deciding what counts.** Several decisions in this assignment were mine alone:
- whether a job fits me
- whether a sponsorship line should block a job (it shouldn't, by my rule; the first gate got that wrong)
- which check is actually independent
- when a quick yes is really a yes

The two problems I found by reading postings myself in JS4, the rule I caught being broken in JS5, and the finding nobody had judged
(which only came to light when I set out to check the review myself), were things no check was looking for.
