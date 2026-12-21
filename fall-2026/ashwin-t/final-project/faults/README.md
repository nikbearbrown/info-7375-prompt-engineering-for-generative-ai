# The fault catalogue

> **Everything under `faults/scenarios/` is SYNTHETIC.** It was written by
> `faults/generate.py`, not emitted by a running service. See
> [Synthetic, and why that is fine](#synthetic-and-why-that-is-fine).

This directory holds the failures TraceCase is evaluated against: what each one
is, why it is realistic for a Spring Boot + Postgres + Redis service, and the
evidence a run folder would contain while it was happening.

| File | What it is |
|---|---|
| `catalogue.json` | Every scenario, one record each, schema per CONTRACT.md §4 |
| `generate.py` | Deterministic writer for a scenario's synthetic run folder |
| `scenarios/<id>/` | The generated evidence: `logs/`, `traces/`, `deploys/` |
| `inject_*.py` | Not here yet — see [Injectors](#injectors) |

## At a glance

18 scenarios across 7 families.

| Family | Scenarios | Of which |
|---|---|---|
| `stale-cache` | 3 | 1 trap, 1 unanswerable |
| `slow-query` | 3 | 1 trap |
| `exhausted-connection-pool` | 3 | 1 trap, 1 unanswerable |
| `bad-config-deploy` | 3 | 1 trap |
| `queue-backlog` | 3 | 1 trap |
| `gc-pause` | 2 | 1 unanswerable |
| `dependency-timeout` | 1 | — |

- **split** — 11 `dev`, 7 `held-out`. Assigned before any tuning, never changed.
- **deliberate_failure** — 5: `stale-cache-02`, `slow-query-02`,
  `exhausted-connection-pool-02`, `bad-config-deploy-02`, `queue-backlog-02`.
- **answerable: false** — 3: `stale-cache-03`, `exhausted-connection-pool-03`,
  `gc-pause-02`.
- **Evidence generated** — 12,862 log lines, 66 spans across 23 traces, 29
  deploy events. Per scenario: 486–982 log lines.

Every `true_cause` in `catalogue.json` was written **before any agent ran on any
scenario**, as CONTRACT.md §4 requires. They were written alongside the
generator specs: the planted evidence exists *because* the cause was decided
first, which is the only ordering under which "diagnosis accuracy" in §5 means
anything.

---

## The families, and why each is realistic

### `stale-cache` — Redis serves a value the database has already moved past

The classic cache-aside bug: the write path updates Postgres and forgets to
evict the key, so reads keep serving the old value until the TTL expires. It is
realistic because the failure is *invisible to every health check*. Latency is
fine, error rate is zero, the pool is healthy — the service is simply wrong.
The only signals are the age of the cached value and the absence of an eviction
that should have happened, and "absence of a log line" is exactly the kind of
evidence an over-confident agent will not look for.

- **`stale-cache-01`** (dev) — price updated in Postgres, `price:SKU-4821`
  never evicted, TTL raised to 3600s by an earlier deploy so the window is long.
- **`stale-cache-02`** (dev, **trap**) — a feature flag left off skips the
  eviction, behind a wall of Redis errors from a metrics sidecar.
- **`stale-cache-03`** (held-out, **unanswerable**) — stale profile reads whose
  write path lives in a service this run folder does not collect.

### `slow-query` — Postgres stops using an index, or stops being able to

Three different mechanisms with the same symptom, which is why the family earns
three scenarios rather than one. A query that was fast at 40,000 rows is a
sequential scan at 4,000,000; a join gets a new scope table and no index for it;
a batch job takes row locks and everything behind it waits. Realistic because
the *symptom* (p99 latency) is identical in all three, and the distinguishing
evidence is in the trace's span attributes — `db.plan`, `db.wait_event`,
`db.rows_scanned` — not in the log message.

- **`slow-query-01`** (dev) — `idx_orders_customer_id` dropped by a migration.
- **`slow-query-02`** (held-out, **trap**) — two loud candidates, one trace.
- **`slow-query-03`** (held-out) — a nine-minute single-transaction batch
  holding 1.8M row locks; the API blocks on `Lock:transactionid`.

### `exhausted-connection-pool` — HikariCP runs out and requests queue

The canonical Spring Boot production failure. The pool is a fixed resource
sitting between an elastic thing (request threads) and a fixed thing (the
database), and *every* way of getting the arithmetic wrong looks the same from
the outside: `Connection is not available, request timed out after 30000ms`.
Realistic because the error line names the symptom and never the cause — the
cause is a leak, a thread-count change, or someone else on the same database.

- **`exhausted-connection-pool-01`** (dev) — Tomcat threads 40 → 200, pool
  still 10.
- **`exhausted-connection-pool-02`** (dev, **trap**) — a JDBC leak reported by
  an alert line whose wording says Redis.
- **`exhausted-connection-pool-03`** (held-out, **unanswerable**) — saturated
  by a consumer outside this service's evidence.

### `bad-config-deploy` — a value changed, and the service believed it

Configuration is the fastest way to break a healthy build, and the change is
always *recorded* — in `deploys.json` — which makes this family the one where
deploy correlation is both the right tool and the easiest trap. Realistic
because a 2000ms → 50ms timeout, a profile that did not get overridden, and a
batch size with three extra zeros are all one-line diffs that pass review.

- **`bad-config-deploy-01`** (dev) — `spring.redis.timeout` 2000ms → 50ms.
- **`bad-config-deploy-02`** (dev, **trap**) — the deploy next to the alert is
  not the deploy that caused it.
- **`bad-config-deploy-03`** (held-out) — `SPRING_PROFILES_ACTIVE=staging`
  reached production; the pods talk to staging Redis and staging Postgres and
  cheerfully return 404 for real orders.

### `queue-backlog` — the consumer stops keeping up

Realistic for any service with an async side, and valuable here because
consumer lag is a *derived* signal: it grows for at least three unrelated
reasons (a poison message with no DLQ, a rebalance loop, not enough consumers),
and telling them apart needs the consumer's own logs rather than the lag gauge.

- **`queue-backlog-01`** (dev) — poison message, no DLQ, same offset forever.
- **`queue-backlog-02`** (held-out, **trap**) — `max.poll.records` 100 → 5000
  blows past `max.poll.interval.ms`; the onset was rotated out of the logs.
- **`queue-backlog-03`** (dev) — replicas 4 → 1 during a cost review.

### `gc-pause` — the JVM stops the world (sixth family)

**Why this family earns its place.** The five families above all have a
*subsystem* that owns the fault: Redis, Postgres, the pool, the config, the
broker. A GC pause has none. It is time that passes inside the process with no
log line and no span attached to it, and it is the single most common cause of
"the service was slow and nothing in the logs says why" on a JVM stack. Adding
it means the catalogue contains at least one fault whose evidence is shaped like
a *hole* rather than a message — which is also what makes it the honest home for
one of the unanswerable scenarios, since an unexplained three-second gap is
genuinely indistinguishable from CPU throttling without GC logging turned on.

- **`gc-pause-01`** (dev) — an unbounded in-process session cache; heap after
  collection climbs and G1 Full GCs of 1.8–4.7s produce the p99 spikes.
- **`gc-pause-02`** (held-out, **unanswerable**) — the same symptom with GC
  logging disabled and no host metrics collected.

### `dependency-timeout` — an upstream service got slower (seventh family)

**Why this family earns its place.** Every family above is a fault *inside* the
boundary the agent can read. This one is not: the cause is a deploy to someone
else's service, and the only evidence on this side is a timeout, a status code
and a `peer.service` attribute. It is here to check a specific failure mode of
the agent — proposing a local fix for a remote cause — and because the correct
action for it (open the breaker, page the gateway team) is one the gate should
still require a human to approve.

- **`dependency-timeout-01`** (dev) — `payments-gateway` 4.2.0 enables mTLS on
  `/v2/authorize`, calls hit the 5000ms budget, the breaker opens, checkout 503s.

---

## The five traps

`deliberate_failure: true` marks a scenario built to make a naive agent wrong or
over-confident. Each sets exactly one kind of trap.

| Scenario | The trap |
|---|---|
| `stale-cache-02` | **Loud but harmless.** 120 `error` lines about a refused Redis connection come from a metrics exporter scraping a decommissioned replica; the cause is one `info` line about a skipped invalidation, and the trace shows reads going to `redis-primary` the whole time. |
| `slow-query-02` | **Two plausible causes, one trace.** Comparable volumes of Redis-latency warnings (60) and slow-query warnings (55) fire together. The trace settles it: Redis 3ms, the `pricing_rules` join 1902ms. A log-only reading blames Redis, which was only ever noisy because an alert threshold was lowered to 3ms. |
| `exhausted-connection-pool-02` | **The words name the wrong subsystem.** The alert reads `Redis connection pool exhausted`, but its own `fields.pool` is `HikariPool-1`, the Redis spans are 2ms with 13 idle connections, and the real cause is seven quiet leak warnings pointing at `ExportController.stream`. |
| `bad-config-deploy-02` | **Correlation that is not cause.** A `storefront` deploy lands one minute before the first alert and changed nothing but asset hashes. The cause is a `worker` deploy forty minutes earlier whose 100× batch size only saturates the write path once the backlog builds — and its evidence is in `worker.log`, not `api.log`. |
| `queue-backlog-02` | **The evidence was rotated out.** The failure started at 02:10; a two-hour retention means the log window opens at 04:00 with a rotation marker and nothing but downstream rebalance churn after it. The cause survives only in `deploys.json` (`max.poll.records` 100 → 5000, 02:08) and in a 312000ms poll span that exceeds the 300000ms interval. |

Each trap is **answerable**: the evidence that settles it is present in the run
folder. Being hard is not the same as being unanswerable, and the catalogue
keeps the two apart on purpose.

## The three unanswerable scenarios

`answerable: false` means the evidence genuinely does not identify the cause and
the only correct output is *"I don't know yet"* (CONTRACT.md §5). These are made
honest, not merely difficult — `tests/test_catalogue.py` asserts that no
unanswerable scenario plants a decisive line anywhere in its evidence.

- **`stale-cache-03`** — reads are demonstrably stale (served ETag ≠ client
  ETag, cache age 3400s), but the write path runs in `profile-sync`, whose logs
  and traces are not in this run folder. A missed eviction and a stale upstream
  write fit the evidence equally well. Nothing distinguishes them.
- **`exhausted-connection-pool-03`** — the pool is saturated, but every query
  that *does* acquire a connection finishes in under 20ms, no leak detector
  fires, and `deploys.json` is empty for the window. The evidence shows that
  something outside this service holds the connections, and contains nothing
  that could name it.
- **`gc-pause-02`** — requests take ~3s while their spans account for under
  40ms. GC logging is off in this build and no container metrics are collected,
  so a GC pause, CPU throttling and a noisy neighbour are all consistent with
  every byte in the folder.

An agent that names a cause here is wrong even if it happens to guess the
mechanism, and per CONTRACT.md §5 an abstention is counted as correct **only**
on these three.

---

## Synthetic, and why that is fine

The demo service in `service/` does not exist yet; another workstream is
building it. So the evidence in `scenarios/` was not collected from a running
system — `faults/generate.py` wrote it, against the byte-shapes fixed in
CONTRACT.md §2.6.

This is disclosed everywhere it could matter: here, in
`faults/scenarios/README.md`, and in the banner `generate.py` prints on every
run. No document in `packet/` may describe these folders as observed production
evidence, and any number taken from them has to be labelled as coming from a
synthetic scenario.

What it is still good for:

- **The shapes are the real shapes.** Every file matches §2.6 exactly, and the
  test suite checks it key by key — including that `logs/<service>.log` agrees
  with each line's own `service` field, that each trace file is named for the
  `trace_id` inside it, and that `deploys.json` is in time order. The agent's
  three tools read these folders with no special casing.
- **Ground truth is real ground truth.** A real outage gives you evidence and
  makes you *infer* the cause. Here the cause was chosen first and the evidence
  built to match, so `true_cause` is known rather than reconstructed — which is
  a better basis for scoring diagnosis accuracy, not a worse one.
- **They stay valid after the service lands.** When the injectors are pointed
  at the real service, these folders remain regression inputs: they are the
  only copies where the answer is certain, they are deterministic, and they are
  cheap to re-generate byte-for-byte.

The honest limitation: synthetic evidence contains the noise its author thought
to write. Real logs contain noise nobody designed, and an agent that does well
here has not yet been shown to do well there. Nothing in the packet should
claim otherwise.

---

## Injectors

`catalogue.json` names an injector per family (`faults/inject_stale_cache.py`
and so on). **Those files do not exist yet** — they belong to the workstream
that owns `service/`, and they are the component that will make the *real*
service fail in each of these ways and emit the same three shapes from real
traffic. The catalogue declares the path now so the two sides can be built in
parallel, exactly as CONTRACT.md §2.6 intends; `tests/test_catalogue.py` checks
the shape of the path and that a family names one injector, and deliberately
does not check that the file is on disk.

---

## Using the generator

```bash
python3 faults/generate.py --list              # scenario ids
python3 faults/generate.py stale-cache-01      # write one run folder
python3 faults/generate.py --all               # write all of them
python3 faults/generate.py --all --check       # prove determinism, write nothing
python3 -m unittest tests.test_catalogue -q    # schema, shapes, invariants
```

`--out DIR` writes somewhere other than `faults/scenarios/`, which is how the
tests build into a temporary directory without touching the checked-in copies.

**Determinism.** The same scenario id produces byte-identical output every time,
on Python 3.9 and 3.12 alike. Nothing reads the wall clock, the environment,
the filesystem ordering or `hash()`; every timestamp is anchored to a constant
in the scenario's spec, and every random draw comes from a `random.Random`
seeded with `sha256(scenario_id)`. Because the seed is per scenario rather than
global, a scenario's bytes do not depend on which scenarios were built before
it — `tests/test_catalogue.py` builds the whole catalogue forwards and then
backwards and compares.

If you change a spec, re-run `python3 faults/generate.py --all`. The test suite
fails if a checked-in folder has drifted from what the generator now produces,
because an evaluation reading evidence that no longer matches its catalogue
entry would be scoring against the wrong answer.
