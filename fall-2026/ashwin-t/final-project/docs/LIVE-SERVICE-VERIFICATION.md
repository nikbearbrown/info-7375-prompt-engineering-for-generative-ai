# The live service, actually run — 2026-12-19

`service/README.md` carried this warning from the day it was written:

> **Unverified.** Every command in this section is written from the code and has not been run
> end to end — that needs Redis, which needs Docker.

The Docker daemon was not running on the machine the service was built on, and an independent
acceptance review on 2026-12-19 hit the same wall from the other side: *"Docker socket denied
access… Redis and Spring Boot were unreachable… None independently exercised on a live stack
here."*

Docker runs on this machine. This document is what happened when the stack was started for the
first time: what the README claimed, what the service actually did, and the three defects that
only a live run could have surfaced.

**Nothing in `freeze-1-2026-12-18` was touched.** `service/` is not a frozen file and the
evaluation does not read it: the 18 scenarios in `faults/catalogue.json` are generated evidence,
not recordings of this service. No held-out scenario was rerun **for this document** and no evaluation number moved. The held-out
set itself was run twice, and that is reported elsewhere: attempt 1 (2026-12-18) was invalidated by
machine sleep, preserved untouched and excluded from every result; attempt 2 (2026-12-19) reran the
complete set **once**, with no selective retries and no third attempt. See
[../eval/HELD-OUT-ATTEMPT-1.md](../eval/HELD-OUT-ATTEMPT-1.md).

---

## How it was run

| | |
|---|---|
| Docker | 29.10.2 |
| Java | OpenJDK 17.0.19 (Homebrew) |
| Containers | `postgres:16-alpine`, `redis:7-alpine`, from `service/docker-compose.yml` |
| Ports | **`POSTGRES_PORT=55432`, `REDIS_PORT=56379`** — not the defaults |
| Evidence | written to a temporary run folder outside the repository |

The port override matters and belongs in the stranger-run notes. This machine already runs a
Postgres on 5432 that has nothing to do with TraceCase, and the compose file publishes
`${POSTGRES_PORT:-5432}:5432` while the service defaults to
`jdbc:postgresql://localhost:5432/tracecase`. Taking the defaults on a machine with its own
Postgres does not fail — it quietly connects the demo service to somebody's real database and
runs `ddl-auto: update` against it. Both halves have to be overridden together:

```bash
POSTGRES_PORT=55432 REDIS_PORT=56379 \
POSTGRES_URL='jdbc:postgresql://localhost:55432/tracecase' \
  scripts/service-up.sh
```

**Made the default, 2026-12-19.** Those overrides are no longer something to remember.
`service/docker-compose.yml` now publishes `127.0.0.1:${POSTGRES_PORT:-55432}:5432` and
`127.0.0.1:${REDIS_PORT:-56379}:6379` — loopback only, and away from 5432 and 6379 — and
`scripts/service-up.sh` derives `POSTGRES_URL` from `POSTGRES_PORT` rather than accepting it
separately, refusing with a message if the two disagree. The footgun this section describes
cannot be re-armed by forgetting half of a command, which is how it would have been re-armed.
Plain `scripts/service-up.sh` is now the safe command.

---

## The happy path

```
GET  /price/sku-884   ->  {"price":"19.99","source":"db"}      cold
GET  /price/sku-884   ->  {"price":"19.99","source":"cache"}   warm
POST /price/sku-884   ->  {"queued_price":"24.99","queue_depth":1}
GET  /price/sku-884   ->  {"price":"24.99","source":"db"}      worker applied it, cache evicted
```

`/actuator/health` reported `status: UP` with `db: PostgreSQL`. The run folder came out holding
`logs/api.log`, `logs/worker.log`, `traces/<trace_id>.json` and `deploys/deploys.json` — the
three folders CONTRACT.md §2.6 fixes, and nothing else.

**The 23 shape checks in `tests/test_service_shapes.py` pass against this live output**, not
only against the committed `service/samples/`. That is the first time the contract between the
service and the agent has been checked against bytes a running service produced:

```bash
TRACECASE_SAMPLE_DIR=<the run folder> python3 -m unittest tests.test_service_shapes
# Ran 23 tests — OK
```

---

## The five faults

