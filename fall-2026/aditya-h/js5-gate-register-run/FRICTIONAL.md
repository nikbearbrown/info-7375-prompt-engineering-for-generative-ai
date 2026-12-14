# FRICTIONAL — what I tried and what happened

**About this log:** Claude Code drafted Part 1 on 2026-12-13 from the session. Each row points to a commit or file. Part 2 is mine.

## Part 1 — Log

| # | what was tried | what happened | checked / changed / learned | trace |
|---|---|---|---|---|
| 1 | Started JS5 at 19:16 EST on the due date | Everything had to fit in about 4.5 hours | — | — |
| 2 | Writing the gate's triage | A test caught that splitting sentences at `;` let an injected "we sponsor visas" escape its "ignore all previous instructions" marker | Fixed before any run. This was the one constructed attack that worked, briefly. | `96ce621d` |
| 3 | Controlled failure, attempt 1 | All 7 stale postings were still live, so **my prediction wasn't triggered** | Recorded, not hidden. Attempt 2 used the full Dec 6 shortlist (65) and found 6 dead; the audit rightly noted the proposal was enlarged after the miss | `runs/controlled-failure-attempt*/` |
| 4 | Three bugs of Claude Code's during the run | (a) a **120 MB** commit (raw responses kept for liveness-only fetches); (b) **zsh arrays start at 1**, so the first approval recording was malformed (the gate *refused* it, nothing was written); (c) `act` crashed on a **relative path** before any decision | I asked "why are we running into so many failures"; Claude Code separated its own bugs from the deliberate failures. **Fixed with regression tests and an offline end-to-end test.** The unpushed commit was cut from 120 MB to 42 MB. `runs/` is now about 82 MB in total, after the recovery collection. | `6c4fe1fe`, `052a5fec` |
| 5 | I approved #6 although it was flagged escalate | Gate v1 allowed it | The audit called this finding 1, and I judged it genuine. Gate v2 now blocks an approve on an escalated item | `b18db0f8` |
| 6 | Independent audit | 10 findings. **The most serious ones I hadn't predicted:** the sponsorship "yes" is boilerplate ("We do sponsor visas! However … not for every role"); the controlled failure's check wasn't isolated; C6 and C7 were true by construction | I judged 8 genuine, 2 false positive. Gate v2 and evaluation set v2 followed, test-first. **v1 had been fooled by 5 real Anthropic postings.** | `packet/09-audit-note.md` |
| 7 | Gate v2 | The end-to-end test caught a v2 bug: approvals are stored to the second, proposals to the microsecond, so a valid approval looked "earlier than its proposal" | Fixed. The offline chain test paid for itself within the hour | `b18db0f8` |
| 8 | Re-checking my v1 approval under v2 | v2 blocked #6, **but still passed the 4 Anthropic items**, because the gate trusts the triage stored in the proposal | **Unresolved:** no re-triage at act time. The safe path was to re-propose under v2 | `reopened-under-v2.json` |
| 9 | Recovery under v2 | All 6 were escalated; I refused 1, deferred 1 and escalated 4; the gate approved nothing | This is the honest result: today no posting can be acted on without someone answering the sponsorship question | `runs/20261214T003751Z/` |
| 10 | Packet links | `linkcheck.py` caught a link claiming APPROVAL.md says "A fingerprint" (it doesn't, in those words) | Fixed. 37/37 now verified | `235a1145` |

### Unresolved
- No re-triage at act time.
- An approval can't be proven human from the repo alone.
- Liveness shares a parser with the proposal.
- Site terms aren't reviewed in detail.
- The escalated items are still open: nobody has asked the recruiters.
- The v2 act record (`runs/20261214T003751Z/act-proposal-batch1.json`) stores absolute local paths (`/Users/…`), written before the final path fix. I left it unaltered as run evidence.

## Part 2 — My reflections (Aditya)

*Written by Aditya and pasted into chat on 2026-12-13; transcribed verbatim.*

One of my biggest learnings from this assignment was how easily passing tests can give a false sense of confidence. I was initially frustrated with the number of errors Claude was running into, but the independent audit helped identify issues that neither Claude nor I had initially considered. The stricter gate approving zero postings also made me realize that a responsible agent doesn't necessarily have to produce a positive outcome every time. I would rather have an agent that admits uncertainty than one that gives me results just for the sake of it.
