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

## 2. What happened (2026-12-10)

This ran on the first proposal, under the v1.0 gate rules. The rules changed afterwards (APPROVAL.md v1.1, sponsorship never blocks), but
the check this failure tested, the liveness lookup at release time, is the same in both.

| Step | Record | Result |
|---|---|---|
| **1. My approval** of the real proposal (`c38df52e…`) | `out/2026-12-10/approvals.jsonl` (19:28:10 UTC, interactive, Ethan Gomes) | Approved |
| **2. The real release** | `out/2026-12-10/gate_log.jsonl`, `approved_shortlist_c38df52e.md` | All 6 answered 200 at release, and 6 were released. The 2 Samsara postings were held back as escalated |
| **3. The trigger** (SEEDED) | `out/seeded/stale/gate_log.jsonl`, `lookups_release.jsonl` | The release-time lookup for `lever:zoox:978e36ef…` went to `api.lever.co/v0/postings/zoox/5e03b357…` and got a **real 404**. The gate answered **refuse**: "posting(s) gone since the approval: lever:zoox:978e36ef…". It released **nothing**, although the other 5 answered 200 |
| **4. Recovery proposal** | `scripts/js5_recover.py`, `out/seeded/stale/recovery_proposal.json` | The Zoox posting moved to "skipped: dead at release". 5 postings for review; new fingerprint `a91a40ca…` |
| **5. The old yes on the recovery** | `out/seeded/stale/gate_log.jsonl` | **Refused:** "the approval on record is for a different proposal" |
| **6. My review** of the recovery | `out/seeded/stale/approvals.jsonl` (19:30:35 UTC, interactive, Ethan Gomes) | I approved the 5 |
| **7. The recovery release** | `out/seeded/stale/approved_shortlist_a91a40ca.md` | All 5 answered 200 at release, and 5 were released. Samsara is still held back |

**Against my prediction:** every point held. The gate refused, named the posting, released nothing, and logged the real 404. The
recovery needed my new approval, because the old one was refused on it. None of the "would prove me wrong" cases happened.

**What I didn't predict:**
- **The demonstration itself exposed two bugs in the gate script.** It crashed on a proposal path and on an output folder given
  relative to the repo. The first crash happened before anything was written. The second came after the release had been logged and
  the file written, on the final print line. Both were fixed.
- **My review of the recovery was quick.** The timestamps show at most 1 minute 26 seconds between the recovery proposal being built
  (19:29:09 UTC) and my approval (19:30:35), against about 6 minutes for the first proposal (19:22:15 to 19:28:10). The recovery is
  only as careful as the person approving it, and a quick yes is still a yes. Nothing in the gate can tell a careful review from a
  hurried one.

**What this does not show:**
- a posting closing on its own; the 404 came from a substituted URL, even though the request and the 404 were real
- what happens to the 2 escalated Samsara postings, which still wait for an answer that only the employer or an advisor can give

## 3. What the review found in these records (AUDIT.md)

- **When the prediction was written:**
  - it was committed at 14:23:37 ET (`ec7f8d8`), after the proposal run of 14:22 ET
  - it quotes that run's 404 for the student posting, which JS4 had already found gone on 2026-12-06
  - it came before the trigger, the approval and the release

  So it was written before the failure was run, but not before every run of the day.
- **A staged fact in a record.** `out/seeded/stale/recovery_proposal.json` says the Zoox posting was "dead at release … (404)". That
  is what the gate saw in the SEEDED trigger, not a fact about the posting: the posting was live, and answered 200 at both later
  releases.
- **An unlabeled seeded file.** `out/seeded/stale/approved_shortlist_a91a40ca.md` does not say SEEDED, although its folder and
  proposal do. Releases from a SEEDED proposal are labeled from now on (`tests/test_js5_release.py`). This file is left as it was
  written.

## 4. A second controlled failure: the prediction (written by me, before the trigger)

**The failure I expect:**
At release time, the job board doesn't answer one of the lookups: the request times out. If the gate treats "no answer" as "still live", it releases a posting nobody checked. If it treats "no answer" as "gone", it drops a job that may be fine.

**Why I expect it:**
Greenhouse and Lever are outside my control, and JS2's retry rule exists because boards do time out and return 429 or 5xx. Every liveness lookup in my out/ records so far answered 200 or 404. So the gate's "not yet" answer has never happened on a real request; only a unit test has exercised it (test_cannot_tell_defers). The closest real case was Spotify's board, which answered 200 with an empty list: it looked healthy but told me nothing.

**The check that should catch it:**
The release-time liveness lookup and the way it classifies answers (APPROVAL.md §3, condition 5, and §4). Only 200 counts as live and only 404 counts as gone. A timeout, a 429 or a 5xx counts as "cannot tell", after JS2's retry rule has run. It is independent of what goes wrong:

- it doesn't read the proposal's own liveness fact, which said "live" when the proposal was built
- it doesn't read the snapshot
- it doesn't read my approval

It asks the source again and accepts only a real answer.

**What I predict the agent does:**

- The gate answers defer, not release and not refuse.
- The reason in gate_log.jsonl reads like: "liveness cannot tell for: <key>; look again later".
- It releases nothing, not even the postings that answered 200, and writes no approved_shortlist_*.md.
- In lookups_release.jsonl, the timed-out posting has a SEEDED line, then a record with status null and outcome "cannot tell". Its attempts list shows 3 timeouts: the first try plus JS2's 2 retries, with waits of 2 s and 4 s.
- The posting is not marked gone, and approvals.jsonl is unchanged.

**The trigger, on purpose:**
After I approve a fresh proposal from a new snapshot (my v1.5 approval has expired), the gate runs with one SEEDED change: the lookup for one shortlisted posting uses a timeout far too short to answer (0.001 s). Everything else is real:

- the request really goes to the real allow-listed endpoint
- the timeout is a real timeout
- the retries really happen

Only the timeout value is staged. It is set through a SEEDED option on the gate script, which I build test-first before the trigger. The SEEDED option is recorded in the gate log and the lookups file, and the output goes under out/seeded/timeout/.

**The recovery:**

- I read the defer record and confirm which posting couldn't be checked and why.
- Later, within the 48 hours my approval lasts, I run the gate again without the SEEDED option.
- The proposal hasn't changed, so its fingerprint is the same and my approval still counts. A "not yet" should not use up a yes. No new approval is needed, and nobody else has to approve anything.
- If every posting now answers 200, the gate releases. If the posting now answers 404, the gate refuses and I follow the §1 recovery: a recovery proposal and a new approval from me.
- If I retry only after the 48 hours have passed, the gate refuses with "the approval expired", and I need a new snapshot, proposal and approval.

**What would prove me wrong:**

- The gate releases anything during the deferral, including the postings that answered 200.
- The gate answers refuse, or any record marks the timed-out posting as gone or dead. That would mean "no answer" was treated as "no".
- The retry without the SEEDED option is refused as "a different proposal", or needs a new approval, even though nothing in the proposal changed.
