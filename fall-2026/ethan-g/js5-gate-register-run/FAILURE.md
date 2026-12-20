# FAILURE.md — the controlled failures

Ethan Gomes · INFO 7375 · the first on 2026-12-10 (§1–§3), the second on 2026-12-12 (§4–§5)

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
- what happens to an escalated posting: the 2 Samsara postings were escalated only under the v1.0 rules, and v1.1 released them with
  their sponsorship shown as unclear, so no escalation has ever been answered on a real posting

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

## 5. What happened (2026-12-12), against my prediction

| Step | When (UTC) | Record |
|---|---|---|
| A fresh snapshot and proposal `68b1cf50…`: the same 8 postings as the final 2026-12-10 release | 22:28:33 | `snapshot/2026-12-12/`, `out/2026-12-12/proposal.json` |
| My approval, in my own terminal | 22:30:08 | `out/2026-12-12/approvals.jsonl` |
| **The trigger (SEEDED):** `greenhouse:samsara:7922530` looked up with a 0.001 s timeout | 22:30:25 | `out/seeded/timeout/gate_log.jsonl`, `lookups_release.jsonl` |
| **My recovery:** the gate re-run without the SEEDED option, by me in my own terminal | 22:39:06 | `out/2026-12-12/gate_log.jsonl`, `lookups_release.jsonl`, `approved_shortlist_68b1cf50.md` |

**My comparison, line by line:**

| My prediction | Where I looked | Held, didn't hold, or partly? Why? |
|---|---|---|
| The gate answers defer | the trigger's gate log: answer | Held. out/seeded/timeout/gate_log.jsonl records "answer": "defer" at 22:30:25 UTC. That was 17 seconds after my approval at 22:30:08, on the same proposal (68b1cf50…). |
| The reason reads like "liveness cannot tell for: <key>; look again later" | the trigger's gate log: reasons | Held, word for word. The reason is "liveness cannot tell for: greenhouse:samsara:7922530; look again later". |
| It releases nothing, not even the 200s, and writes no approved_shortlist | released, and the files in out/seeded/timeout/ | Held. "released": [], although the other 7 postings answered 200 in the same run. out/seeded/timeout/ holds only gate_log.jsonl and lookups_release.jsonl, and no approved_shortlist_*.md. |
| A SEEDED line, then status null and outcome "cannot tell" | the trigger's lookups_release.jsonl | Held. The first line is the SEEDED note: "looked up with a timeout of 0.001 s instead of the normal one". The next record for greenhouse:samsara:7922530 has "status": null, "body_sha256": null and "outcome": "cannot tell". The gate log also records "seeded_timeout": {"greenhouse:samsara:7922530": 0.001}. |
| 3 timeouts: the first try plus 2 retries, with waits of 2 s and 4 s | the three attempts: their outcome and their times | **Partly held.** There were 3 attempts at 17:30:25, 17:30:27 and 17:30:31 Eastern, so the waits were 2 s and 4 s, as JS2's retry rule says. But each attempt is labeled "connection", not "timeout". My fetcher (jsagent/net.py:96) labels a failure "timeout" only if it is a TimeoutError. On the Python I run (3.9.6), a socket timeout is not a TimeoutError, so real timeouts are recorded as "connection". The gate behaved the same either way, because both kinds are retried and both end as "cannot tell". But the record can't show that these were timeouts. I didn't predict this bug. |
| Not marked gone; approvals.jsonl unchanged | per_posting, and the sha256 before and after | Held. per_posting shows greenhouse:samsara:7922530: "cannot tell", not "gone", and the other 7 are "live". out/2026-12-12/approvals.jsonl is the same git blob (43ff0eb8…) at my approval commit b12a728, after the trigger fa79494, and after the recovery 7b2abb7. It still holds one line, and its sha256 is 0d3f2a4a…. The trigger wrote nothing to it. |
| Recovery: same fingerprint, the same yes still counts, no new approval | my recovery's gate log and approvals file | Held. I re-ran the gate without the SEEDED option at 22:39:06 UTC, about 9 minutes after the deferral and well inside the 48 hours. out/2026-12-12/gate_log.jsonl shows the same fingerprint, 68b1cf50…. The approvals file still has only my one approval from 22:30:08; I didn't enter a new one. |
| If every posting answers 200, the gate releases | my terminal output | Held. My recovery release is recorded as "answer": "release" with all 8 postings released and "reasons": []. out/2026-12-12/lookups_release.jsonl shows status 200 for all 8, including greenhouse:samsara:7922530. The gate wrote out/2026-12-12/approved_shortlist_68b1cf50.md. |
| Proved wrong if: something is released during the deferral | the trigger's released | Didn't happen. The trigger's released is empty. |
| Proved wrong if: refused, or marked gone or dead | the trigger's answer and per_posting | Didn't happen. The answer was "defer", not "refuse". The posting is "cannot tell" in per_posting, and nothing in the trigger's records calls it gone or dead. |
| Proved wrong if: the retry is refused as "a different proposal" or needs a new approval | my recovery | Didn't happen. The recovery released on the same fingerprint and the same approval, with no reasons and no new approval. |

**What I didn't predict:** the timeout label (the "3 timeouts" row above).

**Checked by Claude:** a local reproduction on `/usr/bin/python3` 3.9.6, with no network, confirms the cause. A 0.001 s timeout raises
`socket.timeout`, which is not a `TimeoutError` on this Python, so `jsagent/net.py` records it as "connection".

**Fixed afterwards (my decision):** test first (`e8d739b`), then the fix in `jsagent/net.py` (`9d1ecdb`). The same SEEDED trigger, run
again, recorded all 3 attempts as "timeout" and still deferred (`out/seeded/timeout_after_fix/`). The records above are left as they
were written.

**What this does not show:**
- a board timing out on its own; only the timeout value was staged, although the requests, the timeouts and the retries were real
- what happens after 48 hours: my recovery came about 9 minutes after the deferral
