"""Run budget (CONTRACT.md section 4). STUB."""
import time


class Budget:
    def __init__(self, max_calls: int = 40, max_seconds: float = 900, clock=time.monotonic):
        raise NotImplementedError

    def exhausted(self):
        """None while a call is allowed, else "budget_calls" or "budget_time"."""
        raise NotImplementedError

    def spend(self):
        """Record one model call."""
        raise NotImplementedError