| # | Fault | Claimed | Observed | Verdict |
|---|---|---|---|---|
| 1 | Stale cache | reads keep serving the old price; no error, no latency | API served `27.00` from cache while Postgres held `99.99`; `worker.log` logged `price update applied` then `cache invalidate skipped` with a reason | ✅ as documented |
| 2 | Slow query | `db.price.lookup` carries the symptom under a root of about the same length | `db.price.lookup` **637 ms** under `GET /price/{id}` **661 ms**, `cache.get` 18 ms | ✅ as documented |
| 3 | Exhausted pool | `CannotGetJdbcConnectionException` naming `tracecase-pool` and the timeout | **zero errors** on the README's own recipe — see defect 2 below. After the fix: **19 of 20 requests failed**, every one with that exact error class and message | ❌ then ✅ |
| 4 | Bad config deploy | wrong TTL loaded, deploy record written | `cache_ttl_seconds: 60`, `effective_ttl_seconds: 3600`, and a deploy record naming the change — but **written twice**, see defect 3 | ⚠️ then ✅ |
| 5 | Queue backlog | the list grows while the worker looks healthy | `queue_depth` 1 → 7 with `/actuator/health` reporting `UP` throughout | ✅ as documented |

Fault 1 is the one worth looking at twice. Zero errors, normal latency, every health check green,
and the number the service returns is wrong. That is the whole argument for an agent that reads
evidence rather than a dashboard.

### All five re-run on the new isolated defaults, 2026-12-19 (second pass)

After `docker-compose.yml` moved to `127.0.0.1:55432` and `127.0.0.1:56379` and
`scripts/service-up.sh` began deriving `POSTGRES_URL` from `POSTGRES_PORT`, all five were
exercised again — plain `scripts/service-up.sh` with only the fault variable set, a fresh run
folder outside the repository for each, Redis flushed between them, and the stack torn down
after each. The machine's own Postgres on 5432 was never contacted; `lsof` confirmed it was
still the same long-running process afterwards.

| # | Fault | Observed on the second pass |
|---|---|---|
| 1 | Stale cache | `GET` returned `19.99` from **cache** after a write of `88.88`; `worker.log` carried `cache invalidate skipped` |
| 2 | Slow query | `db.price.lookup` **636 ms** under `GET /price/{id}` **667 ms**, `cache.get` **12 ms** |
| 3 | Exhausted pool | **19 of 20** concurrent cold reads returned HTTP 500, every one `CannotGetJdbcConnectionException` |
| 4 | Bad config deploy | `cache_ttl_s: 3600`, **exactly one** `cache ttl` record, **3** deploy records in total |
| 5 | Queue backlog | `queue_depth` 1 → 6 across seven posts with `/actuator/health` reporting `UP` throughout |

Row 4 is the one that matters beyond the fault itself: it is defect 3 above, staying fixed in a
real two-process run rather than only in the Java test. Row 3 is defect 2 doing the same.

---

## Three defects a live run found

### 1. The worker logged an ERROR every two seconds against a healthy Redis

`PriceWorker.loop()` popped with `Duration.ofSeconds(2)`; `spring.data.redis.timeout` defaulted
to `2s`. On an idle queue the server-side wait and the client-side command timeout expired
together and the client usually won, so the worker logged

```json
{"level":"error","service":"worker","msg":"worker error",
 "fields":{"error_class":"org.springframework.dao.QueryTimeoutException",
           "error":"Redis command timed out"}}
```

**17 of the first 27 lines of `logs/worker.log` were that.** The loop's own comment reads *"an
idle worker should be silent in the log, so that a demo's log file is all signal"* — it was doing
the exact opposite, and `logs/worker.log` is evidence the agent reads. A scenario recorded from a
live run would have buried its planted fault in unrelated error lines.

**Fixed.** The pop duration is now the named constant `PriceWorker.POP_TIMEOUT` and the default
`REDIS_TIMEOUT` is `5s`, with each file naming the other. **Verified:** 20 seconds idle, two log
lines, zero errors.

### 2. The exhausted-pool fault could not fire

The README's recipe is `FAULT_POOL_SIZE=1 FAULT_POOL_TIMEOUT_MS=250 FAULT_SLOW_QUERY_MS=1500`
followed by 20 concurrent reads. It produced **zero errors**, twice, including once with the
cache flushed so that every read was cold.

The settings were not being ignored — Hikari logged `maximumPoolSize 1`, `connectionTimeout 250`,
`poolName "tracecase-pool"`. The fault was in `PriceService.injectQueryLatency()`: a bare
`Thread.sleep` that ran *before* `products.findById` borrowed a connection, with
`open-in-view: false` so nothing else held one either. **A slow query that holds no connection
cannot starve a pool**, however small the pool is. The README even reasons correctly about why
the slow query is part of the recipe; the implementation just put the sleep in the wrong place.

