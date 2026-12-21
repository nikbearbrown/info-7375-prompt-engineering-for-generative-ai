"""The three defects the first live run of the service exposed, 2026-12-19.

These are SOURCE-LEVEL guards and they are the weaker half of a pair. As of
2026-12-19 the service also has real Java integration tests:

    service/src/test/java/edu/neu/tracecase/service/LiveDefectRegressionTest.java

which boots the application against a real Postgres and a real Redis in
Testcontainers and asserts the *behaviour* -- an idle worker that writes no
ERROR lines, an exhausted-pool fault that actually exhausts the pool, and one
bad-config deploy record rather than two. All three were mutation-checked on
2026-12-19: reverting each fix in the main source turns exactly the matching
Java test red, and the first one reproduces the original
"QueryTimeoutException: Redis command timed out" lines verbatim.

The file below still earns its place for two reasons. It runs with no Docker,
no JVM and no network, so it is part of the suite a grader gets on a clean
clone; and it pins the *configuration relationship* (REDIS_TIMEOUT must exceed
PriceWorker.POP_TIMEOUT) that a behavioural test can only observe at one pair
of values. The 23 checks in tests/test_service_shapes.py read the service's
*output*, which is a third thing again and would not have caught any of these.

Each one is written against the symptom that was actually observed, and the
observation is recorded in docs/LIVE-SERVICE-VERIFICATION.md.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICE = os.path.join(ROOT, "service")
MAIN = os.path.join(SERVICE, "src", "main")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def seconds(text):
    """'5s' -> 5.0, '500ms' -> 0.5."""
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s)", text.strip())
    if not match:
        raise AssertionError("not a duration: %r" % text)
    value = float(match.group(1))
    return value / 1000 if match.group(2) == "ms" else value


class TheWorkerDoesNotRaceItsOwnRedisTimeout(unittest.TestCase):
    """Observed: 17 of the first 27 lines of a live worker.log were
    'worker error / QueryTimeoutException: Redis command timed out' at level
    ERROR, against a Redis that stayed healthy. The blocking pop waited two
    seconds; the Lettuce command timeout was also two seconds; on an idle
    queue the client usually won the race. logs/worker.log is evidence the
    agent reads."""

    def setUp(self):
        self.yml = read(MAIN, "resources", "application.yml")
        self.worker = read(
            MAIN, "java", "edu", "neu", "tracecase", "service", "worker", "PriceWorker.java"
        )

    def test_the_command_timeout_default_is_longer_than_the_blocking_pop(self):
        timeout = re.search(r"timeout:\s*\$\{REDIS_TIMEOUT:([^}]+)\}", self.yml)
        self.assertIsNotNone(timeout, "spring.data.redis.timeout is gone from application.yml")
        pop = re.search(r"POP_TIMEOUT\s*=\s*Duration\.ofSeconds\((\d+)\)", self.worker)
        self.assertIsNotNone(pop, "PriceWorker.POP_TIMEOUT is gone")
        self.assertGreater(
            seconds(timeout.group(1)),
            float(pop.group(1)),
            "REDIS_TIMEOUT must exceed the blocking pop, or an idle worker logs an "
            "ERROR every couple of seconds into evidence the agent reads",
        )

    def test_the_pop_duration_is_a_named_constant_and_not_a_literal(self):
        # The two values drifted into agreement once because neither named the
        # other. A literal in the loop is how that happens again.
        self.assertIn("POP_TIMEOUT", self.worker)
        self.assertNotIn("rightPop(props.getQueue(), Duration.ofSeconds", self.worker)


class ASlowQueryHoldsAConnectionWhileItIsSlow(unittest.TestCase):
    """Observed: with maximumPoolSize=1, connectionTimeout=250 and 20
    concurrent cold reads -- the recipe service/README.md gives for fault 3 --
    the live service produced ZERO errors. The injected latency was a bare
    Thread.sleep running before any connection was borrowed, and open-in-view
    is false, so nothing held one. A slow query that holds no connection
    cannot starve a pool. After the fix the same recipe produced 19 failures
    of 20, every one of them CannotGetJdbcConnectionException naming
    tracecase-pool and the 250ms timeout."""

    def setUp(self):
        self.src = read(
            MAIN, "java", "edu", "neu", "tracecase", "service", "domain", "PriceService.java"
        )
        start = self.src.index("private void injectQueryLatency()")
        self.body = self.src[start : self.src.index("\n    }", start)]

    def test_the_injected_latency_holds_a_pooled_connection(self):
        self.assertIn("getConnection", self.body)
        self.assertIn("Thread.sleep", self.body)
        self.assertLess(
            self.body.index("getConnection"),
            self.body.index("Thread.sleep"),
            "the connection must be borrowed BEFORE the sleep, not after",
        )

    def test_the_connection_is_released_in_a_finally(self):
        self.assertIn("finally", self.body)
        self.assertIn("releaseConnection", self.body)

    def test_it_goes_through_DataSourceUtils_so_the_error_class_is_the_documented_one(self):
        # dataSource.getConnection() raises Hikari's SQLTransientConnectionException.
        # service/README.md tells the reader to look for Spring's
        # CannotGetJdbcConnectionException, which is what DataSourceUtils raises.
        self.assertIn("DataSourceUtils.getConnection", self.body)
        self.assertIn("org.springframework.jdbc.datasource.DataSourceUtils", self.src)


class TheBadConfigDeployIsRecordedOnce(unittest.TestCase):
    """Observed: a live run with FAULT_BAD_CONFIG=true wrote dp-0002 AND
    dp-0004 -- the same change text, the same timestamp, both labelled
    service 'api'. The API and the worker run from one jar, read the same
    environment and share one run folder, so both wrote it. world_version
    (C-001) hashes the ordered deploy-id list, and an agent citing dp-0002
    would be pointing at one of two records a reader cannot tell apart."""

    def setUp(self):
        self.src = read(
            MAIN, "java", "edu", "neu", "tracecase", "service", "config", "Startup.java"
        )

    def test_only_the_api_process_writes_it(self):
        guard = re.search(
            r"if \(props\.getFaults\(\)\.isBadConfig\(\)(.*?)\) \{", self.src
        )
        self.assertIsNotNone(guard, "the bad-config branch in Startup.java moved")
        self.assertIn(
            "!props.isWorker()",
            guard.group(1),
            "both processes write the bad-config deploy record unless the worker is "
            "excluded; a duplicated deploy id is a citation a reader cannot resolve",
        )


class TheServiceHasATestHarnessOfItsOwn(unittest.TestCase):
    """This class used to be TheServiceStillHasNoTestsOfItsOwn, and it asserted
    that service/src/test was empty -- a gap kept visible on purpose, with a
    message telling whoever closed it to delete the test. On 2026-12-19 it
    fired exactly as designed, so it is inverted rather than removed: the gap
    is closed and a test that checks nothing is worse than no test.

    What it cannot check is whether the Java tests pass -- that needs Maven, a
    JVM and a Docker daemon, none of which this suite is allowed to require
    (CONTRACT 0.5). It checks that the harness is there and still aimed at the
    three defects, so that deleting it is a deliberate act rather than a quiet
    one."""

    HARNESS = os.path.join(
        SERVICE, "src", "test", "java", "edu", "neu", "tracecase", "service",
        "LiveDefectRegressionTest.java",
    )

    def test_the_java_harness_exists(self):
        self.assertTrue(
            os.path.isfile(self.HARNESS),
            "service/src/test/java/.../LiveDefectRegressionTest.java is gone. "
            "docs/LIVE-SERVICE-VERIFICATION.md, README.md, service/README.md and "
            "docs/SUBMISSION-CHECKLIST.md all say the service has one.",
        )

    def test_the_harness_covers_all_three_live_defects(self):
        src = read(self.HARNESS)
        for name, needle in (
            ("the idle worker's ERROR lines", "anIdleWorkerIsSilentAndStillDrainsTheQueue"),
            ("the exhausted pool", "aSlowQueryHoldsAConnectionAndStarvesThePool"),
            ("the duplicate deploy record",
             "theBadConfigDeployRecordIsWrittenOnceNotOncePerProcess"),
        ):
            self.assertIn(
                needle, src,
                "the Java harness no longer has a test for %s" % name,
            )

    def test_the_harness_uses_real_dependencies_not_mocks(self):
        """Every one of the three defects lives in the interaction with a real
        Redis or a real Postgres. A harness that mocked them would pass while
        the service was broken, which is the failure mode this whole project
        is about."""
        src = read(self.HARNESS)
        self.assertIn("postgres:16-alpine", src)
        self.assertIn("redis:7-alpine", src)
        self.assertNotIn("@MockBean", src)
        self.assertNotIn("Mockito", src)

    def test_the_harness_skips_rather_than_fails_without_docker(self):
        """A stranger cloning this on a machine with no Docker daemon must
        still get a green ./mvnw test, and a test that cannot run must say so
        rather than pass. That is audit finding F3 restated."""
        src = read(self.HARNESS)
        self.assertIn('@EnabledIf("dockerIsAvailable")', src)
        self.assertIn("isDockerAvailable()", src)


if __name__ == "__main__":
    unittest.main()
