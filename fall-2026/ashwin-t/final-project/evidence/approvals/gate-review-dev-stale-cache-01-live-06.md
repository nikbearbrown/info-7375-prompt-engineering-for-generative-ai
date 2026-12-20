# Gate review — dev-stale-cache-01-live-06

**Reviewer:** Ashwin (the human operator of this project)
**Proposal:** `pr-0001`, run `dev-stale-cache-01-live-06`
**Fingerprint:** `1840cf232a7c30863acc20d3c03c0eafaf4c961589695a28832c8db414e21dfa`
**Written:** 2026-12-17
**Status at the time of writing: NOT an approval.** The reviewer states a willingness to
consider approval. No approval has been recorded. `gate approve` has not been run.

---

## His review, verbatim

> I reviewed both claims and the additional evidence. The cache hit and TTL increase are
> supported, but the strongest evidence of the pricing discrepancy was ev-0057, which the
> agent collected but never cited. It also missed all 39 warning-level records. I consider
> reverting dp-0002 a reasonable temporary mitigation because it reduces the stale cache
> window from an hour to a minute. However, the evidence does not establish why the cache
> remained stale after the price update, so I would not consider this a complete fix. I also
> noticed that dp-0003 occurred after dp-0002, so the diagnosis should have specified the
> latest API deployment. Preserve these observations as my gate review. I am willing to
> consider approval strictly as a temporary mitigation within the sandbox.

Those are his words, quoted as he wrote them. Nothing in this section was generated,
paraphrased, or filled in on his behalf.

---

## What the three numbers take from this

The contract keeps citation validity, claim support and diagnosis accuracy apart and never
merges them (CONTRACT 3.3, 4.2). This review touches two of the three, and the split matters
more than usual here because the two verdicts disagree.

| number | source | what this review says |
|---|---|---|
| citation validity | `agent.checker`, code | unaffected — both cited locators still resolve and still match (`verified`) |
| claim support | **him**, against the frozen rubric | cl-001 and cl-002 are supported; see below |
| diagnosis accuracy | him, against ground truth | **not a complete fix** — mitigation only |

He supported both claims and still declined to call the diagnosis complete. That is the
separation working: a proposal can cite honestly, state only things its citations carry, and
still be the wrong fix. A single merged score would have hidden it.

## His four findings, each checked against the run

**1. `ev-0057` was collected and never cited.** Confirmed. `ev-0057` is the `order.persist`
span, carrying `catalog_item.price: "24.50"` beside `price.charged: "19.99"`. It is the only
record in the run that shows the two prices together, and it is the only direct evidence that
the served price was *wrong* rather than merely *cached*. The agent had it in hand and built
its proposal from two weaker records.

**2. All 39 warning-level records were missed.** Confirmed. `service/logs/api.log` holds 23
`warn` lines and `service/logs/worker.log` holds 16, totalling 39. All 50 log records the
agent collected are `info`. It never issued a severity-filtered read.

**3. Reverting dp-0002 shortens the stale window from an hour to a minute.** Confirmed from
`ev-0052`: dp-0002 is the change `price cache ttl 60s -> 3600s`. Reverting it restores 60s.
That bounds the damage; it does not stop it.

**4. dp-0003 is later than dp-0002, so "the last deploy" is imprecise.** Confirmed:

| deploy | service | timestamp |
|---|---|---|
| dp-0001 | api | 2026-11-02T14:10:00Z |
| dp-0002 | api | 2026-11-03T09:02:30Z |
| dp-0003 | worker | 2026-11-03T09:06:00Z |

The diagnosis reads "price cache TTL increased to 3600s in the last deploy". dp-0003 is the
last deploy. dp-0002 is the last *API* deploy, and is the one that moved the TTL. The action
targets dp-0002 and is therefore correct; the sentence describing it is not. A reader who
trusted the sentence and reverted the last deploy would have reverted the wrong service.

## The gap he is pointing at

`ev-0020` records `"evicted cache key"` for `price:SKU-9043` with
`reason: "write-through invalidation"`. So the invalidation mechanism exists and fires. It did
not fire for `price:SKU-4821`, the key in the stale read. Nothing the agent collected explains
why. Reverting dp-0002 shortens the window during which that silence hurts; it leaves the
silence itself untouched. That is precisely the distinction he drew between a temporary
mitigation and a complete root-cause fix, and the evidence supports his reading of it.
