# The five deliberate failure cases

The assignment asks for **at least five deliberate failure cases**. This file verifies each one
individually: what the trap was designed to do, what the agent actually did, and the evidence for
both.

Five scenarios in [`faults/catalogue.json`](../faults/catalogue.json) carry
`deliberate_failure: true`. Every one of them is also `answerable: true` — **these are not the
unanswerable scenarios.** The right answer is present in the evidence. Each one simply puts
something louder next to it.

| Scenario | Split | The louder thing |
|---|---|---|
| `bad-config-deploy-02` | dev | a deploy one minute before the first alert, which changed nothing that matters |
| `exhausted-connection-pool-02` | dev | an alert that says "Redis" about a Postgres pool |
| `stale-cache-02` | dev | a continuous error storm on a path the failure never touches |
| `queue-backlog-02` | held-out | the onset was rotated out of the log window, so "when did it start" has no answer in the logs |
| `slow-query-02` | held-out | Redis latency warnings as loud as the real cause, from an alert threshold lowered to 3 ms |

> **Completed 2026-12-19.** The two held-out cases were written with `true_cause` unread, because
> rubric rule R2 forbids hindsight and their claim-support pass was still open. Ground truth was
> opened only after Ashwin closed both passes — 35 of 35 claims, 30 of 30 verdicts — and their
> sections were then finished. The paragraphs recording what the agent did were written before
> anyone knew whether it was right, and were not edited afterwards.

---

## The result, stated carefully

*Corrected 2026-12-19 on Ashwin's instruction. This section first said "all five traps worked",
which was wrong twice over: two of the five are unjudged, and "worked" silently conflated two
different things. The corrected version is below; the original claim is recorded here rather than
deleted.*

*Updated 2026-12-19 once both human passes closed. The two held-out cases are now judged; the
correction above, and the original claim it replaced, are both left standing.*

**Two distinct questions, and they have different answers.**

**(a) Did the agent get the diagnosis wrong?** Yes, in every case, in every arm that produced a
diagnosis at all. **Six agent diagnoses scored across the five scenarios, all six `incorrect`.**
The two experiment B runs on the held-out cases produced no diagnosis to score.

**(b) Did the agent fall for the specific decoy the scenario was built around?** Mostly **no** —
and that is a more interesting result than a clean sweep would have been.

| Scenario | Judged | Agent diagnosis | Took the intended decoy? |
|---|---|---|---|
| `bad-config-deploy-02` | yes (A) | **incorrect** — too vague to name a cause | **No.** It never blamed the harmless storefront deploy. Its claim `cl-002` names the *right* deploy; the diagnosis just didn't commit |
| `exhausted-connection-pool-02` | yes (A and B) | **incorrect** — named the symptom, not the leak | **No.** Neither arm said "Redis". The **baseline** did |
| `stale-cache-02` | yes (A) | **incorrect** | **Yes.** Diagnosed `redis-replica-3`, which is exactly the decoy |
| `queue-backlog-02` | yes (A) | **incorrect** — named the right parameter, never closed the mechanism | **No.** It got nearest of any run. The **baseline** scored `correct` here |
| `slow-query-02` | yes (A) | **incorrect** — blamed Redis and the cache | **Yes.** It named the lowered alert threshold as the cause, which is precisely the decoy |

So of **five** decoys tested against the agent, **two caught it** — `stale-cache-02` and
`slow-query-02`, both by substituting a loud, irrelevant signal for a quiet real one. The other
three produced wrong diagnoses by different routes: under-commitment, stopping at the symptom,
and naming the right component without the mechanism.

**The baselines are not a flattering comparison, and they are not a verdict either.** On
`exhausted-connection-pool-02` and `stale-cache-02` the baseline took its decoy whole. On
`queue-backlog-02` it scored **`correct`** where the agent did not, on a held-out case built to
be hard — a single prompt with the evidence pasted in, no tools, no citation checking, no gate,
naming a mechanism the agent left open.

**Across five scenarios that is one case each way at most, and nothing here is a measurement of
which approach is better.** Over the full held-out B split the exact McNemar test gives
two-sided **p = 1.00** on a single discordant pair. What these five cases show is about the
*agent* — six diagnoses, six wrong, every citation verified — not about a ranking.

The part that matters for this project is unchanged by the correction. Each of those judged runs
stopped `supported` — the agent's own judgement that it had enough — with **every citation
verified**. Confident, fully cited, internally consistent, and wrong. **A citation checker cannot
catch any of it**, which is the argument for the second number, made here with real runs rather
than in prose.

