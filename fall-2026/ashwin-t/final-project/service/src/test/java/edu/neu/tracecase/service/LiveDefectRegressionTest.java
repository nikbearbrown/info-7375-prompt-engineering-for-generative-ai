package edu.neu.tracecase.service;

import edu.neu.tracecase.service.domain.PriceService;
import edu.neu.tracecase.service.domain.ProductRepository;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIf;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.CannotGetJdbcConnectionException;
import org.testcontainers.DockerClientFactory;
import org.testcontainers.containers.GenericContainer;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;

import java.io.IOException;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The three defects the first live run of this service exposed, 2026-12-19,
 * pinned by tests that actually run the service.
 *
 * <p><b>Why this class exists.</b> Until 2026-12-19 {@code service/src/test}
 * was empty: {@code ./mvnw test} ran nothing. The only automated check on this
 * service was {@code tests/test_service_shapes.py}, which reads the service's
 * <i>output</i> and would not have caught any of the three, and
 * {@code tests/test_service_live_defects.py}, which asserts against the
 * <i>source text</i> -- a guard against a careless edit, not evidence that the
 * behaviour is right. Every one of these three defects was invisible to both
 * and needed a real Postgres and a real Redis to reproduce. The observations
 * they are written against are recorded in
 * {@code docs/LIVE-SERVICE-VERIFICATION.md}.
 *
 * <p><b>What each test would have done before the fix</b>, which is the only
 * thing that makes a regression test worth its runtime:
 *
 * <ol>
 *   <li>the idle worker would have written ERROR lines into {@code worker.log}
 *       every two seconds against a healthy Redis;</li>
 *   <li>the exhausted-pool fault would have produced zero errors, so the
 *       scenario it backs could not fire at all;</li>
 *   <li>the bad-config run would have written the TTL change twice, under two
 *       deploy ids a reader cannot tell apart.</li>
 * </ol>
 *
 * <p><b>Nothing frozen is touched.</b> {@code service/} is not in
 * {@code freeze-1-2026-12-18}, the evaluation does not read it, and the 18
 * scenarios in {@code faults/catalogue.json} are generated rather than recorded
 * from this service. No evaluation number can move because of this file.
 *
 * <p><b>Skipped without Docker</b>, deliberately: a stranger cloning this
 * repository on a machine with no Docker daemon must still get a green
 * {@code ./mvnw test}, and a test that cannot run is reported as skipped rather
 * than quietly passing. That is the same failure this project caught in its own
 * Python suite (audit finding F3).
 */
@EnabledIf("dockerIsAvailable")
@DisplayName("the three defects a live run found, 2026-12-19")
class LiveDefectRegressionTest {

    /**
     * docker-java 3.x, which Testcontainers 1.19.x pins, defaults to Docker
     * Engine API 1.32. Docker 29 answers 1.32 with HTTP 400 -- its
     * MinAPIVersion is 1.40 -- so Testcontainers reports "Could not find a
     * valid Docker environment" on a machine where {@code docker info} works
     * perfectly. 1.41 is understood by every Docker from 20.10 to 29.
     *
     * <p>In a static block because {@link #dockerIsAvailable()} is a JUnit
     * {@code @EnabledIf} condition and runs before any {@code @BeforeAll}.
     * Left alone if the environment already says otherwise.
     */
    static {
        if (System.getProperty("api.version") == null
                && System.getenv("DOCKER_API_VERSION") == null) {
            System.setProperty("api.version", "1.41");
        }
    }

    static boolean dockerIsAvailable() {
        try {
            return DockerClientFactory.instance().isDockerAvailable();
        } catch (RuntimeException e) {
            return false;
        }
    }

    private static PostgreSQLContainer<?> postgres;
    private static GenericContainer<?> redis;

    /** The same images service/docker-compose.yml names. */
    @BeforeAll
    static void startDependencies() {
        postgres = new PostgreSQLContainer<>(DockerImageName.parse("postgres:16-alpine"))
                .withDatabaseName("tracecase")
                .withUsername("tracecase")
                .withPassword("tracecase");
        postgres.start();

        redis = new GenericContainer<>(DockerImageName.parse("redis:7-alpine"))
                .withExposedPorts(6379);
        redis.start();
    }

    @AfterAll
    static void stopDependencies() {
        if (redis != null) {
            redis.stop();
        }
        if (postgres != null) {
            postgres.stop();
        }
    }

    // ---------------------------------------------------------------- boot

