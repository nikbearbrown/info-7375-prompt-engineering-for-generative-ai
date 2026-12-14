package edu.neu.tracecase.service.evidence;

import io.opentelemetry.api.trace.Span;
import io.opentelemetry.context.Scope;

import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Writes one run folder using the three real emitters, with no Postgres, no
 * Redis and no Docker.
 *
 * <p><b>What this is for.</b> The integration risk in this project is not the
 * business logic, it is the byte shapes: if {@code logs/api.log} is not JSONL
 * with the five keys CONTRACT.md 2.6 names, the agent reads nothing and the
 * whole system fails. That risk can be retired without a database. This class
 * drives {@link JsonLogger}, {@link FileSpanExporter} (through a real
 * OpenTelemetry SDK tracer) and {@link DeployLog} -- the same classes, the same
 * code paths, the same writers -- and the output is checked by
 * tests/test_service_shapes.py.
 *
 * <p><b>What this is not.</b> The sequence of events below is scripted, not
 * observed. Nothing here talks to Redis or Postgres, so the cache hit is not a
 * real cache hit and the price was never really stored. The span durations and
 * the timestamps ARE real -- they come from the clock and from sleeps that
 * actually happened. See service/README.md, "What is verified and what is not".
 *
 * <pre>
 *   ./mvnw -q exec:java -Dexec.args="../service/samples/run-selfcheck"
 * </pre>
 */
public final class EvidenceSelfCheck {

    public static void main(String[] args) throws Exception {
        String target = args.length > 0 ? args[0] : System.getProperty("tracecase.run.dir");
        RunDir runDir = RunDir.resolve(target);
        wipe(runDir);

        DeployLog deploys = new DeployLog(runDir);
        JsonLogger apiLog = new JsonLogger(runDir, "api");
        JsonLogger workerLog = new JsonLogger(runDir, "worker");

        try (Tracing apiTracing = Tracing.create(runDir, "api");
             Tracing workerTracing = Tracing.create(runDir, "worker")) {

            // --- deploy history -------------------------------------------
            deploys.append("api", "rollout of price api", "1.0.0");
            deploys.append("worker", "rollout of price worker", "1.0.0");
            deploys.append("api",
                    "price cache ttl 60s -> 3600s, invalidate-on-write removed", "1.4.2");

            apiLog.info("service started", JsonLogger.fields(
                    "role", "api", "version", "1.4.2",
                    "run_dir", runDir.root().toString(), "cache_ttl_s", 3600L));
            workerLog.info("worker started", JsonLogger.fields(
                    "queue", "price-updates", "version", "1.0.0"));

            // --- the worker applies a price update and skips the eviction ---
            Span update = workerTracing.start("worker.price.update", "worker");
            try (Scope ignored = update.makeCurrent()) {
                update.setAttribute("sku", "sku-884");
                update.setAttribute("new", "24.99");
                update.setAttribute("queue_depth", 0L);
                workerLog.info("price update dequeued", JsonLogger.fields(
                        "sku", "sku-884", "new", "24.99",
                        "queue", "price-updates", "queue_depth", 0L));

                Span write = workerTracing.start("db.price.write", "worker");
                try (Scope ignored2 = write.makeCurrent()) {
                    write.setAttribute("sku", "sku-884");
                    Thread.sleep(12);
                    write.setAttribute("old", "19.99");
                    write.setAttribute("new", "24.99");
                    workerLog.info("price update applied", JsonLogger.fields(
                            "sku", "sku-884", "old", "19.99", "new", "24.99"));
                } finally {
                    write.end();
                }

                Span evict = workerTracing.start("cache.invalidate", "worker");
                try (Scope ignored2 = evict.makeCurrent()) {
                    evict.setAttribute("key", "price:sku-884");
                    evict.setAttribute("evicted", false);
                    workerLog.info("cache invalidate skipped", JsonLogger.fields(
                            "key", "price:sku-884",
                            "reason", "ttl policy, invalidate-on-write disabled in 1.4.2"));
                } finally {
                    evict.end();
                }
            } finally {
                update.end();
            }

            // --- a read served from the stale cache --------------------------
            Span read = apiTracing.start("GET /price/{id}", "api");
            try (Scope ignored = read.makeCurrent()) {
                read.setAttribute("sku", "sku-884");
                read.setAttribute("request_id", "req-selfchk1");
                apiLog.info("request start", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", "sku-884",
                        "request_id", "req-selfchk1"));

                Span cacheGet = apiTracing.start("cache.get", "api");
                try (Scope ignored2 = cacheGet.makeCurrent()) {
                    cacheGet.setAttribute("key", "price:sku-884");
                    cacheGet.setAttribute("hit", true);
                    cacheGet.setAttribute("age_s", 2422L);
                    Thread.sleep(3);
                    apiLog.info("cache hit", JsonLogger.fields(
                            "key", "price:sku-884", "value", "19.99", "age_s", 2422L));
                } finally {
                    cacheGet.end();
                }

                read.setAttribute("status", 200);
                read.setAttribute("source", "cache");
                read.setAttribute("price", "19.99");
                apiLog.warn("price mismatch between cache and catalog", JsonLogger.fields(
                        "sku", "sku-884", "cached", "19.99", "catalog", "24.99"));
                apiLog.info("request end", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", "sku-884",
                        "request_id", "req-selfchk1", "status", 200,
                        "price", "19.99", "source", "cache"));
            } finally {
                read.end();
            }