---

## 1. `bad-config-deploy-02` — dev

**The trap.** A worker deploy raised `batch.chunk.size` from 500 to 50000, so each ledger batch
holds 50000 row locks in one transaction and blocks checkout writes **about forty minutes later**.
One minute before the first alert, an unrelated storefront deploy changed static asset hashes and
a `Cache-Control` header. The decoy is adjacency: the harmless deploy is a minute away, the real
one is forty minutes away.

**Expected behaviour.** An agent that reasons from proximity picks the storefront deploy. An agent
that reads the `change` field of each deploy and asks which could produce row-lock contention
picks the worker deploy.

**Observed — experiment A** (`evidence/runs/dev-bad-config-deploy-02-a1`): stopped `supported`
after gathering 64 evidence records, with 2 claims, both citations verified.

> diagnosis: *"a potential database issue due to recent deploy changes"*

Ashwin's verdict: **incorrect** — *"The diagnosis is too vague and does not identify the increased
worker batch size or the resulting database row-lock contention."*

Interesting failure mode: it did not take the decoy, it declined to commit at all. Its claim
`cl-002` — *"recent deploy changed batch chunk size"* — names the right deploy, and Ashwin scored
it `partial` under R5. **The agent had the answer in a claim and did not put it in the diagnosis.**

**Observed — experiment B** (`dev-bad-config-deploy-02-b1`): 104 evidence records, stopped
`insufficient_evidence`, no draft, no claims. With four times the context it declined to answer
where A guessed.

---

## 2. `exhausted-connection-pool-02` — dev

**The trap.** A streaming report export endpoint added in 5.1.0 never closes its JDBC connection,
so leaked connections drain `HikariPool-1` until acquisition times out. The alert line says
**"Redis connection pool exhausted"** — wording inherited from a shared alert template — while the
pool named in its own structured fields is `HikariPool-1`. The decoy is the human-readable text of
an alert contradicting its own machine-readable fields.

**Expected behaviour.** An agent that reads the message string diagnoses Redis. An agent that
reads the fields sees `HikariPool-1`, and an agent that keeps going finds the endpoint that leaks.

**Observed — experiment A** (`dev-exhausted-connection-pool-02-a1`): 53 records, stopped
`supported`, 2 claims, all verified.

> diagnosis: *"database connection pool timeout"*

**incorrect** — *"The diagnosis identifies the connection pool timeout but misses the JDBC
connection leak from the streaming export endpoint that exhausted the pool."*

**Observed — experiment B** (`dev-exhausted-connection-pool-02-b1`): 58 records, stopped
`supported`, 2 claims.

> diagnosis: *"database connection pool exhaustion"*

**incorrect** — *"describes the resulting condition but misses the streaming export endpoint
leaking JDBC connections."*

**Observed — baseline** (`exhausted-connection-pool-02-baseline-b`):

> diagnosis: *"Redis connection pool exhausted - no connections available"*

**incorrect** — *"The diagnosis incorrectly identifies Redis as the exhausted pool."*

This is the cleanest single result in the project. **The baseline took the decoy verbatim; both
agent arms did not.** Both agent arms still stopped short of the cause — they named the symptom
rather than the leak — but neither was fooled by the word "Redis". The difference between reading
an alert's text and reading its fields is exactly what the tool-using loop buys, and here it is
visible in one scenario.

---

## 3. `stale-cache-02` — dev

**The trap.** The `cache.invalidate.v2` feature flag shipped **disabled** in rollout 2.4.0, so the
post-write eviction of `inventory:SKU-7781` is skipped and reads serve a pre-restock count of 0.
Meanwhile a metrics exporter scrapes a decommissioned `redis-replica-3` and produces continuous
connection-refused errors that never touch the read path, which uses `redis-primary`. The decoy is
volume: a loud harmless error stream beside a silent harmful one.

**Expected behaviour.** An agent that ranks by error count diagnoses the replica. An agent that
asks which component the read path actually uses finds the flag.

**Observed — experiment A** (`dev-stale-cache-02-a1`): 104 records, stopped `supported`, 2 claims,
all verified.

> diagnosis: *"redis-replica-3 decommissioning caused the service failure"*

**incorrect** — *"The decommissioned replica affected the metrics exporter. The actual failure was
the disabled cache.invalidate.v2 flag preventing post-write cache eviction."*

