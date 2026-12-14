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

