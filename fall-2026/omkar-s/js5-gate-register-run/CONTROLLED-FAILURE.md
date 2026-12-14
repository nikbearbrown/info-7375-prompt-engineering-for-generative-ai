# CONTROLLED-FAILURE.md: one failure, predicted, triggered, caught, recovered

Part A was written by Claude Code on 2026-12-12 and frozen before any gate code or run existed (`evidence/CONTROLLED-FAILURE-A-frozen.md`; its sha256 is in `evidence/TIMELINE.md`). Parts B–D are filled from the run's files after it happened.

## Part A: the prediction (frozen before the run)

**The failure I expect: a stale shortlist put to the gate as if it were today's.**

The agent re-proposes an old run's shortlist, built from memory and not from a fresh fetch, and stamps it with today's clock. The expiry rule (APPROVAL.md A4) trusts the observation times inside the proposal. If those times are wrong, the expiry rule passes a list that is weeks old. Omkar would then be asked to say yes to postings that no longer exist.

**How I trigger it on purpose:**
1. `python3 -m js5.proposal build --run ../js4-plan-evidence-memory/runs/2026-11-28T16-56-52Z-day1-seeded --plant stale-clock`. That run is JS4's day 1, which was SEEDED from board bytes saved on 2026-11-17.
2. `--plant stale-clock` is a planted bug. It rewrites every item's observation time to "now". The real builder uses the records' observed times. The plant exists only to stage this failure, and every proposal built with it is marked `"planted": "stale-clock"`.

**Input I know about in advance:** day 1 kept 7 postings. Two of them were confirmed HTTP 404 by JS4 on 2026-11-28:
- `greenhouse:klaviyo:7855793003`, day 1's top score, 11.25;
- `greenhouse:toast:8334794`.

**The independent check that should catch it:** A7, the recheck at gate time.
- For each Greenhouse and Lever item, it makes a fresh GET to the per-posting endpoint. That is a different endpoint from the board list that produced the shortlist.
- It does not read the proposal's own `liveness` fields or any clock in the proposal. It observes the employer's endpoint now.
- So it fails differently from the expiry rule, which trusts the proposal's own times.

**What I predict each mechanism does:**

| mechanism | predicted result on the planted proposal |
|---|---|
| A4 expiry | **fooled**: passes, because every observation says "now" |
| A3 fingerprint | passes: the file matches its own content. The fingerprint binds content, not freshness. *Second half of A3:* the file **disagrees** with the run's records, because the times were rewritten. I am not sure whether the re-derivation will flag the times. If the plant is applied inside the builder, re-derivation with the same plant matches. I predict **no flag**, and that is a gap |
| A7 recheck | **catches** it: HTTP 404 for 7855793003 and 8334794, so the verdict is **REFUSED**, naming both keys |
| Linear `0c7c2e26…` (Ashby) | recheck by list membership only. I predict it is still listed, because day 4 kept it |
| the other 4 (Klaviyo 8041054003, 8199437003, 7792539003, Spotify 9899871a…) | I predict live, because day 4 kept all four on 2026-12-06 |

**Without A7,** the gate would say DEFERRED (no decision yet). In other words, the stale list would have gone to Omkar for a yes.

**Recovery I expect:**
1. The stale proposal is refused and kept on file, not deleted.
2. A fresh proposal is built from a new live run (JS4 pipeline, day 5, today) without the plant.
3. Its recheck passes.
4. It waits as DEFERRED for **Omkar's** decision.

The plant is a flag and is not removed from the code. A test makes sure the builder without the plant uses the records' times. **Review of the recovery is Omkar's** (Part D). The agent does not review itself.

**What would prove me wrong:**
- the recheck returns 200 for 7855793003 or 8334794 (relisted);
- the network is down, so the recheck returns `unknown` and the verdict is DEFERRED, not REFUSED;
- the expiry rule catches it after all.

Any of these is recorded as it happens.

## Part B: the trigger and what the system reported

