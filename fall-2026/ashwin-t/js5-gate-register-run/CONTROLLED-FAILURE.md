# The controlled failure

## Prediction (written before anything was triggered)

**Author:** Ashwin Thankachan. F1–F5 are my own words, typed in the Claude Code chat on 2026-12-13 shortly before
14:07 ET and pasted verbatim by Claude Code. They are committed before the trigger code exists and before the
supervised run. The question labels are Claude Code's.

**F1. The failure I expect.** I expect an approved Klaviyo posting to become unavailable before release while the saved proposal and approval fingerprint still match.

**F2. The independent check.** The independent pre-release availability check should catch it because it makes a separate per-job request instead of trusting the original collection or approval record.

**F3. How I trigger it.** I would deliberately simulate an HTTP 404 response for posting `8041054003` during the pre-release check, without changing the approved proposal. This must be labeled as a simulated failure and kept separate from live evidence.

**F4. Recovery and review.** The gate should block release, record the reason and require a fresh collection, updated proposal and new approval from me before proceeding.

**F5. Pass and fail.** A valid fingerprint alongside a failed availability check and blocked release would prove the protection worked in this scenario. If the posting is released despite the simulated 404, the check has failed.

## What happened (record written by Claude Code from the saved files; times UTC)

| Step | When | Who | Result | Record |
|---|---|---|---|---|
| Real proposal shown | 19:09:17 | Ashwin ran `gate show` | fingerprint `3236ffbc…`, approvable, expires 19:39:17 | `approvals/gate-log.jsonl`, `runs/2026-12-13T18-56-41Z-live/gate-proposal.md` |
| Real approval | 19:13:11 | statement by Ashwin; command run by Claude Code at his instruction | approved `3236ffbc…` | `approvals/gate-log.jsonl` |
| **SIMULATED** 404 trigger (F3) | 19:13:34 | Ashwin ran `failure-trigger` | fingerprint still matched the approval: **true**; pre-release recheck saw HTTP 404; release exit **2**, "changed ['availability']"; no released shortlist written; real gate log and run folder unchanged: **true**; caught: **true** | `failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json` |
| Recovery: fresh live collection (F4) | 19:14:09 | Ashwin ran `run` | exit 0, audit passed; klaviyo 126, hubspotjobs 51; 8041054003 kept, HTTP 200 | `runs/2026-12-13T19-14-09Z-live/` |
| Recovery: new proposal shown | 19:20:04, again 19:20:14 | Ashwin ran `gate show` twice | new fingerprint `fc3984e4…` (the old yes does not carry over)¹ | `approvals/gate-log.jsonl` |
| Recovery: new approval | 19:20:56 | statement by Ashwin; command run by Claude Code at his instruction | approved `fc3984e4…` | `approvals/gate-log.jsonl` |
| Recovery: live release (G1) | 19:21:31 | Ashwin ran `gate release` | per-job recheck HTTP 200, no field changed; 1 posting released | `runs/2026-12-13T19-14-09Z-live/released-shortlist.md`, `release-2026-12-13T19-21-31Z/` |

¹ **Correction (F10):** the fingerprint changed because the run ID is part of the scope; the posting's own fields
were identical in both runs. What happens when one posting changes is shown separately by the PLANTED change
demo on this run's copy (`evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json`, claim
C13). A real posting changing between approval and release was not observed (known gap).

Against the F5 pass condition: a valid fingerprint (true), a failed availability check (HTTP 404, simulated), and a
blocked release (exit 2, nothing written). ~~The check is the gate's per-job GET at release, which does not read the
collection's list response or the approval record (`agent5/gate.py`, `release`).~~

**Correction (review finding F9, ruled genuine by Ashwin):** the struck sentence overstated independence. What is
separate is the **fresh per-job request** at release: its answer comes from Greenhouse now, not from the collection.
But `release` does read the shared records: it rebuilds the proposal from the collection's raw list to compare
against, and reads the approval events from the gate log. Also, the original trigger counted any exit 2 as
"caught"; since `fix(js5): F9` it counts only a block by the availability recheck, and compares the real files by
hash. The saved trigger record above was made before that fix; its release result does show the block came from
`availability` (`release_result.changes`).

What this does not show: a real posting closing between approval and release (the 404 was simulated); a 404 on
the live pre-release check was never observed.