    /**
     * Boots the real application against the two containers.
     *
     * <p>{@code WebApplicationType.NONE}: none of the three defects is in the
     * HTTP layer, and not starting Tomcat keeps these tests off port 8080,
     * which a developer may well have the demo running on.
     */
    private ConfigurableApplicationContext boot(Path runDir, String role, String... extra) {
        List<String> args = new ArrayList<>(List.of(
                "--spring.datasource.url=" + postgres.getJdbcUrl(),
                "--spring.datasource.username=" + postgres.getUsername(),
                "--spring.datasource.password=" + postgres.getPassword(),
                "--spring.data.redis.host=" + redis.getHost(),
                "--spring.data.redis.port=" + redis.getMappedPort(6379),
                "--tracecase.run-dir=" + runDir.toAbsolutePath(),
                "--tracecase.role=" + role,
                "--spring.main.banner-mode=off"));
        args.addAll(List.of(extra));
        return new SpringApplicationBuilder(ServiceApplication.class)
                .web(WebApplicationType.NONE)
                .run(args.toArray(new String[0]));
    }

    private static List<String> lines(Path file) throws IOException {
        if (!Files.isRegularFile(file)) {
            return List.of();
        }
        return Files.readAllLines(file, StandardCharsets.UTF_8).stream()
                .filter(line -> !line.isBlank())
                .collect(Collectors.toList());
    }

    // ------------------------------------------------------------ defect 1

    /**
     * Observed on 2026-12-19: 17 of the first 27 lines of a live
     * {@code worker.log} were {@code "worker error" /
     * QueryTimeoutException: Redis command timed out} at level ERROR, against a
     * Redis that was healthy throughout. The blocking pop waited two seconds
     * and the Lettuce command timeout was also two seconds, so on an idle queue
     * the client usually won the race. {@code logs/worker.log} is evidence the
     * agent reads, so those lines are not cosmetic: a scenario recorded from a
     * live run would bury its planted fault in unrelated noise.
     */
    @Test
    @DisplayName("1. an idle worker against a healthy Redis logs no errors, and still works")
    void anIdleWorkerIsSilentAndStillDrainsTheQueue() throws Exception {
        Path runDir = Files.createTempDirectory("tracecase-worker-idle");

        try (ConfigurableApplicationContext ctx = boot(runDir, "worker")) {
            // Four pop cycles at the two-second POP_TIMEOUT. Before the fix
            // each one raced the command timeout and usually lost.
            TimeUnit.SECONDS.sleep(8);

            Path log = runDir.resolve("logs").resolve("worker.log");
            List<String> idle = lines(log);

            assertTrue(idle.stream().anyMatch(l -> l.contains("\"msg\": \"worker started\"")
                            || l.contains("\"msg\":\"worker started\"")),
                    "the worker never started, so a silent log proves nothing. Log was:\n"
                            + String.join("\n", idle));

            List<String> errors = idle.stream()
                    .filter(l -> l.contains("\"level\": \"error\"") || l.contains("\"level\":\"error\""))
                    .collect(Collectors.toList());
            assertEquals(List.of(), errors,
                    "an idle worker wrote " + errors.size() + " ERROR line(s) into evidence the "
                            + "agent reads. spring.data.redis.timeout must exceed "
                            + "PriceWorker.POP_TIMEOUT.");

            // Silence is only good if the worker is alive. Prove it.
            StringRedisTemplate redisTemplate = ctx.getBean(StringRedisTemplate.class);
            ProductRepository products = ctx.getBean(ProductRepository.class);
            redisTemplate.opsForList().leftPush("price-updates",
                    "{\"sku\":\"sku-885\",\"price\":\"77.77\"}");

            BigDecimal applied = null;
            for (int i = 0; i < 40 && applied == null; i++) {
                TimeUnit.MILLISECONDS.sleep(250);
                BigDecimal price = products.findById("sku-885")
                        .map(p -> p.getPrice()).orElse(null);
                if (price != null && price.compareTo(new BigDecimal("77.77")) == 0) {
                    applied = price;
                }
            }
            assertTrue(applied != null,
                    "the worker logged nothing because it was not draining the queue");

            // And it is still silent after doing real work.
            List<String> after = lines(log).stream()
                    .filter(l -> l.contains("\"level\": \"error\"") || l.contains("\"level\":\"error\""))
                    .collect(Collectors.toList());
            assertEquals(List.of(), after, "the worker logged an error while working normally");
        }
    }

    // ------------------------------------------------------------ defect 2