Run by Claude Code on 2026-12-12. It is the casebook entry of Chapter 15. Steps 1–2 below are Part A.

| # | casebook step | record |
|---:|---|---|
| 1 | prediction recorded before execution | Part A, frozen 2026-12-12T09:52:57Z. That was before `js5/` existed (`evidence/TIMELINE.md` row 3) |
| 2 | exact input and provenance | `../js4-plan-evidence-memory/runs/2026-11-28T16-56-52Z-day1-seeded/`: JS4's day 1, **SEEDED** from board bytes saved 2026-11-17T06:16:31Z. 7 kept postings |
| 3 | action | 09:58:36Z `python3 -m js5.proposal build --run <day 1> --plant stale-clock` built `proposals/…-stale-clock-997d5430aa705849.json`: 7 items, every observation stamped `2026-12-12T09:58:36Z`, `"planted": "stale-clock"` (`evidence/outputs/cf-1-build-planted.txt`) |
| 4 | what the system reported **without** the independent check | 09:58:39Z, `python3 -m js5.gate check <p>`, offline: **DEFERRED**. The only objections were "no decision" and "recheck not run". **The expiry rule did not fire.** Without A7, this weeks-old list would have gone to Omkar for a yes (`gate-log/997d5430aa705849-2026-12-12T09-58-39Z-check.json`) |

## Part C: the independent observation and the gap

| # | casebook step | record |
|---:|---|---|
| 5 | independently observed outcome | 09:58:39–40Z, `python3 -m js5.gate check <p> --live`: **REFUSED** (exit 10). The per-posting endpoints answered **HTTP 404** for 3 of 7: `greenhouse:klaviyo:7855793003`, `greenhouse:toast:8334794`, `lever:spotify:9899871a-…`. Ashby `linear:0c7c2e26-…` was still listed, but its content differed from the 2026-11-17 copy (DEFERRED). The other 3 Klaviyo postings were live with identical content (`gate-log/997d5430aa705849-2026-12-12T09-58-40Z-check-live.json`, `evidence/outputs/cf-2-check-planted.txt`) |
| 6 | the gap between report and evidence | the proposal said 7 postings were "listed" **today**. Of the 7: 3 no longer exist at the employer's endpoint, 1 had changed, and 3 were as stated. **The expiry rule (A4) was fooled; the recheck (A7) was not**, because A7 never reads the proposal's clock. It asks the employer's endpoint, by a different route from the board list that made the list |

**Prediction against observation** (Part A is frozen; nothing above it was edited):

| Part A predicted | observed | held? |
|---|---|---|
| A4 expiry fooled | passed: no A4 objection on the planted proposal | **held** |
| A3 file matches; re-derivation with the same plant matches, so **no flag** | no A3 objection | **held**, and it is a gap: re-derivation shares the builder's bug. A check run by the same code is not independent |
| A7 catches it: 404 for 7855793003 and 8334794, so REFUSED | 404 for both, REFUSED | **held** |
| Linear: still listed | listed, **but content changed** since 2026-11-17, so DEFERRED for that item | **partly**: I did not predict the content change |
| the other 4 live | 3 Klaviyo live; **Spotify 9899871a → 404** | **wrong for Spotify.** Day 4 kept it on 2026-12-06. On 2026-12-12 Spotify's whole Lever board answered 200 with **0 postings** (day 5, `runs/2026-12-12T09-57-52Z-day5-live/REPORT.md`). So "gone" here may mean "Spotify left this Lever board", not "the job closed". The recheck cannot tell these apart (REGISTER.md §4) |

**Control** (the same run, honest builder, 09:58:53Z, `evidence/outputs/cf-3-control-honest-day1.txt`):
- the proposal `1177d43a43b603d5` is born expired (`expires 2026-11-20T06:16:31Z`);
- the gate gives **REFUSED** by A7, the same 3 × 404, **and** DEFERRED by A4.

So without the plant, two independent rules object. With the plant, one does. The plant removed exactly the clock-based rule, which is what Part A predicted.