**Fixed.** The latency now holds a pooled connection for its duration, borrowed through
`DataSourceUtils.getConnection` rather than `dataSource.getConnection` precisely so the failure
surfaces as the `org.springframework.jdbc.CannotGetJdbcConnectionException` the README tells a
reader to look for. **Verified:** the same recipe now yields 19 failures of 20 —

```
tracecase-pool - Connection is not available, request timed out after 251ms
(total=1, active=1, idle=0, waiting=13)
```

— with 19 of 61 spans carrying `attrs.status: 500` and `attrs.error: true`, exactly as documented.

### 3. The bad-config deploy record was written twice

A live run with `FAULT_BAD_CONFIG=true` produced `dp-0002` **and** `dp-0004`: identical change
text, identical timestamps, both labelled `service: "api"`. The API and the worker run from one
jar, read the same environment and share one run folder, and `Startup.run()` wrote the record
unconditionally in both.

This is not cosmetic in this project. `world_version` (C-001) is a sha256 over the ordered
deploy-id list, and an agent citing `dp-0002` would be pointing at one of two records a reader
cannot tell apart — which is indistinguishable, from the outside, from the fabricated citation
this whole system exists to detect.

**Fixed.** The change is the API's cache TTL, so the API is the process that records it.
**Verified:** three deploy records, three distinct change texts, no duplicate.

---

## What is still not verified

- **~~The service has no tests of its own.~~** *Closed 2026-12-19, later the same day.*

  > *Written earlier on 2026-12-19:* `service/src/test` is empty; `./mvnw test` runs nothing and
  > says so. The 23 shape checks read its *output*, which is a different claim, and none of the
  > three defects above would have been caught by them. `tests/test_service_live_defects.py` pins
  > the three fixes at source level — crude, and not a substitute for a Java test harness.

  `service/src/test/java/edu/neu/tracecase/service/LiveDefectRegressionTest.java` now boots the
  real application against a real Postgres and a real Redis — the same `postgres:16-alpine` and
  `redis:7-alpine` images `docker-compose.yml` names, started by Testcontainers — and asserts the
  behaviour of all three defects above. `./mvnw test` reports **3 tests, 0 failures** in about 14
  seconds.

  | Test | Asserts | What it does without the fix |
  |---|---|---|
  | `anIdleWorkerIsSilentAndStillDrainsTheQueue` | 8 seconds idle against a healthy Redis writes **zero** ERROR lines, and the worker still applies a queued price update afterwards | **fails** with the original message: `QueryTimeoutException` / `Redis command timed out`, twice |
  | `aSlowQueryHoldsAConnectionAndStarvesThePool` | 20 concurrent cold reads, pool of 1, 250 ms timeout, 1500 ms query → at least one `CannotGetJdbcConnectionException` | **fails**: zero errors, which is exactly what was observed live |
  | `theBadConfigDeployRecordIsWrittenOnceNotOncePerProcess` | API then worker into **one shared run folder** → exactly one `cache ttl` record, and each role's own rollout record still present | **fails**: two indistinguishable TTL records |

  **Mutation-checked, not assumed.** Each fix was reverted in the main source in turn and only the
  matching test went red; all three were restored and the suite is green. A regression test that
  has never been shown to fail is a claim, not a check — the same standard `tests/test_canon.py`
  is held to.

  Two things to know about running them. They are **skipped, not failed, with no Docker daemon**,
  so a clean clone on a machine without Docker still gets a green `./mvnw test`. And the test
  class sets `api.version=1.41` before Testcontainers starts: docker-java 3.x defaults to Docker
  Engine API 1.32, which Docker 29 rejects with HTTP 400 even though `docker info` works, and
  without that line Testcontainers reports "Could not find a valid Docker environment" on a
  perfectly healthy machine.

  **What they still do not cover:** the HTTP layer, the other four faults, the OpenTelemetry span
  shapes (those are `tests/test_service_shapes.py`'s job), and anything about a second machine.
- **Only the three seeded SKUs exist** (`sku-884`, `sku-885`, `sku-886`). The README's
  concurrency recipe cycles those three, and with a warm cache most of its 20 requests never
  reach Postgres at all. Flush Redis first, or the fault looks absent when it is merely cached.
- **One machine, one run each.** Every fault above was exercised once, on one Mac, against
  containers started once. Nothing here speaks to flakiness, to another operating system, or to
  Docker Desktop versus Colima.
- **The agent has never read live evidence.** The 18 evaluation scenarios are generated, not
  recorded from this service, and that has not changed. Connecting the two is future work, not a
  claim this project makes.
