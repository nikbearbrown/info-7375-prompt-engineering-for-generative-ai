# `samples/` — where these bytes came from

Two run folders are committed. **Both are real output captured from this
service.** Neither was hand-written, and neither is complete. This file says
exactly what produced each one and what each one does not prove, because
`tests/test_service_shapes.py` asserts shapes against them and a reader has to
know what a pass is worth.

| Folder | Produced by | Postgres | Redis | Docker |
|---|---|---|---|---|
| `run-selfcheck/` | `EvidenceSelfCheck`, the emitters driven directly | no | no | no |
| `run-live-api/` | the Spring Boot API process, serving real HTTP | **yes** | no | no |

`tests/test_service_shapes.py` checks every folder here that has a `logs/`
directory, so a third capture is covered the moment it is dropped in — and the
test fails if that capture is not described here.

---

## `run-selfcheck/` — real emitters, scripted events

```
cd service
./mvnw -q -DskipTests package
./mvnw -q exec:java -Dexec.args="samples/run-selfcheck"
```

That runs `EvidenceSelfCheck`
(`src/main/java/edu/neu/tracecase/service/evidence/EvidenceSelfCheck.java`),
which drives the same three classes the running service uses and no others:

| File | Written by | Through |
|---|---|---|
| `logs/api.log`, `logs/worker.log` | `JsonLogger` | the same `append()` the API and worker call |
| `traces/<trace_id>.json` | `FileSpanExporter` | a real OpenTelemetry SDK `Tracer` and `SimpleSpanProcessor` |
| `deploys/deploys.json` | `DeployLog` | the same `append()` `Startup` and `AdminController` call |

The trace ids, span ids, parent/child links and `duration_ms` values are
genuinely produced by the OpenTelemetry SDK. The ~180 ms on `db.price.lookup`
is a sleep that actually happened and was actually measured.

**Scripted.** `EvidenceSelfCheck` has no Postgres and no Redis. The *sequence*
of events — a stale cache hit, a skipped invalidation, a slow query, a failed
request — is written out in order by that class, not observed. So the "cache
hit" never touched Redis, the price `19.99` was never stored anywhere, and the
`CannotGetJdbcConnectionException` text is a copy of the shape Hikari produces,
not an exception this process caught.

It exists because the integration risk between the service and the agent is the
byte shapes in CONTRACT.md §2.6, not the business logic — and those shapes can
be proved with no database at all, which is what keeps the test suite offline
and deterministic (CONTRACT.md §0.1, §0.5).

## `run-live-api/` — the real process, with Redis missing

Captured on 2026-12-14 from the actual Spring Boot application: one `java -jar`
process, `TRACECASE_ROLE=api`, `FAULT_BAD_CONFIG=true`, against a real
PostgreSQL 14 started from the Homebrew binaries on a scratch data directory
(port 55432). Three real HTTP requests were served: `GET /price/sku-884`,
`GET /admin/faults`, `POST /admin/faults`.

What this folder is evidence of, and nothing was simulated in it:

- the Spring context starts, binds `ServiceProperties` from the environment,
  and reaches `Startup`;
- JPA connects to Postgres through Hikari and the three demo products are
  really seeded (`"msg":"seeded products"`);
- `DeployLog` really appends two records — the startup rollout and the
  bad-config deploy that `FAULT_BAD_CONFIG=true` arms;
- the `FileSpanExporter` really writes a trace for a live HTTP request, with
  `cache.get` nested under `GET /price/{id}` by OpenTelemetry context.

**Redis was not running**, so the price read fails at the cache lookup. That is
why the trace holds a 500 and `logs/api.log` carries a
`RedisConnectionFailureException` — it is the genuine error path of this
service with its cache gone, not a staged failure. The successful read-through,
the worker draining the queue, and every fault except bad-config are therefore
still unverified. `service/README.md`, "What is verified and what is not", is
the full list.

---

## Regenerating

Re-running either capture rewrites the folder, and every timestamp, trace id,
span id and measured duration will differ — they are real, so they change.
`tests/test_service_shapes.py` asserts shapes, never values, and passes against
any regeneration. To check a run folder from a live demo instead:

```
TRACECASE_SAMPLE_DIR=/path/to/run python3 -m unittest tests.test_service_shapes -q
```