## My review of the recovery

My own words, typed in chat on 2026-12-13 shortly before 14:24 ET (the time of the commit that added this text) and pasted verbatim by Claude Code, after I had
read the trigger record and the released shortlist.

> The recovery followed my F4 plan: the simulated failure blocked release, a fresh collection generated a new fingerprint, and a new approval was required before release. The live recheck passed, but sponsorship remains unconfirmed. This demonstrates recovery for the tested failure, not every possible failure.

## Second controlled failure: the date boundary (real, not simulated)

### Prediction (written before anything was triggered)

**Author:** Ashwin Thankachan. My own words, typed in the Claude Code chat on 2026-12-13 after 19:00 ET and pasted
verbatim by Claude Code; committed before any run for this failure was started (see this commit's time). Claude
Code's question named the time ("a fresh live run started after 19:00 ET") and asked which rule catches it; it
did not give the answer. I asked for this prediction to be committed before the run is triggered.

> I expect a fresh run after 7 PM ET to have a December 14 UTC timestamp. The collection may succeed, but the gate should refuse approval if its date scope is based on UTC. My A1 scope rule should catch this. If the gate allows approval outside its configured date scope, the check has failed. However, December 13 is still the local date, so I would also check whether this exposes a timezone limitation.

### What happened (REAL, not simulated; record written by Claude Code from the saved files; times UTC)

Ashwin ran all three commands himself, in his own terminal, after the prediction above was committed (`c318ebd8`,
00:36:38Z) and with the liveness budget he approved (`15f0de2a`). Nothing was injected or planted. He later pasted
the approve step from his terminal (linked below); the saved files are the record, committed unchanged.

| Step | When | Who | Result | Record |
|---|---|---|---|---|
| Fresh live collection | 00:51:07–00:51:08 | Ashwin ran `run` | exit 0, audit passed; both boards observed `2026-12-14`; attempts 6/15 (2 collection, 2 liveness, 2 historical); filter kept 1 of 177 | `runs/2026-12-14T00-51-07Z-live/status.json`, [skip split](evidence/skip-split-2026-12-14T00-51-07Z-live.md) |
| Proposal shown | 00:51:24 | Ashwin ran `gate show` | **escalated** (exit 4): "outside the approved scope (A1/A4, F6): collected ['2026-12-14']"; no approvable proposal | `approvals/gate-log.jsonl` |
| Approval attempted | 00:52:17 | Ashwin ran `gate approve` at his terminal | **escalated**, nothing approved: "outside the approved scope (A1/A4); escalated to Ashwin Thankachan". The approve step is reached only after the 12-character prefix matched and `APPROVE` was typed (`agent5/gate.py`, `interactive_approve`) | `approvals/gate-log.jsonl` (`approver`: Ashwin Thankachan); his terminal excerpt, with the statement he typed: [output.txt](evidence/date-boundary-approve-terminal-2026-12-14T00-52Z/output.txt) |
| Release | — | not attempted | no approval exists for fingerprint `0f7178e4…`; nothing released | — |

Against the prediction: the run's timestamps are December 14 UTC (true); the collection succeeded (true); A1
refused approval (true, at both `show` and `approve`); approval outside the scope did not happen, so the check did
not fail by his stated condition. At 00:51Z it was 19:51 on December 13 in Boston, so the refusal comes from the
gate comparing a UTC date with `SCOPE_DATE = "2026-12-13"`; the gate states no timezone.

Two further facts from the record (Claude Code's reading, not rulings): `gate approve` asks for the name, prefix,
statement and `APPROVE` before it checks the scope, so the refusal arrives only after everything was typed; and the
refused event keeps the approver's name but not the typed statement or prefix.

### My review of the date-boundary failure

My own words, typed in chat on 2026-12-13 after the run (before this commit) and pasted verbatim by Claude Code.

> My prediction held. The collection completed successfully using 6 of 15 attempts, but the gate escalated the proposal because its UTC date was outside the approved scope. Even after I entered the correct name, fingerprint and confirmation, approval was refused.
>
> However, it was still December 13 in Boston. This exposed a limitation in how the gate handles timezones. I would explicitly define the approved timezone in future versions. I would not bypass the refusal or reuse an earlier approval to release this proposal.

At his request, recorded as a real date-boundary test, not a simulation.
