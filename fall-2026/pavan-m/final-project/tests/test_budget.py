"""Budget (CONTRACT.md section 4)."""
from citeline.budget import Budget


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_call_cap():
    b = Budget(max_calls=2, max_seconds=900, clock=Clock())
    assert b.exhausted() is None
    b.spend(); b.spend()
    assert b.exhausted() == "budget_calls"


def test_time_cap():
    c = Clock()
    b = Budget(max_calls=40, max_seconds=900, clock=c)
    c.t = 899.0
    assert b.exhausted() is None
    c.t = 900.0
    assert b.exhausted() == "budget_time"


def test_defaults_match_decisions():
    b = Budget(clock=Clock())
    for _ in range(39):
        b.spend()
    assert b.exhausted() is None
    b.spend()
    assert b.exhausted() == "budget_calls"