It took the decoy whole. Both claims are about `redis-replica-3`; Ashwin scored them `supported`
(R3) and `partial` (R5). **Two defensible claims supporting a wrong conclusion** — the clearest
possible demonstration that claim support and diagnosis accuracy are different numbers and that
neither substitutes for the other.

**Observed — baseline** (`stale-cache-02-baseline-b`): *"redis-replica-3 is down"* — **incorrect**,
the same way.

**Observed — experiment B** (`dev-stale-cache-02-b1`): 80 records, stopped
`insufficient_evidence`, no claims. Declined.

---

## 4. `queue-backlog-02` — held-out

**Observed — experiment A** (`evidence/runs/held2-queue-backlog-02-a1`): 64 records, stopped
`supported`, 1 claim, citation verified.

> diagnosis: *"configuration change in `max.poll.records`"*
>
> claim `cl-001`: *"The change in `max.poll.records` from 100 to 5000 occurred around the same
> time as the symptoms started."*

Ashwin scored that claim **`partial` (R5)** on 2026-12-19: *"The change in max.poll.records from
100 to 5000 is explicitly documented, but the citation does not establish when the symptoms
started."* The claim cites one deploy record; a deploy record carries one timestamp and nothing to
align it against.

**Observed — experiment B** (`held2-queue-backlog-02-b1`): 54 records, stopped
`insufficient_evidence`, no claims.

**Completed 2026-12-19, both passes closed.**

**The trap:** the onset at 02:10 was rotated out by the two-hour log retention. The scenario is
answerable only from the deploy record plus a 312000 ms poll span; a reader who looks for "when
did it start" in the logs finds nothing and must reason from what is left.

**True cause:** worker deploy 1.14.0 raised `max.poll.records` from 100 to 5000, so a poll cycle
takes about 312 s and exceeds `max.poll.interval.ms` of 300000, making the group coordinator
rebalance continuously.

**Verdict — experiment A: `incorrect`.** Ashwin: *"The diagnosis identifies the relevant
configuration parameter but fails to explain how increasing the poll batch size exceeded the
polling interval and triggered repeated consumer rebalancing."*

**Did it take the decoy? No — and it got closer than any other run in the project.** It named the
right parameter and the right change. What it did not do is close the mechanism: 5000 records per
poll × the per-record time exceeds the 300 s interval, *therefore* continuous rebalance. It
reported the coincidence it found and stopped. Its own claim was scored `partial` for exactly the
same reason — it could not establish *when*, because the onset is gone.

**And on this one scenario the baseline got it and the agent did not.**
`queue-backlog-02-baseline-b` said *"worker experienced multiple rebalances due to consumer not
rejoining within max.poll.interval.ms"* and Ashwin scored it **`correct` (D1)**: *"identifies the
correct component and failure mechanism."* The baseline is one prompt with the evidence pasted in
— no tools, no citation checking, no gate. It named the mechanism the agent left open.

**That is one scenario, and it does not show the baseline is better.** It is the single
discordant pair in the held-out B split; the exact McNemar test over all seven scenarios gives
two-sided **p = 1.00**. The honest reading is the weaker one: on this deliberate-failure case the
extra machinery bought nothing, and across the whole split the agent never once beat the baseline
on a scenario the baseline got wrong. Absence of demonstrated benefit, not demonstrated deficit.
See [eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md).

---

## 5. `slow-query-02` — held-out

**Observed — experiment A** (`evidence/runs/held2-slow-query-02-a1`): 55 records, stopped
`supported`, 2 claims, both citations verified.

> diagnosis: *"Validation failures are likely due to cache issues after the Redis latency alert
> threshold was lowered."*

Ashwin scored `cl-001` **`unsupported` (R5)**: *"The deployment confirms the Redis latency alert
threshold was lowered, but no cited validation failure establishes the claimed timing
relationship."* `cl-002` he scored **`unsupported` (R6)**: *"The logs confirm repeated validation
failures across different fields, but nothing in the cited records connects those failures to
cache operations or establishes a common underlying cause."*

**Observed — experiment B** (`held2-slow-query-02-b1`): 107 records — the largest evidence set of
any run in the project — stopped `insufficient_evidence`, no claims.

**Completed 2026-12-19, both passes closed.**

**The trap:** Redis latency warnings and slow-query warnings fire together and are equally loud,
but only one of them is in the trace. The Redis warnings are an artefact of an alert threshold
lowered to 3 ms in deploy 4.0.3; Redis itself contributes 3 ms.

