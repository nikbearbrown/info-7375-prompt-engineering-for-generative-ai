# The demo service

A deliberately small Spring Boot service that can be broken on purpose, so that
the TraceCase agent has something real to investigate. It reads product prices
through a Redis cache to Postgres, and a worker applies price updates from a
Redis queue. That is the whole domain.

Its real output is `logs/`, `traces/` and `deploys/` in the shapes
CONTRACT.md §2.6 fixes. Those shapes are the contract between this service and
the agent, and `tests/test_service_shapes.py` is what holds them in place.

> **The whole stack was run on 2026-12-19.** Postgres and Redis in Docker, the API and the
> worker on the host, all five faults exercised. What happened — including three defects that
> only a live run could have surfaced, now fixed — is in
> [docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md).
>
> *Until that date this banner said the containers had never been started, which was true when
> it was written. [What is verified and what is not](#what-is-verified-and-what-is-not) keeps
> the distinction between what has now been run and what still has not.*

---

## Contents

- [What it is](#what-it-is)
- [Toolchain](#toolchain)
- [Quick start](#quick-start)
- [The evidence it writes](#the-evidence-it-writes)
- [Faults](#faults) — stale cache, slow query, exhausted pool, bad config, queue backlog
- [The admin endpoint](#the-admin-endpoint)
- [Every environment variable](#every-environment-variable)
- [What is verified and what is not](#what-is-verified-and-what-is-not)
- [Where §2.6 and OpenTelemetry disagree](#where-26-and-opentelemetry-disagree)
- [Design decisions worth arguing with](#design-decisions-worth-arguing-with)

---

## What it is

One jar, two roles, two dependencies.

```
         POST /price/{id}                 Redis list "price-updates"
  you ───────────────────► API ──push──► ┌──────────────┐
                            │             └──────────────┘
         GET /price/{id}    │                    │ pop
  you ───────────────────►  │                    ▼
                            │                 worker ──write──► Postgres
                            ├──read──► Redis "price:<sku>"         ▲
                            └──miss────────────────────────────────┘
```

| Thing | Where |
|---|---|
| `GET /price/{id}` | `api/PriceController.java` — read through Redis to Postgres |
| `POST /price/{id}` | same — pushes `{"sku","price"}` onto the Redis queue |
| cache-aside logic | `domain/PriceService.java` — the read path, the write path, the invalidation that faults remove |
| the worker | `worker/PriceWorker.java` — blocking pop, apply, invalidate |
| fault switches | `config/ServiceProperties.java`, `api/AdminController.java` |
| evidence emitters | `evidence/JsonLogger.java`, `evidence/FileSpanExporter.java`, `evidence/DeployLog.java` |

Three products are seeded on first start: `sku-884` (19.99), `sku-885` (48.50),
`sku-886` (129.00).

## Toolchain

| Tool | Version | How it is obtained |
|---|---|---|
| Java | 17 (built with OpenJDK 17.0.19, Homebrew) | already installed |
| Maven | 3.9.9 | **Maven Wrapper only.** `./mvnw` downloads it into `~/.m2/wrapper`. There is no Maven and no Gradle on this machine and none was installed. |
| Spring Boot | 3.3.5 | `pom.xml` parent |
| OpenTelemetry | SDK 1.43.0 (`opentelemetry-bom`) | `pom.xml` |
| PostgreSQL | 16-alpine | `docker-compose.yml` |
| Redis | 7-alpine | `docker-compose.yml` |
| Docker | 29.2.1 client when written; **29.10.2, daemon running, 2026-12-19** | `docker-compose.yml` verified live |
| Python | 3.9.6 | for `tests/test_service_shapes.py`, standard library only |

The wrapper (`mvnw`, `mvnw.cmd`, `.mvn/`) came from a Spring Initializr
starter.zip. Note for anyone repeating that step: **start.spring.io no longer
serves Spring Boot 3.x** — as of 2026-12-14 it answers
`bootVersion=3.3.5` with `400 Invalid Spring Boot version '3.3.5', Spring Boot
compatibility range is >=4.0.0`. The starter was therefore fetched at
`bootVersion=4.0.10.RELEASE` purely for the wrapper, and `pom.xml` pins the
parent back to 3.3.5. The wrapper is independent of the Boot version.

```
curl -fsSL -o /tmp/tc.zip "https://start.spring.io/starter.zip?type=maven-project\
&language=java&javaVersion=17&bootVersion=4.0.10.RELEASE\
&dependencies=web,data-jpa,data-redis,actuator"
```

## Quick start

```bash
# from the project root
# Local Docker ports default to 55432 (Postgres) and 56379 (Redis).
./scripts/service-up.sh      # Postgres + Redis in Docker, then API and worker
./scripts/service-down.sh    # stop everything; the run folder is kept
```

`service-up.sh` refuses with a plain message if the Docker daemon is down, and
nothing is started or changed when it does.

Then:

```bash
curl -s http://localhost:8080/price/sku-884
# {"sku":"sku-884","price":"19.99","source":"db"}

curl -s -X POST http://localhost:8080/price/sku-884 \
  -H 'content-type: application/json' -d '{"price":"24.99"}'
# {"sku":"sku-884","queued_price":"24.99","queue_depth":1}

curl -s http://localhost:8080/price/sku-884
# {"sku":"sku-884","price":"24.99","source":"db"}   <- worker applied and evicted

curl -s http://localhost:8080/actuator/health
```

Build and test on their own:

```bash
cd service && ./mvnw -q -DskipTests package     # -> target/service-0.0.1-SNAPSHOT.jar
python3 -m unittest tests.test_service_shapes -q # from the project root
```

Produce a run folder with no Docker and no database at all:

```bash
cd service && ./mvnw -q exec:java -Dexec.args="samples/run-selfcheck"
```

## The evidence it writes

Everything lands in one **run folder**, set by `TRACECASE_RUN_DIR` (default
`service/out/run`). Both roles write into the same folder on purpose: an
investigation needs the API's symptom and the worker's cause side by side.

```
<run folder>/
  logs/api.log            JSONL  {"ts","level","service","msg","fields":{}}
  logs/worker.log         JSONL  same
  traces/<trace_id>.json  {"trace_id","spans":[{"span_id","parent_id","name",
                                                "start","duration_ms","attrs":{}}]}
  deploys/deploys.json    [{"deploy_id","ts","service","change","version"}]
```

Nothing else is ever written there. Timestamps are UTC ISO-8601 with `Z` and no
fractional seconds — fixed width, because the agent compares them as strings.

One HTTP request is one trace. A typical read:

```
GET /price/{id}          root
├── cache.get            attrs: key, hit, age_s
├── db.price.lookup      attrs: sku, db.statement, price      (only on a miss)
└── cache.set            attrs: key, ttl_s                    (only on a miss)
```

To check a live run folder against the contract:

```bash
TRACECASE_SAMPLE_DIR=/path/to/run python3 -m unittest tests.test_service_shapes -q
```

### Faults do not announce themselves

No log line and no span attribute says "a fault is injected". A slow query logs
as a slow query; a skipped invalidation logs the reason a real service would
log. If the evidence carried a `fault: true` flag the agent would not be
diagnosing anything and CONTRACT.md §5 would measure nothing.

The one exception is the bad-config deploy, which writes a deploy record —
because a real config change really does leave one, and without it the scenario
has no discoverable cause.

## Faults

Each fault is armed by an environment variable at startup. Three of the five
can also be flipped on a running process through [the admin
endpoint](#the-admin-endpoint).

> **All five were run end to end on 2026-12-19**, with the observed output recorded in
> [docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md). Faults 1, 2, 4 and
> 5 behaved as described below. **Fault 3 did not fire at all** and the recipe below has been
> corrected along with the code; read its note before using it.

### 1. Stale cache

The worker stops evicting `price:<sku>` after it writes to Postgres, so reads
keep serving the old price until the TTL expires. Invisible to every health
check: latency is fine, error rate is zero, the service is simply wrong.

```bash
FAULT_STALE_CACHE=true CACHE_TTL_SECONDS=3600 ./scripts/service-up.sh

curl -s http://localhost:8080/price/sku-884                     # fills the cache at 19.99
curl -s -X POST http://localhost:8080/price/sku-884 \
  -H 'content-type: application/json' -d '{"price":"24.99"}'    # worker writes 24.99
curl -s http://localhost:8080/price/sku-884                     # still 19.99
```

Evidence it leaves: `worker.log` has `price update applied` followed by
`cache invalidate skipped` with a reason; `api.log` keeps logging `cache hit`
with a growing `age_s`; the `cache.invalidate` span carries `evicted: false`.

### 2. Slow query

Latency injected inside the DB span, so `duration_ms` on `db.price.lookup`
carries the symptom.

```bash
FAULT_SLOW_QUERY_MS=800 ./scripts/service-up.sh
curl -s http://localhost:8080/price/sku-885     # ~800ms, cold

# or on a running process:
curl -s -X POST http://localhost:8080/admin/faults \
  -H 'content-type: application/json' -d '{"slow_query_ms":800}'
```

Evidence: a `db.price.lookup` span at ~800 ms under a `GET /price/{id}` root of
roughly the same length — the parent is slow *because* the child is.

### 3. Exhausted connection pool

Shrink Hikari's pool and its timeout, then send concurrent reads at it.

```bash
FAULT_POOL_SIZE=1 FAULT_POOL_TIMEOUT_MS=250 FAULT_SLOW_QUERY_MS=1500 \
  ./scripts/service-up.sh

for i in $(seq 1 20); do curl -s http://localhost:8080/price/sku-88$((i%3+4)) & done; wait
```

`FAULT_SLOW_QUERY_MS` is part of the recipe, not a second fault: with a fast
query a pool of one is hard to exhaust from one laptop.

> **Flush the cache first, or this recipe measures nothing.** Only three SKUs are seeded and
> the loop above cycles those three, so with a warm cache most of the twenty requests never
> reach Postgres: `docker exec tracecase-redis redis-cli flushall`.
>
> *Corrected 2026-12-19.* On its first live run this recipe produced **zero** errors, twice.
> The settings were applying — Hikari logged `maximumPoolSize 1`, `connectionTimeout 250` — but
> `injectQueryLatency()` slept *before* a connection was borrowed, and `open-in-view` is false,
> so nothing held one. A slow query that holds no connection cannot starve a pool. The latency
> now holds a pooled connection for its duration and the recipe yields 19 failures of 20. See
> [docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md) defect 2.

Evidence: `request failed` lines at `level: error` carrying
`error_class: org.springframework.jdbc.CannotGetJdbcConnectionException` and a
message naming `tracecase-pool` and the 250 ms timeout; spans with
`status: 500` and `error: true`.

**This one needs a restart.** Hikari reads both settings once, at startup, so
`/admin/faults` cannot change them and says so in its response.

### 4. Bad config deploy

Loads a wrong cache TTL *and* appends a deploy record saying what changed. The
symptom is stale prices; the deploy record is what makes it diagnosable.

```bash
FAULT_BAD_CONFIG=true FAULT_BAD_CONFIG_TTL_SECONDS=3600 ./scripts/service-up.sh

# or on a running process (this also appends the deploy record):
curl -s -X POST http://localhost:8080/admin/faults \
  -H 'content-type: application/json' -d '{"bad_config":true}'
```

Evidence, from a real run (`samples/run-live-api/deploys/deploys.json`):

```json
{
  "deploy_id": "dp-0002",
  "ts": "2026-12-14T17:02:48Z",
  "service": "api",
  "change": "price cache ttl 60s -> 3600s, invalidate-on-write removed",
  "version": "1.0.0"
}
```

### 5. Queue backlog

The worker burns time per message, so the Redis list grows faster than it
drains while the worker looks perfectly healthy.

```bash
FAULT_QUEUE_BACKLOG_MS=3000 ./scripts/service-up.sh

for i in $(seq 1 50); do
  curl -s -X POST http://localhost:8080/price/sku-884 \
    -H 'content-type: application/json' -d "{\"price\":\"$((20 + i)).00\"}" > /dev/null
done
```

Evidence: `queue_depth` climbing in both `price update enqueued` (api) and
`price update dequeued` (worker); `worker.price.update` spans at ~3000 ms.

### Turning a fault off

```bash
curl -s -X POST http://localhost:8080/admin/faults \
  -H 'content-type: application/json' \
  -d '{"stale_cache":false,"slow_query_ms":0,"queue_backlog_ms":0}'
```

Pool size and pool timeout need `./scripts/service-down.sh` and a fresh
`./scripts/service-up.sh`.

## The admin endpoint

```bash
curl -s http://localhost:8080/admin/faults                    # current state
curl -s -X POST http://localhost:8080/admin/faults \
  -H 'content-type: application/json' \
  -d '{"stale_cache":true,"slow_query_ms":800}'               # arm
```

**Loopback only.** Every method checks that the peer address is a loopback
address and returns `403` otherwise. The check reads the socket's own remote
address and deliberately ignores `X-Forwarded-For`, which a caller can set to
anything. This endpoint changes behaviour and writes deploy records; it is a
demo switchboard, not an API.

Accepted keys, all optional: `stale_cache`, `slow_query_ms`,
`queue_backlog_ms`, `bad_config`, `cache_ttl_seconds`. The response always
includes `restart_only`, naming the settings it cannot change.

The worker exposes the same endpoint on its own port (8081 by default), which
is where `stale_cache` actually takes effect — that fault lives in the worker's
write path.

## Every environment variable

| Variable | Default | What it does |
|---|---|---|
| `TRACECASE_RUN_DIR` | `out/run` | where `logs/`, `traces/`, `deploys/` are written |
| `TRACECASE_ROLE` | `api` | `api` or `worker` |
| `TRACECASE_VERSION` | `1.0.0` | version recorded in deploy records |
| `TRACECASE_QUEUE` | `price-updates` | Redis list used as the queue |
| `TRACECASE_RECORD_STARTUP_DEPLOY` | `true` | append a deploy record on start |
| `CACHE_TTL_SECONDS` | `60` | TTL for `price:<sku>` |
| `SERVER_PORT` | `8080` | HTTP port (`service-up.sh` gives the worker 8081) |
| `POSTGRES_URL` | `jdbc:postgresql://localhost:5432/tracecase` | JDBC URL |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | `tracecase` / `tracecase` | credentials |
| `REDIS_HOST` / `REDIS_PORT` | `localhost` / `6379` | Redis |
| `FAULT_STALE_CACHE` | `false` | fault 1 |
| `FAULT_SLOW_QUERY_MS` | `0` | fault 2 |
| `FAULT_POOL_SIZE` | `10` | fault 3 (restart only) |
| `FAULT_POOL_TIMEOUT_MS` | `5000` | fault 3 (restart only) |
| `FAULT_BAD_CONFIG` | `false` | fault 4 |
| `FAULT_BAD_CONFIG_TTL_SECONDS` | `3600` | TTL the bad config loads |
| `FAULT_QUEUE_BACKLOG_MS` | `0` | fault 5 |
| `API_PORT` / `WORKER_PORT` | `8080` / `8081` | read by `scripts/service-up.sh` |

## What is verified and what is not

**Updated 2026-12-19, after the stack was run.** The paragraph that stood here said no
container in `docker-compose.yml` had ever been started and that there was no Redis on the
machine at all. Both were true when written and both are now out of date: Docker 29.10.2 is
running, `docker compose up` brings `postgres:16-alpine` and `redis:7-alpine` to healthy, and
the API and the worker have both run against them. The full account, with the three defects the
run exposed, is in [docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md).

The earlier Postgres-14-on-a-scratch-directory workaround described here is no longer how this
is run, but the rows it produced in the table below are kept: they were real measurements.

### Verified — actually executed

| Claim | How |
|---|---|
| `./mvnw -q -DskipTests package` succeeds | run; exit 0, no output, 56 MB jar |
| The Maven Wrapper works with no Maven installed | same run, Maven 3.9.9 from `~/.m2/wrapper` |
| The emitters write §2.6 shapes | `./mvnw exec:java`, output in `samples/run-selfcheck/` |
| OpenTelemetry spans nest correctly and carry measured durations | same; a 180 ms sleep reported 182 ms |
| The Spring app starts, binds config from the environment, connects to Postgres through Hikari, seeds the products | real `java -jar` run against local Postgres 14, `samples/run-live-api/` |
| `DeployLog` appends on startup, and `FAULT_BAD_CONFIG=true` appends its record | same run — both records are in that folder |
| A live HTTP request produces a trace file with real parent/child spans | same run, `GET /price/sku-884` |
| The error path logs the exception class and message at `level: error` | same run; Redis was absent, so the read genuinely failed |
| `GET` and `POST /admin/faults` work and change state | same run; both returned 200 with the state |
| `service-up.sh` fails cleanly with the daemon down | run; the message in it, exit 1, nothing started |
| `service-down.sh` is safe with the daemon down | run; exit 0 |
| Both scripts are syntactically valid | `bash -n` on each |
| The agent's three tools read this service's real output | `tests/test_service_shapes.py::AgentCanReadIt`, 23 tests, all passing |

**Added 2026-12-19 — the live run.** Everything below was executed against Postgres and Redis
in Docker, on ports 55432 and 56379.

| Claim | How |
|---|---|
| `docker compose up` starts both containers and both report healthy | run; `tracecase-postgres` and `tracecase-redis`, healthy in under 5 s |
| `scripts/service-up.sh` works past the daemon check, end to end | run; both roles started, API answered `/actuator/health` with `db: PostgreSQL` |
| Every Redis path: cache fill, cache hit, invalidation, queue push, queue pop | run; cold read `source: db`, warm read `source: cache`, update queued and applied |
| `PriceWorker` runs and drains the queue | run; `price update dequeued` then `price update applied` |
| `GET /price/{id}` returns 200 with a price | run, repeatedly |
| Fault 1, stale cache | run; API served `27.00` from cache while Postgres held `99.99` |
| Fault 2, slow query | run; `db.price.lookup` 637 ms under a 661 ms root |
| Fault 3, exhausted pool | **did not fire as shipped**; after the fix, 19 of 20 requests failed with `CannotGetJdbcConnectionException` naming `tracecase-pool` and the 250 ms timeout |
| Fault 4, bad config deploy | run; `effective_ttl_seconds 3600`, deploy record written — **twice**, until fixed |
| Fault 5, queue backlog | run; `queue_depth` 1 → 7 with the worker reporting `UP` |
| The §2.6 shapes hold for bytes a running service produced | `TRACECASE_SAMPLE_DIR=<run folder> python3 -m unittest tests.test_service_shapes` — 23 tests, OK |

### Not verified — never executed

| Claim | Why not |
|---|---|
*Everything that used to be in this table was run on 2026-12-19 and has moved up. The list
that stood here — the containers, `service-up.sh`, every Redis path, the worker role, faults 1,
2, 3 and 5, `GET /price/{id}` returning 200, and the exact `CannotGetJdbcConnectionException`
text — is kept in the git history rather than reprinted, because none of it is true any more.
What replaces it is shorter and, this time, is about things that genuinely have not happened:*

| Claim | Why not |
|---|---|
| Anything beyond the three defects a live run found | **Corrected 2026-12-19.** This row said `service/src/test` is empty and `./mvnw test` runs nothing. It now runs `LiveDefectRegressionTest`: **3 tests, 0 failures**, booting this application against a real Postgres and a real Redis and asserting the behaviour of all three defects, each mutation-checked. What is still untested here: the HTTP layer, the other four faults, and the span shapes (those are `tests/test_service_shapes.py`, which reads output rather than exercising behaviour). |
| Any fault is reliable rather than observed once | Each was exercised once, on one Mac, against containers started once. Nothing here speaks to flakiness. |
| This works on anything but macOS with Docker Desktop | One machine, one OS, one Docker. Colima is untried. |
| The agent has ever investigated evidence this service produced | The 18 evaluation scenarios are generated, not recorded from this service. Connecting the two is future work and is not a claim this project makes. |

The previous version of this section invited the next person to *"run the five recipes once with
Docker up and correct this file where it is wrong."* That has now been done, and the file was
wrong in three places.

## Where §2.6 and OpenTelemetry disagree

The instrumentation is real OpenTelemetry — a real `Tracer`, real spans, real
parent/child context — but §2.6's trace shape is not OTel's. The SDK ships
exporters for OTLP, Zipkin and Jaeger; none writes one file per trace and none
produces those six keys. `evidence/FileSpanExporter.java` is a `SpanExporter`
that projects `SpanData` onto the contract. Four places where that projection
loses something:

**Timestamps.** OTel keeps `startEpochNanos`. §2.6's format is second
precision, so `start` is truncated — spans inside one second cannot be ordered
by `start` alone. `duration_ms` keeps the resolution that matters, and it is
*rounded* rather than truncated, because a 1.9 ms span reporting 1 ms would
distort exactly the number the slow-query fault is judged on. Sub-millisecond
spans report `0`.

**Everything OTel has that the contract does not.** Span kind, status,
events, links, the instrumentation scope and the resource are all dropped.
`service.name` lives on the resource in OTel; the contract's readers want
`attrs.service`, so every span sets that attribute by hand in
`Tracing.start(...)`. Dropping a span's status is the one that costs real
information: an errored span is distinguishable only because this service also
sets an `error` attribute.

**One file per trace, written by merging.** A trace's spans finish at
different times and reach the exporter in several batches, so the file is read
back, merged by `span_id` and rewritten whole on every export. That is correct
at demo scale and wrong at any real scale — it is O(spans²) writes per trace
and it serialises on one lock.

**Ordering.** Spans are sorted by `start`, which is second-precision, with a
*stable* sort so ties keep export order (which is completion order). A
tie-break on `span_id` would be deterministic too, but it would shuffle spans
inside a second by a hex string, which reads as nonsense to a person.

Nothing here required a change to CONTRACT.md. The contract's shape is a strict
simplification of OTel's, and simplifications are implementable.

## Design decisions worth arguing with

**Only the dependencies are containerised.** The API and the worker run on the
host from one jar. Both could be containers, and in production they would be —
but the demo's whole value is stopping, breaking and restarting the service in
a second, and a rebuild and image push between every fault would make that
unusable.

**One jar, two roles, selected by `tracecase.role`.** Two modules would be
tidier. One jar means the two roles cannot drift in how they write evidence,
which is the thing that would break the agent silently.

**`SimpleSpanProcessor`, not batching.** A span is written the moment it ends,
because somebody is tailing those files while a fault is live and a batch delay
of seconds looks like the service has stopped. The cost is a file write per
span.

**Redis is both the cache and the queue.** One dependency produces two
different failure families — a stale key and a growing list — which is what the
fault catalogue needs from a service this small.

**The log writer opens the file per line and holds a lock.** Slow, and it means
a line is never half-written and never interleaved with another thread's. A
corrupt or blank line would shift every line number after it, and a log
locator is `{"file", "line"}` with `line` 1-based — citations already made
would quietly resolve to the wrong bytes.

**Price as `BigDecimal`, cached as its plain string.** Not a float. The demo is
about a wrong *price* being served, and a floating-point price would introduce
a second, uninteresting way to be wrong.
