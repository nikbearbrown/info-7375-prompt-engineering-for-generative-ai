"""The 12 incident scenarios. Fixed, with their dev / held-out split, BEFORE any model run.

Each scenario: the cause, the starting settings, the fault injected after a quiet warm-up, the traffic,
and which services' logs are captured. `decisive` matches the lines that show the cause itself;
`evidence` matches every line that carries the cause (removed to make the ablated twin)."""

DB_SLOW = {"decisive": r"statement timeout|still waiting for \w+Lock|slow query",
           "evidence": r"statement timeout|still waiting for \w+Lock|slow query|Process holding the lock|STATEMENT:|acquired \w+Lock"}
BAD_CONFIG = {"decisive": r"failed to resolve host|password authentication failed|could not translate host",
              "evidence": r"failed to resolve host|password authentication failed|could not translate host"}
DEPENDENCY = {"decisive": r"payments returned 5\d\d|payments call timed out|card processor|cannot reach payments",
              "evidence": r"payments returned 5\d\d|payments call timed out|card processor|cannot reach payments"}
EXHAUSTION = {"decisive": r"no db connection available",
              "evidence": r"no db connection available"}

WARMUP = {"orders": 4, "checkouts": 2}


def lock(seconds):
    return {"type": "db_lock", "seconds": seconds}


def redeploy_api(**env):
    return {"type": "redeploy", "service": "api", "env": env}


def payments(mode):
    return {"type": "redeploy", "service": "payments", "env": {"PAYMENTS_MODE": mode}}


S = [
    # id       split      cause                   rules       base settings                                         fault                         traffic                                            captured services
    ("dev-01", "dev",     "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "1", "PG_LOG_LOCK_WAITS": "on"},  lock(12),                     {"orders": 6, "concurrency": 2},                    ["db", "api", "gateway"]),
    ("dev-02", "dev",     "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "3"},                              lock(14),                     {"orders": 4, "concurrency": 2},                    ["api", "gateway"]),
    ("dev-03", "dev",     "bad_config",          BAD_CONFIG, {"GATEWAY_RETRIES": "1"},                              redeploy_api(DB_HOST="db-primary"), {"orders": 4, "concurrency": 2},              ["api", "gateway"]),
    ("dev-04", "dev",     "dependency_failure",  DEPENDENCY, {"GATEWAY_RETRIES": "1"},                              payments("error500"),         {"checkouts": 4, "orders": 2, "concurrency": 2},    ["payments", "api", "gateway"]),
    ("dev-05", "dev",     "dependency_failure",  DEPENDENCY, {"GATEWAY_RETRIES": "3"},                              payments("slow"),             {"checkouts": 3, "orders": 2, "concurrency": 3},    ["api", "gateway"]),
    ("dev-06", "dev",     "resource_exhaustion", EXHAUSTION, {"GATEWAY_RETRIES": "1", "DB_POOL_SIZE": "2", "DB_POOL_WAIT_S": "1"}, None,     {"reports": 6, "orders": 6, "concurrency": 8},      ["db", "api", "gateway"]),
    ("dev-07", "dev",     "resource_exhaustion", EXHAUSTION, {"GATEWAY_RETRIES": "3", "DB_POOL_SIZE": "2", "DB_POOL_WAIT_S": "1"}, None,     {"reports": 6, "orders": 6, "concurrency": 8},      ["api", "gateway"]),
    ("ho-01",  "heldout", "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "3"},                              lock(15),                     {"orders": 3, "checkouts": 2, "concurrency": 2},    ["payments", "api", "gateway"]),
    ("ho-02",  "heldout", "bad_config",          BAD_CONFIG, {"GATEWAY_RETRIES": "3"},                              redeploy_api(DB_PASSWORD="wrong"), {"orders": 3, "concurrency": 1},               ["db", "api", "gateway"]),
    ("ho-03",  "heldout", "dependency_failure",  DEPENDENCY, {"GATEWAY_RETRIES": "1"},                              payments("error500"),         {"orders": 3, "checkouts": 3, "concurrency": 2},    ["payments", "api", "gateway"]),
    ("ho-04",  "heldout", "resource_exhaustion", EXHAUSTION, {"GATEWAY_RETRIES": "3", "DB_POOL_SIZE": "1", "DB_POOL_WAIT_S": "1"}, None,     {"reports": 4, "orders": 4, "concurrency": 6},      ["api", "gateway"]),
    ("ho-05",  "heldout", "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "1", "PG_LOG_LOCK_WAITS": "on"},  lock(10),                     {"orders": 4, "checkouts": 3, "concurrency": 3},    ["db", "api", "gateway"]),
    # Held-out set 2, added 2026-12-17 for v2 BEFORE any v2 code (DECISIONS 12-18). Selected by id.
    ("ho-06",  "heldout", "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "1"},                              lock(13),                     {"orders": 5, "checkouts": 1, "concurrency": 2},    ["api", "gateway"]),
    ("ho-07",  "heldout", "bad_config",          BAD_CONFIG, {"GATEWAY_RETRIES": "3"},                              redeploy_api(DB_HOST="postgres-replica"), {"orders": 4, "checkouts": 1, "concurrency": 2}, ["api", "gateway"]),
    ("ho-08",  "heldout", "dependency_failure",  DEPENDENCY, {"GATEWAY_RETRIES": "3"},                              payments("slow"),             {"checkouts": 4, "orders": 1, "concurrency": 2},    ["payments", "api", "gateway"]),
    ("ho-09",  "heldout", "resource_exhaustion", EXHAUSTION, {"GATEWAY_RETRIES": "1", "DB_POOL_SIZE": "2", "DB_POOL_WAIT_S": "1"}, None,     {"reports": 5, "orders": 5, "concurrency": 7},      ["db", "api", "gateway"]),
    ("ho-10",  "heldout", "db_slow",             DB_SLOW,    {"GATEWAY_RETRIES": "3", "PG_LOG_LOCK_WAITS": "on"},  lock(11),                     {"orders": 3, "checkouts": 2, "concurrency": 3},    ["db", "api", "gateway"]),
]

SCENARIOS = {sid: {"id": sid, "split": split, "cause": cause, "rules": rules, "base": base, "fault": fault,
                   "traffic": traffic, "services": services}
             for sid, split, cause, rules, base, fault, traffic, services in S}