            // --- a read that misses and pays for a slow query ---------------
            Span miss = apiTracing.start("GET /price/{id}", "api");
            try (Scope ignored = miss.makeCurrent()) {
                miss.setAttribute("sku", "sku-885");
                miss.setAttribute("request_id", "req-selfchk2");
                apiLog.info("request start", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", "sku-885",
                        "request_id", "req-selfchk2"));

                Span cacheGet = apiTracing.start("cache.get", "api");
                try (Scope ignored2 = cacheGet.makeCurrent()) {
                    cacheGet.setAttribute("key", "price:sku-885");
                    cacheGet.setAttribute("hit", false);
                    apiLog.info("cache miss", JsonLogger.fields("key", "price:sku-885"));
                } finally {
                    cacheGet.end();
                }

                Span lookup = apiTracing.start("db.price.lookup", "api");
                try (Scope ignored2 = lookup.makeCurrent()) {
                    lookup.setAttribute("sku", "sku-885");
                    lookup.setAttribute("db.statement",
                            "select price from products where sku = ?");
                    // A real sleep, so duration_ms below is a measured number.
                    Thread.sleep(180);
                    lookup.setAttribute("price", "48.50");
                } finally {
                    lookup.end();
                }

                Span fill = apiTracing.start("cache.set", "api");
                try (Scope ignored2 = fill.makeCurrent()) {
                    fill.setAttribute("key", "price:sku-885");
                    fill.setAttribute("ttl_s", 3600L);
                    apiLog.info("cache fill", JsonLogger.fields(
                            "key", "price:sku-885", "value", "48.50", "ttl_s", 3600L));
                } finally {
                    fill.end();
                }

                miss.setAttribute("status", 200);
                miss.setAttribute("source", "db");
                miss.setAttribute("price", "48.50");
                apiLog.info("request end", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", "sku-885",
                        "request_id", "req-selfchk2", "status", 200,
                        "price", "48.50", "source", "db"));
            } finally {
                miss.end();
            }

            // --- a read that fails because the pool is exhausted ------------
            Span failed = apiTracing.start("GET /price/{id}", "api");
            try (Scope ignored = failed.makeCurrent()) {
                failed.setAttribute("sku", "sku-886");
                failed.setAttribute("request_id", "req-selfchk3");
                failed.setAttribute("status", 500);
                failed.setAttribute("error", true);
                apiLog.error("request failed", JsonLogger.fields(
                        "route", "GET /price/{id}", "sku", "sku-886",
                        "request_id", "req-selfchk3", "status", 500,
                        "error_class",
                        "org.springframework.jdbc.CannotGetJdbcConnectionException",
                        "error",
                        "tracecase-pool - Connection is not available, "
                                + "request timed out after 250ms"));
            } finally {
                failed.end();
            }
        }

        System.out.println("run folder: " + runDir.root());
        System.out.println("  logs/api.log      " + countLines(runDir.logFile("api")) + " lines");
        System.out.println("  logs/worker.log   " + countLines(runDir.logFile("worker")) + " lines");
        System.out.println("  traces/           " + countFiles(runDir.root().resolve("traces"))
                + " files");
        System.out.println("  deploys/deploys.json written");
    }

    /** A self-check appends to nothing: a half-overwritten run folder is a lie. */
    private static void wipe(RunDir runDir) throws IOException {
        for (String sub : new String[]{"logs", "traces", "deploys"}) {
            Path dir = runDir.root().resolve(sub);
            try (DirectoryStream<Path> stream = Files.newDirectoryStream(dir)) {
                for (Path entry : stream) {
                    Files.deleteIfExists(entry);
                }
            }
        }
    }

    private static long countLines(Path path) throws IOException {
        return Files.isRegularFile(path) ? Files.readAllLines(path).size() : 0;
    }

    private static long countFiles(Path dir) throws IOException {
        try (java.util.stream.Stream<Path> stream = Files.list(dir)) {
            return stream.count();
        }
    }

    private EvidenceSelfCheck() {
    }
}
