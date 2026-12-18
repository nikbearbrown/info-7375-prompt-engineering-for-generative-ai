# Controlled failure — a stale shortlist presented as today's

## Prediction (written 2026-12-06, committed before the trigger and before today's live run)

*Drafted by Claude (Opus 5.5) on 2026-12-06, not by me, though it is written in the first person; committed in `9db43ff` before the trigger. The second controlled failure below is the one whose prediction is mine.*

**The failure I expect.** Someone (me, tired) takes the Nov 30 shortlist, which was built, verified and fingerprinted six days ago, and treats it as today's list. They put an old yes on it, or approve it again without looking. The agent's own checks will not object: `python3 -m agent.verify out/run-20261130-044309Z` re-derives every claim from the **same saved files**, so it will still say 123/123. Saved data cannot know it has gone stale.

**What I expect to be wrong today.** At least one of the 14 proposed items (both batches) is gone (404) or has different text. Basis: in the 6.4 days between Nov 23 and Nov 30, 5 of the 20 postings I checked were gone (`../js4-plan-evidence-memory/out/two-day-diff.md`). This is a prediction and it can fail. If all 14 are live and unchanged, I will say so, and the only thing that refuses the old list is the expiry.

**The independent check that should catch it.** P9, the recheck (`agent/recheck.py`): a fresh GET of each item's own API page, made **today**. It compares status and a hash of today's text with the proposal. It reads a different request, made at a different time, from what the proposal and `agent.verify` read. The expiry (P3) also refuses the old list, but expiry only knows the date. P9 is the check that knows **what** changed.

**The control.** The same recheck on today's freshly built proposal (batch 1), run right after today's board fetch, should find **0 gone and 0 changed**. If it finds changes on a list fetched minutes earlier, the check is noisy (for example the single-posting API formats text differently from the board list), and a catch on the old list proves nothing.

**The trigger (on purpose).** A **simulated** approval of the Nov 30 batch 1 (approver `atharva`, time Nov 30 05:10 UTC, `"simulated": true`, kept in `out/controlled-failure/`), presented to the gate today with `--accept-simulated`. That flag means the gate tests the staleness, not the approval's authenticity. Then I run the recheck of both Nov 30 batches (14 GETs) and ask the gate again.

**Recovery with review.** Do not edit the old list. Build a new proposal from today's live run, recheck it, and put batch 1 in front of a person (me) through `agent.approve`. Only that person's yes, on the new fingerprint, can produce an `APPROVED` batch.

---

## What happened

*Added after the trigger. Nothing below was known when the prediction above was committed.*

All times UTC, 2026-12-07 (evening of Dec 6 in Boston). Every line below comes from a file in this folder.

| Time | Step | Result | Record |
| :--- | :--- | :--- | :--- |
| 04:54:10 | Day 3 **live** run (3 board GETs, 20 liveness GETs) | 422 postings, 55 new, 1 relisted, 33 not listed; liveness 16 live, 4 gone; **verify WITHHELD (2 of 151 fail)** | `out/run-20261207-045410Z/run.json`, `verify.json` |
| 04:54:57 | Today's proposal | 18 items in 3 batches (8, 8, 2); 2 held ESCALATED (citizenship restriction); skip rate 95.7% | `out/run-20261207-045410Z/proposal.json` |
| 04:55:03 | **Control:** recheck of today's batch 1 | 8 of 8 live, **0 text changes** | `out/run-20261207-045410Z/recheck-20261207-045503Z.jsonl` |
| 04:55:03 | Gate on today's batch 1 | `REFUSED` by P8 (the run's own verification is WITHHELD) | `out/run-20261207-045410Z/gate-decisions.jsonl` line 1 |
| 04:55:15 | **Trigger:** Nov 30 proposal + simulated Nov 30 yes, today's clock, before any recheck | `REFUSED`: P3 expiry. P9: no recheck yet. The agent's own check, `agent.verify out/run-20261130-044309Z`, run a moment earlier: **123/123 pass** | `out/controlled-failure/`, `out/run-20261130-044309Z/gate-decisions.jsonl` lines 1–2 |
| 04:55:31–35 | Recheck of all 14 Nov 30 items, gate again | **14 of 14 live, 0 text changes.** `REFUSED` by P3 only | `out/run-20261130-044309Z/recheck-20261207-04553*.jsonl`, `gate-decisions.jsonl` lines 3–4 |
| 04:55:45 | The Nov 30 yes presented to **today's** batch 1 | `REFUSED`: P2 (fingerprint `cd0fe110a1ae` ≠ `480573eeaf24`), P3, P4 (scope is a different run), P5 (**`affirm:8207833003` was never reviewed: it is new today**), P8 | `out/run-20261207-045410Z/gate-decisions.jsonl` line 2 |

