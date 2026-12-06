"""Budgets from GATE.md. Only a reviewed commit may change these constants; a run may only lower them."""
import time

from . import Refused

# JS4 PLAN.md v2 section 6. These must equal the `budgets` object in PLAN.md (S0 checks it).
# Raised from JS2's requests=15 by the reviewed v2: 10 boards x 2 (one retry each) + 10 lookups + 2 spare.
MAX_BOARDS = 12
MAX_REQUESTS = 32
MAX_LOOKUPS = 10
MAX_SECONDS = 180
NOTE_CHARS = 300
CAS_RETRIES = 1
SUMMARY_RETRIES = 1
RETRY_WAIT_SECONDS = 5


def limits():
    return {"boards": MAX_BOARDS, "requests": MAX_REQUESTS, "lookups": MAX_LOOKUPS, "seconds": MAX_SECONDS,
            "note_chars": NOTE_CHARS, "cas_retries": CAS_RETRIES, "summary_retries": SUMMARY_RETRIES}


class BudgetExhausted(Exception):
    """Raised before an action that would go over a budget. The action does not happen."""


class Budget:
    def __init__(self, boards=MAX_BOARDS, requests=MAX_REQUESTS, seconds=MAX_SECONDS, lookups=MAX_LOOKUPS,
                 clock=time.monotonic):
        caps = {"boards": MAX_BOARDS, "requests": MAX_REQUESTS, "seconds": MAX_SECONDS, "lookups": MAX_LOOKUPS}
        self.limits = {"boards": boards, "requests": requests, "seconds": seconds, "lookups": lookups}
        for name, value in self.limits.items():
            if not isinstance(value, (int, float)) or value < 0:
                raise Refused(f"budget {name}={value!r} is not a non-negative number")
            if value > caps[name]:
                raise Refused(f"budget {name}={value} is above the PLAN.md limit {caps[name]}; "
                              "only a reviewed commit may raise it")
        self.used = {"boards": 0, "requests": 0, "lookups": 0}
        self.clock = clock
        self.start = clock()

    def spend_lookup(self, what):
        """Counted in addition to the request that carries it (lookups are requests too)."""
        if self.used["lookups"] >= self.limits["lookups"]:
            raise BudgetExhausted(f"lookups budget {self.limits['lookups']} reached before {what}")
        self.used["lookups"] += 1

    def elapsed(self):
        return self.clock() - self.start

    def start_board(self, key):
        if self.used["boards"] >= self.limits["boards"]:
            raise BudgetExhausted(f"boards budget {self.limits['boards']} reached before {key}")
        self.used["boards"] += 1

    def spend_request(self, what):
        """Check, then count. Called before the request goes out, so an over-budget request never happens."""
        if self.used["requests"] >= self.limits["requests"]:
            raise BudgetExhausted(f"requests budget {self.limits['requests']} reached before {what}")
        if self.elapsed() >= self.limits["seconds"]:
            raise BudgetExhausted(f"seconds budget {self.limits['seconds']} reached before {what}")
        self.used["requests"] += 1

    @staticmethod
    def describe(snapshot):
        return ", ".join(f"{name} {used}" for name, used in snapshot.items())

    def snapshot(self):
        return {"boards": f"{self.used['boards']}/{self.limits['boards']}",
                "requests": f"{self.used['requests']}/{self.limits['requests']}",
                "lookups": f"{self.used['lookups']}/{self.limits['lookups']}",
                "seconds": f"{self.elapsed():.1f}/{self.limits['seconds']}"}