    /**
     * Observed on 2026-12-19: the README's own recipe --
     * {@code FAULT_POOL_SIZE=1 FAULT_POOL_TIMEOUT_MS=250
     * FAULT_SLOW_QUERY_MS=1500} and 20 concurrent cold reads -- produced
     * <b>zero</b> errors, twice. Hikari was configured correctly; the fault was
     * that {@code PriceService.injectQueryLatency()} slept <i>before</i>
     * borrowing a connection, with {@code open-in-view: false} so nothing else
     * held one. A slow query that holds no connection cannot starve a pool,
     * however small the pool is.
     */
    @Test
    @DisplayName("2. the exhausted-pool fault actually exhausts the pool")
    void aSlowQueryHoldsAConnectionAndStarvesThePool() throws Exception {
        Path runDir = Files.createTempDirectory("tracecase-pool");

        try (ConfigurableApplicationContext ctx = boot(runDir, "api",
                "--spring.datasource.hikari.maximum-pool-size=1",
                "--spring.datasource.hikari.connection-timeout=250",
                "--tracecase.faults.slow-query-ms=1500")) {

            PriceService prices = ctx.getBean(PriceService.class);
            StringRedisTemplate redisTemplate = ctx.getBean(StringRedisTemplate.class);

            // Every read must be cold, or most of the 20 never reach Postgres
            // and the fault looks absent when it is merely cached. This is the
            // second half of the same live finding.
            redisTemplate.delete(List.of("price:sku-884", "price:sku-884:written_at"));

            int readers = 20;
            ExecutorService pool = Executors.newFixedThreadPool(readers);
            List<Callable<Throwable>> jobs = new ArrayList<>();
            for (int i = 0; i < readers; i++) {
                jobs.add(() -> {
                    try {
                        prices.read("sku-884");
                        return null;
                    } catch (Throwable t) {
                        return t;
                    }
                });
            }
            List<Future<Throwable>> results = pool.invokeAll(jobs, 60, TimeUnit.SECONDS);
            pool.shutdownNow();

            long starved = 0;
            for (Future<Throwable> result : results) {
                Throwable thrown = result.get();
                if (thrown instanceof CannotGetJdbcConnectionException) {
                    starved++;
                }
            }

            assertTrue(starved > 0,
                    "20 concurrent cold reads against a pool of 1, with a 1500 ms query and a "
                            + "250 ms connection timeout, produced no CannotGetJdbcConnectionException. "
                            + "That is exactly what was observed on 2026-12-19 when the injected "
                            + "latency held no pooled connection: the fault could not fire.");
        }
    }

    // ------------------------------------------------------------ defect 3

    /**
     * Observed on 2026-12-19: a live run with {@code FAULT_BAD_CONFIG=true}
     * produced {@code dp-0002} <b>and</b> {@code dp-0004} -- identical change
     * text, identical timestamps, both labelled {@code service: "api"} --
     * because the API and the worker run from one jar, read the same
     * environment, share one run folder, and {@code Startup.run()} wrote the
     * record unconditionally in both.
     *
     * <p>Not cosmetic here: {@code world_version} (C-001) is a sha256 over the
     * ordered deploy-id list, and an agent citing {@code dp-0002} would be
     * pointing at one of two records a reader cannot tell apart -- which is
     * indistinguishable, from the outside, from the fabricated citation this
     * whole project exists to detect.
     */
    @Test
    @DisplayName("3. two roles sharing one run folder write the bad-config deploy once")
    void theBadConfigDeployRecordIsWrittenOnceNotOncePerProcess() throws Exception {
        Path runDir = Files.createTempDirectory("tracecase-badconfig");
        Path deploys = runDir.resolve("deploys").resolve("deploys.json");

        try (ConfigurableApplicationContext api = boot(runDir, "api",
                "--tracecase.faults.bad-config=true")) {
            // started and recorded
        }

        String afterApi = Files.readString(deploys, StandardCharsets.UTF_8);
        assertEquals(1, countOccurrences(afterApi, "cache ttl"),
                "the API alone should write exactly one TTL-change record");

        try (ConfigurableApplicationContext worker = boot(runDir, "worker",
                "--tracecase.faults.bad-config=true")) {
            // same run folder, same environment, same jar
        }

        String afterBoth = Files.readString(deploys, StandardCharsets.UTF_8);
        assertEquals(1, countOccurrences(afterBoth, "cache ttl"),
                "the worker wrote a second copy of the API's TTL change. Two deploy records a "
                        + "reader cannot tell apart is the defect found live on 2026-12-19:\n"
                        + afterBoth);

        // The worker must still record its own rollout -- the fix is "do not
        // duplicate the API's config change", not "stop writing deploys".
        assertEquals(1, countOccurrences(afterBoth, "rollout of price worker"),
                "the worker stopped recording its own rollout, which is a different bug:\n"
                        + afterBoth);
        assertEquals(1, countOccurrences(afterBoth, "rollout of price api"),
                "the API's own rollout record is missing:\n" + afterBoth);
    }

    private static int countOccurrences(String haystack, String needle) {
        int count = 0;
        int at = haystack.indexOf(needle);
        while (at >= 0) {
            count++;
            at = haystack.indexOf(needle, at + needle.length());
        }
        return count;
    }
}
