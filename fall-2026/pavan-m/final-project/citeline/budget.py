"""Run budget (CONTRACT.md section 4)."""
import time


class Budget:
    def __init__(self, max_calls: int = 40, max_seconds: float = 900, clock=time.monotonic):
        self.max_calls, self.max_seconds, self.clock = max_calls, max_seconds, clock
        self.start, self.calls = clock(), 0

    def exhausted(self):
        """None while a call is allowed, else "budget_calls" or "budget_time"."""
        if self.calls >= self.max_calls:
            return "budget_calls"
        if self.clock() - self.start >= self.max_seconds:
            return "budget_time"
        return None

    def spend(self):
        """Record one model call."""
        self.calls += 1
