"""JS4 run limits (PLAN.md v0.2 section 4). Only Tushar changes these, through a dated PLAN
changelog entry made before the affected run. No config file, worker, reviewer, or posting
text can raise them; nothing reads them from a file.

JS3's agent/limits.py is left unchanged for the inherited single-board loop; JS4's
controller uses only the values below.
"""

MAX_HTTP_ATTEMPTS = 30            # listings, lookups and retries across both watchers
MAX_LOOKUP_TARGETS = 20           # distinct Stripe IDs per run
RUN_SECONDS = 120                 # whole run
NETWORK_STOP_SECONDS = 115        # no new network work starts at or after this point
FINALIZE_RESERVE_SECONDS = RUN_SECONDS - NETWORK_STOP_SECONDS  # 5 s
ATTEMPT_CAP_SECONDS = 10          # per attempt, reduced to the network time left
RETRY_WAIT_SECONDS = 1            # wait before the single retry of a timeout or HTTP 5xx
MAX_RETRIES_PER_TARGET = 1
RETRY_MIN_NETWORK_SECONDS = 2     # inherited JS3 F11 rule: 1 s wait + 1 s attempt must fit
RETRY_MIN_ATTEMPT_SECONDS = 1
MEMORY_CONFLICT_RERUNS = 1        # one re-read and merge after a rejected write

# Listing gate (PLAN section 3). 80% is a chosen review threshold, not measured completeness.
ANOMALY_NUMERATOR = 4
ANOMALY_DENOMINATOR = 5


def as_dict() -> dict:
    return {
        "max_http_attempts": MAX_HTTP_ATTEMPTS,
        "max_lookup_targets": MAX_LOOKUP_TARGETS,
        "run_seconds": RUN_SECONDS,
        "network_stop_seconds": NETWORK_STOP_SECONDS,
        "attempt_cap_seconds": ATTEMPT_CAP_SECONDS,
        "retry_wait_seconds": RETRY_WAIT_SECONDS,
        "max_retries_per_target": MAX_RETRIES_PER_TARGET,
        "memory_conflict_reruns": MEMORY_CONFLICT_RERUNS,
        "anomaly_ratio": f"{ANOMALY_NUMERATOR}/{ANOMALY_DENOMINATOR}",
    }
