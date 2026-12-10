# FAILURE.md — the controlled failure

Ethan Gomes · INFO 7375 · 2026-12-10

## 1. The prediction (written and committed before the trigger)

Drafted with Claude from my choice; the prediction is mine.

**The failure I expect: a stale approval.** I approve the shortlist, and afterwards one of its postings closes. If nothing re-checks,
the released shortlist would send me to a job that no longer exists, carried by a yes I gave to a proposal that was true when I gave it.

**Why I expect it:** in JS4, 19 postings that memory still listed from Nov 25 had closed eleven days later. An approval lasts 48 hours
(APPROVAL.md §1), and nothing guarantees a posting survives them.

**The independent check that should catch it:** the liveness lookup **at release time** (APPROVAL.md §3, condition 5). It asks the
job board's detail endpoint about each posting being released. It is independent of what produced the shortlist:
- it doesn't read the snapshot
- it doesn't read the proposal's own liveness facts
- it doesn't read my approval

It asks the source again, at the moment of acting.

**What I predict the gate does:**
- It answers **refuse**, names the closed posting, and releases **nothing**, not even the postings that are still live.
- The refusal is recorded in the gate log, with the lookup's real status.

**The trigger, on purpose (SEEDED):** after I approve the real 2026-12-10 proposal, the gate is run with one substitution. The
release-time lookup for Zoox "Software Engineer - Pipeline Infrastructure & Integration" (`lever:zoox:978e36ef…`) is sent to the URL
of the Zoox student Data Analyst posting (`lever:zoox:5e03b357…`), which has **really closed**: it answered 404 on 2026-12-06 and
2026-12-10. The check therefore makes a real request and gets a real 404. Only the choice of URL is staged. Its output goes under
`out/seeded/stale/`.

**The recovery, reviewed:**
1. The agent builds a recovery proposal without the closed posting. That gives it a new fingerprint, so my old yes cannot carry over.
2. I review it and approve it myself through the interactive command.
3. Only then does the gate release it.

**What would prove me wrong:**
- the gate releases anything
- it silently releases the other five postings
- the recovery proposal is released on my old approval

## 2. What happened

*(Filled in after the trigger.)*