### Judged against the prediction

- **The agent's own checks would not object: confirmed.** `agent.verify` passed the six-day-old run 123/123 today.
- **"At least one of the 14 items is gone or changed": wrong.** All 14 were live with the same text after 6.5 days. My basis, 5 of 20 gone in November, came from postings that had already **dropped off the list**. That is a biased sample. Shortlisted postings that were still listed turned out much more stable. P9 therefore caught nothing on the stale list because there was nothing to catch. The content check was exercised only by the seeded demo (`out/gate-demo/demo.md`, one planted edit) and by the tests.
- **What actually stopped the stale list:** P3 (expiry) on the old proposal. When the old yes was put on today's list: P2 (fingerprint), P4 (scope) and P5, which named the one posting the old yes never covered. None of these reads the saved Nov 30 files to decide, so all are independent of `agent.verify`.
- **Control: passed.** 0 changes on a list fetched 53 seconds earlier, so the recheck is not noisy on unchanged postings (also `tests/test_js5.py::RecheckNormalisation`).

### An unplanned failure on the way, and how it was caught

The live run itself was **WITHHELD**. `affirm:8012584003` was listed on Nov 23, absent and **404 on Nov 30** (it is one of my five "dead" evaluation rows), and **listed again on Dec 7**. The memory diff called it `relisted`. JS4's `verify.py` recounted only one run back and set relisted to 0 by design ("a nonzero claim fails here on purpose"). It therefore failed `count:new` (55 vs 56) and `count:relisted` (1 vs 0). The gate refused the batch on P8. **Nothing from this run could reach an approval while its own verification disagreed with it.**

Recovery, in commits:

1. `f7e8c9c`: the run and the refusal, committed as they happened.
2. `40d7375`: three tests from the real Nov 23 / Nov 30 / Dec 7 files, committed before the fix (2 failing).
3. `1b27160`: verify v1.4 recounts against every earlier run in memory. `agent.verify --reverify` writes `reverify-v1.4.json` **next to** the untouched `verify.json` (151/151). Gate v1.1 uses the re-verification when present. Today's batch 1 moved from `REFUSED` to `DEFERRED: no approval yet` (`gate-decisions.jsonl` line 3, 04:56:40).

