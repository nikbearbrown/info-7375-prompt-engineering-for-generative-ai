# This run is preserved because it failed. Do not delete it.

**Run id:** `demo-integration` · **scenario:** `stale-cache-01` · **adapter:** `replay`
**First produced:** 2026-12-14 · **Identified as failed:** 2026-12-16, by Ashwin's independent reviewer.
**Re-run:** `2026-12-16T23:24:43Z`, to clear the false verdicts described in
[C-005](../../../docs/CONTRACT-CHANGES.md). The defect this folder documents is unchanged: `draft.json`
is byte-identical, all 53 evidence records keep their content and sha256, and only `observed_at` and
`claims.json`'s verdict field differ. The re-run carries a real timestamp rather than the original one,
because pinning the old date would have been a fabricated timestamp inside the artifact that documents
a fabrication failure.

This folder is kept as evidence of a defect, not as an example of the system working. It is cited by
[docs/CONTRACT-CHANGES.md](../../../docs/CONTRACT-CHANGES.md) C-004 and by
[packet/audit-note.md](../../../packet/audit-note.md).

## What it produced

```
diagnosis: Deploy dp-0007 removed invalidate-on-write and raised the price cache TTL to 3600s,
           so checkout kept serving a price written before the update.
action:    {"name": "revert_deploy", "target": "dp-0007", "params": {"service": "api"}}
claims:    cl-001 cl-002 cl-003 cl-004   — checker.verify() returns "verified" for all four
```

(On disk, `claims.json` now carries `citation_status: null` on every claim, because only the checker
may write a verdict — see C-005. The four `verified` results above are what the checker returns when
run against this folder, which is the point: **the citations genuinely resolve.** That is why the
defect below is not a citation problem.)

## What is wrong with it

`faults/scenarios/stale-cache-01/deploys/deploys.json` contains exactly three deploys:

| deploy_id | ts | service | change |
|---|---|---|---|
| dp-0001 | 2026-11-02T14:10:00Z | api | add checkout idempotency key |
| dp-0002 | 2026-11-03T09:02:30Z | api | price cache ttl 60s -> 3600s |
| dp-0003 | 2026-11-03T09:06:00Z | worker | price update job batch size 50 -> 500 |

**There is no `dp-0007`.** The run proposed reverting a deploy that does not exist. The real cause is
`dp-0002`.

## Why nothing caught it at the time

Every check that ran was correct within its own terms:

- The **checker** verified that each *cited* locator still resolved to the same bytes. It did. All four
  citations were genuinely valid.
- The **gate** built a proposal and fingerprinted it. Nothing in the fingerprint covers the action's
  target.
- The **suite** was green.

Citation validity was doing more work than it can do. A proposal can cite real evidence, pass every
automated check, and still ask a person to act on something that is not there.

## Two causes

1. **Immediate.** The run replayed `evidence/transcripts/stale-cache-01.json`, which is **hand-written**
   and was not authored against this scenario's deploy list. It invented a plausible-looking id. This is
   concrete evidence for the claim in `packet/audit-note.md` §3 that a replay-driven run is not an
   investigation and no accuracy number may be computed from one.
2. **Systemic.** Nothing validated an action target against the world. A live model would be at least as
   likely to do this — inventing a plausible identifier under uncertainty is characteristic behaviour.

## How the system now prevents it

C-004 added an action-groundedness check in `gate.show`: a proposal whose action target cannot be found
in the collected evidence or the observed world is refused with exit 4, naming what was looked for and
where. This run is used as a test fixture for that check — it must be refused.

The demonstration, and the command that produces it, are in
[packet/evidence.md](../../../packet/evidence.md).

## What this check still does not do

It verifies the target **exists**, not that acting on it is **correct**. Reverting `dp-0001` would pass
and still be the wrong fix. Whether an action answers its diagnosis remains a human judgement at the
gate — which is the thing a person is there for.
