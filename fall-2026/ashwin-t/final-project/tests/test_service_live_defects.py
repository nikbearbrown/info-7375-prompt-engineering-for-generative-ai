"""The three defects the first live run of the service exposed, 2026-12-19.

service/src/test is EMPTY. There are no Java tests, so nothing in this project
compiles the service's intent into an assertion -- the 23 checks in
tests/test_service_shapes.py read its *output*, which is a different thing and
would not have caught any of the three faults below. Until the service has a
test harness of its own, these are source-level guards: crude, but they fail
loudly if someone reintroduces a defect that took a live stack to find.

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


class TheServiceStillHasNoTestsOfItsOwn(unittest.TestCase):
    """Not a defect to fix here -- a gap to keep visible. If someone adds a
    Java test harness, this test fails and should be deleted along with the
    paragraph it is named after in docs/LIVE-SERVICE-VERIFICATION.md."""

    def test_service_src_test_is_empty(self):
        tests = os.path.join(SERVICE, "src", "test")
        found = []
        for base, _dirs, files in os.walk(tests):
            found += [os.path.join(base, f) for f in files if f.endswith(".java")]
        self.assertEqual(
            found,
            [],
            "service/src/test now holds Java tests. Good -- delete this test and "
            "update docs/LIVE-SERVICE-VERIFICATION.md, which says there are none.",
        )


if __name__ == "__main__":
    unittest.main()