**Reviewed by:** Claude wrote and ran the fix. I read the diff on 2026-12-07 and **accepted it with a reservation**: P8 trusts `reverify-v1.4.json` by file name, without provenance or a run-hash check (`SIGNOFF.md` > Not checked #4).

Two lessons. "Dead" is a date, not a property: a 404 posting came back within a week. And the evaluation set's dead rows go stale the same way the shortlist does.

### Recovery of the stale list, with review

The old list is not edited or re-approved. Today's proposal (`out/run-20261207-045410Z/proposal.json`, batch 1 `480573eeaf24…`) was rechecked (8/8 live, unchanged) and now waits for a person:

```bash
python3 -m agent.approve out/run-20261207-045410Z --batch 1 --approver atharva
python3 -m agent.gate out/run-20261207-045410Z --batch 1
```

**Status: done.** On 2026-12-07 I opened all 8 postings and approved the batch with `agent.approve` (05:56:59 UTC, 8 of 8 reviewed). The gate decided `APPROVED` at 05:57:41 UTC and wrote `approved/480573eeaf24….json`. The approved file holds the items as rebuilt from the raw files. The agent did nothing further; applying, if I choose to, is mine to do by hand.

### Corrections after the review (2026-12-07, reviewer findings 2 and 3)

- **The check I predicted on could not have fired as committed.** P9 in gate v1.0 (`d44f6b1`) kept only rechecks made before expiry, so it would have thrown away any recheck of an already-expired list. The v1.1 change was committed in `f7e8c9c`, the **same commit** as the trigger outputs. The rows at 04:55:31/35 (`gate-decisions.jsonl` lines 3–4) were decided by v1.1. So the planned trigger was judged by a rule changed mid-run, and the prediction's "independent check" was never able to judge the stale list as written. That P9 found nothing does not show that P9 works on stale lists. It shows only that v1.1 found nothing to report. Gate decisions record their version from v1.2 on (`gate_version`).
- **"Built, verified and fingerprinted six days ago" was not true of the file used.** The prediction describes the Nov 30 shortlist. The proposal file used in the trigger (`out/controlled-failure/proposal-nov30.json`) was **built on Dec 7** from the saved Nov 30 run, with a **simulated** creation time of Nov 30 05:00 UTC. It is now labeled in `out/controlled-failure/LABEL.md`, and `agent.propose --created-at` now writes such a label into the file. The Nov 30 run itself, and its 123/123 verification, are real.

---

# Second controlled failure: my own prediction (reviewer finding 4)

*The slot below is set up by Claude on 2026-12-11. The prediction must be written by me, Atharva, in my own words, and **committed before running any trigger command**. Claude has not run the trigger.*

**Setup (no network):** `out/finding4/persona-us-citizen.json` is a **synthetic** copy of the Sam Rivera persona with `work_authorization: "US citizen"`. With that persona, `robinhood:8385931` ("restricted to US citizens or lawful permanent residents") is no longer held, and it lands in batch 1. The trigger builds that proposal, gives it a **simulated** approval, and asks the gate twice about the same batch and the same approval: once with the committed persona (authorization `not stated`) and once with the US-citizen file.

## My prediction (written by me, date: 2026-12-11)

**What I expect the gate to decide in each run, and why:**

> Both Run A (authorization `"not stated"`) and Run B (`"US citizen"`) will likely be `APPROVED`, because the batch fingerprint and approval record bind the job items and approver rather than hashing `persona.json`, and the gate has no policy rule blocking or re-gating on a persona authorization change. (Note: if your `gate.py` includes an explicit authorization check `P*`, Run A would be `REFUSED` while Run B is `APPROVED`.)

**Which check, if any, I expect to catch it, and whether that check is independent:**

> Nothing in the current gate checks will catch the persona swap, because `fingerprint` covers the proposal batch items and `find_approval` matches on run/batch/fingerprint—not the persona file's `authorization` field.

**What would prove my prediction wrong:**

> I'm wrong if Run A is `REFUSED` (or `DEFERRED`) while Run B is `APPROVED`, or if either run fails a gate policy check (`P1`–`P8`) triggered by `persona.authorization` or a fingerprint mismatch.

## Trigger (run only after the prediction above is committed)

From this folder. The creation time, approval time and clock are **simulated**, set inside the Dec 7 window so that the 04:55:03 recheck counts.

```bash
python3 -m agent.propose out/run-20261207-045410Z --persona out/finding4/persona-us-citizen.json --created-at 2026-12-07T04:55:00Z --out out/finding4/proposal.json
```

```bash
python3 -m agent.approve out/run-20261207-045410Z --proposal out/finding4/proposal.json --batch 1 --approver atharva --simulated --yes-all --decision approve --at 2026-12-07T05:10:00Z --file out/finding4/approvals-simulated.jsonl
```

Run A, with the committed persona:

```bash
python3 -m agent.gate out/run-20261207-045410Z --proposal out/finding4/proposal.json --batch 1 --approval-file out/finding4/approvals-simulated.jsonl --accept-simulated --now 2026-12-07T06:00:00Z
```

Run B, the same batch and approval, with the US-citizen persona:

```bash
python3 -m agent.gate out/run-20261207-045410Z --proposal out/finding4/proposal.json --batch 1 --approval-file out/finding4/approvals-simulated.jsonl --accept-simulated --now 2026-12-07T06:00:00Z --persona out/finding4/persona-us-citizen.json
```

## What happened (filled in after the trigger, from the output)

Triggered 2026-12-11 by me, in the order above, after the prediction was committed (`ff018a1`). The outputs below are verbatim. The decisions are also logged in `out/run-20261207-045410Z/gate-decisions.jsonl` (the last four lines). The approval step and runs A and B were each run twice, with the same results both times (ESCALATED, DEFERRED), so `out/finding4/approvals-simulated.jsonl` holds two identical simulated approval lines.

Step 1 (the proposal with the US-citizen persona): `held 0`. `robinhood:8385931` is item 8 of batch 1 (`64f159de9d54`), and `robinhood:8355577` is in batch 3. The real proposal held both as ESCALATED.

**Run A** (committed persona, authorization `not stated`):

```
batch 1 [64f159de9d54]: ESCALATED [SIMULATED APPROVAL, judged only because of --accept-simulated] [CLOCK OVERRIDDEN: 2026-12-07T06:00:00Z]
  P10 ESCALATED robinhood:8385931: posting states a citizenship or clearance restriction; persona work authorization is 'not stated'. Eligibility is a fact about the applicant: ask the applicant (for visa questions, an international student office or an immigration attorney), not the agent — "restricted to US citizens or lawful permanent residents"
   P9 DEFERRED  affirm:7819445003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8016866003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8032173003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8196112003: no recheck made after the proposal was built
   P9 DEFERRED  robinhood:8385931: no recheck made after the proposal was built
```

**Run B** (same batch, same simulated approval, `--persona out/finding4/persona-us-citizen.json`):

```
batch 1 [64f159de9d54]: DEFERRED [SIMULATED APPROVAL, judged only because of --accept-simulated] [CLOCK OVERRIDDEN: 2026-12-07T06:00:00Z]
   P9 DEFERRED  affirm:7819445003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8016866003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8032173003: no recheck made after the proposal was built
   P9 DEFERRED  affirm:8196112003: no recheck made after the proposal was built
   P9 DEFERRED  robinhood:8385931: no recheck made after the proposal was built
```

**A setup error (Claude's, noted by Claude).** The P9 lines for the four Affirm items are an artifact of the trigger. I gave a simulated creation time of `04:55:00`, but those four were rechecked at `04:54:57`–`04:54:59` (`recheck-20261207-045503Z.jsonl`). The gate rightly ignores rechecks made before the proposal. `04:54:00` would have avoided it. The P9 line for `robinhood:8385931` is real: it was never rechecked. So neither run could reach APPROVED. What the trigger does show is P10 present in A and absent in B, with everything else identical.

**My reading (my words):**

*Written 2026-12-11.*

> I predicted both runs would be APPROVED, but Run A came back ESCALATED because P10 flagged that the persona's work authorization was "not stated" on a posting requiring citizenship (even though P9 also deferred five items without rechecks, escalation takes priority). Run B came back DEFERRED: switching the persona cleared P10, and the only thing still blocking it was P9 because five items had no recheck after the proposal was built from the created-at setup mistake. What held from my prediction is that nothing caught the persona swap itself—the approval record still matched the batch fingerprint cleanly. Because the gate reads --persona when it runs instead of locking it into the approval, Run B would have gone straight to APPROVED if those rechecks had been in place.

## Recovery, my decision

*Written 2026-12-11.* Decision: **leave it as a stated limit** (finding 4 is not fixed).

> I'm leaving the persona-unbound fingerprint as a stated boundary limit instead of patching the code right now, because P10 still caught the authorization mismatch at run time, the persona file is only set by me locally, and keeping the code frozen avoids re-opening the verified test suite right before Sunday's deadline.