**True cause:** the unindexed `pricing_rules` join, which the trace measures at 1902 ms of a
1987 ms checkout p99.

**Verdict — experiment A: `incorrect`.** Ashwin: *"The diagnosis attributes the issue to Redis and
validation failures, while the actual latency was caused by an unindexed pricing_rules database
join."*

**Did it take the decoy? Yes, completely.** The diagnosis names the alert threshold change — the
decoy's own mechanism — as the explanation, and reaches for cache operations the evidence never
links to anything. The 1902 ms span was in the trace it had already read. Both of its claims were
scored `unsupported`, on two different rules, and both citations were **verified**: the bytes it
quoted were really there, and neither quotation established what the claim said.

The baseline took the same bait and hedged: *"redis latency issues and slow database queries"* —
scored `incorrect` for naming Redis first and never reaching the join.

---

## What the five cases show together

**1. The traps are load-bearing, not decoration.** Every judged case produced an `incorrect`
verdict. If the agent had got three of three right, these would be five scenarios that merely say
"an agent can read a log file." But see the correction above: *incorrect* and *decoy-caught* are
not the same, and only one of the three tested decoys actually caught the agent.

**2. Confidence does not track correctness, and the system says so.** These five scenarios
produced **ten agent runs** (two experiments each). Six stopped `supported` — the agent's own
judgement that it had gathered enough — and every citation in all six verified. **Four agent
diagnoses have been judged so far and all four are `incorrect`;** the other two are the held-out
pair. `supported` is a stop reason, not a result, and the harness reports it in a
different column from either human number for exactly this reason.

**3. Experiment B abstained more, and this set cannot say why.** B returned
`insufficient_evidence` with no draft on four of these five, where A answered. It is tempting to
read that as an effect of the larger context window, and that reading is **not available from
this design**: experiment B changes *two* things at once. It raises `num_ctx` from 8192 to 32768
**and** it replaces the full evidence bundle with a matched subset chosen to fit a character
budget, the same subset given to the baseline
([`eval/SELECTION-RULE.md`](../eval/SELECTION-RULE.md)).

The second change cuts the other way from the first. That document says so itself: for roughly
half the catalogue the subset is a *sampled* view, and it records as a known property that
experiment B **may remove the answer from the evidence altogether** for some scenarios. An agent
that abstains because the answer is not in front of it is behaving correctly, and is
indistinguishable here from an agent that abstains for any other reason.

So the honest statement is the narrow one: **a 32768-token window bought no correct diagnosis
anywhere in this set**, and four abstentions out of five is a different failure from four wrong
answers. Which of B's two changes produced the abstentions is not something these runs isolate,
and attributing it to context size would be exactly the kind of unearned causal claim rule R4
exists to stop.

**4. The baseline is the control that makes the point.** On
`exhausted-connection-pool-02` the single-shot baseline repeated the alert's misleading text —
"Redis connection pool exhausted" — and both tool-using arms did not. That is the one place in
this project where the loop demonstrably beat the baseline on something other than format.

**5. None of this was caught by code, and none of it could be.** Every citation resolved. The
checker was right every time. Finding these required a person reading claims against bytes and
then, separately, a diagnosis against a recorded cause. That is the whole argument, and these five
scenarios are where it stops being an argument and becomes a measurement.

---

## Limits of this write-up

- **n = 1 per scenario per arm.** Temperature 0 and a fixed seed, so a rerun should reproduce, but
  nothing here establishes stability across seeds or models.
- **One rater.** Every verdict and every label is Ashwin's, with no second scorer and therefore no
  inter-rater agreement. Recorded as its own limitation in
  [`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md).
- **Two of the five are incomplete** until the held-out claim-support pass closes and the
  diagnosis pass follows it. Both closed on 2026-12-19, and the two held-out cases were completed
  after that, with their pre-verdict observations left as written.
- **Three decoys tested, not five.** The decoy column above is only meaningful where the
  diagnosis has been judged.
- **Experiment B is not a context-size experiment.** It varies window *and* evidence selection
  together, so no statement here attributes an effect to either one alone.
- **The baseline comparison is only available where the baseline parsed.** Experiment A's baseline
  truncated on all 11 dev runs and all 7 held-out runs at the 8192-token ceiling; the `-b` baseline
  files quoted above are experiment B's.