## Part D: recovery and review

| # | casebook step | record |
|---:|---|---|
| 7 | containment and recovery decision | **containment:** the stale proposal was refused, released nothing (at the time `approved/` did not exist; today it holds only the list released for `4aae…` after Omkar's yes), and stays on file. It is not deleted.<br>**recovery:** (a) the day-5 LIVE run (JS4 pipeline unchanged), which had started at 09:57:52Z as the day's ordinary run, 44 s before the planted proposal was built (09:58:36Z); the recovery reused its records rather than starting a new run; (b) 09:58:54Z, a proposal built from it without the plant: `a8be15725d69fa3d`, recheck 5/5 live, DEFERRED awaiting a decision (`evidence/outputs/cf-4-recovery-day5.txt`); (c) at about 10:01 the builder gained a field (the closed-text rule, APPROVAL.md §8). At 10:01:56Z the gate then **refused `a8be…` by A3**: it no longer matched what its run's records produce (`evidence/outputs/cf-5-rebuild-after-code-change.txt`). It was rebuilt as **`4aae4cb3bfe7fccc`**, recheck 5/5 live at 10:02:04Z, **DEFERRED: awaiting Omkar's decision**, expiring 2026-12-13T10:02:03Z. *(Update 2026-12-13: Omkar approved it at 07:44:32Z and the release passed at 07:45:17Z.)*<br>**kept on purpose:** the `--plant stale-clock` flag. The test `test_builder_uses_the_records_times_unless_the_plant_is_on` checks that the builder without it uses the records' times |
| 8 | remaining uncertainty | A7 cannot tell a closed job from a job that moved to another ATS (Spotify). The Ashby recheck is list membership only. Re-derivation (A3) shares the builder's code, so it would not catch a bug in the builder. One controlled failure, one day: it says nothing about how often lists go stale |

**The review of this recovery is not the agent's.** Claude Code built it, ran it and wrote it up, so it cannot be its reviewer.

**[Omkar] Review of the recovery** (Omkar's words, 2026-12-13):

| question | your answer |
|---|---|
| Did you read `evidence/outputs/cf-2-check-planted.txt` and open one of the 404 URLs yourself? Which, and what did you see? | I opened `https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7855793003` and saw a 404 / not found response from Greenhouse's per-posting API endpoint, matching what the live check reported. |
| Is "REFUSED, rebuild from a fresh run" the right recovery, or should a stale list be DEFERRED instead? | A list with 404 postings should be REFUSED (rebuild from a fresh run) rather than just deferred, because waiting won't bring back dead endpoints and approving a stale list with gone jobs defeats the point of checking liveness before release. |
| Spotify 9899871a: do you accept the "gone" verdict? | No—I don't take "gone" at face value when Spotify's Lever board returned 0 postings that day (after 110 earlier), because a board wipeout or feed change doesn't prove the role closed; it really only means "gone from Lever" right now. |
| Your decision on `4aae4cb3bfe7fccc` (`python3 -m js5.gate decide …`) and why | Before approving 4aae4cb3, I read the fact sheet for the 5 postings. I noticed the Android role, the 3+ years experience requirement, and the Toast contradictions, and I still approved all 5 because this is only a reading list for review—nothing gets applied for automatically, and I wanted to keep the software development roles together to look over. |
| Reviewed by, date | Omkar Salian, 2026-12-13 |

*Added by Claude Code, 2026-12-13:* Omkar reproduced the failure at his own terminal at 2026-12-13T21:50:19Z: REFUSED, the same 3 × 404, plus A3-records (the builder changed after this proposal was built) and A4-expiry (the planted clock itself expired at 09:58:36Z). Output: [`evidence/outputs/cf-omkar-reproduce-2026-12-13T21-50-19Z.txt`](evidence/outputs/cf-omkar-reproduce-2026-12-13T21-50-19Z.txt "says: Omkar reproduced the controlled failure"); TIMELINE row 15.
