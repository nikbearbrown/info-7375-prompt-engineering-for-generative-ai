"""Each APPROVAL.md wrong version is caught: the same check passes on the real gate and fails on the mutant.
CONSTRUCTED proposals and SIMULATED decisions."""
import shutil
import tempfile
import threading
import unittest
from datetime import timedelta
from pathlib import Path

from tests import js5_mutants
from tests.js5_helpers import BEFORE_EXPIRY, CREATED, EXPIRES, changed, decision, gate, memory, mod, proposal, run_info


_ROOTS = []


def _root():
    d = Path(tempfile.mkdtemp())
    _ROOTS.append(d)
    return d


def _refused(root, p, d, now=BEFORE_EXPIRY):
    try:
        gate().write_approved(root, p, d, now)
    except gate().GateRefused as e:
        return e.reasons
    raise AssertionError("the gate wrote an approved file it should have refused")


def check_edited_claim_is_refused():
    p = proposal()
    d = decision(p)
    q = changed(p, lambda x: x["entries"][0]["claims"][1].update(verdict="contradicted"))
    assert "fingerprint" in _refused(_root(), q, d)


def check_truthy_values_do_not_approve():
    p = proposal()
    for value in ("yes", "no", 1):
        assert "approved" in _refused(_root(), p, decision(p, approved=value)), value


def check_concurrent_use_writes_once():
    root, p = _root(), proposal()
    d = decision(p)
    barrier, wins = threading.Barrier(2), []

    def attempt():
        barrier.wait()
        try:
            gate().write_approved(root, p, d, BEFORE_EXPIRY)
            wins.append(1)
        except gate().GateRefused:
            pass

    threads = [threading.Thread(target=attempt) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert len(wins) == 1, f"{len(wins)} attempts wrote the approved file"


def check_expiry_uses_the_passed_in_time():
    p = proposal()   # expires 2099-01-03; the machine clock is decades earlier
    assert "expired" in _refused(_root(), p, decision(p), now=EXPIRES + timedelta(days=1))


def check_changed_posting_voids_approval():
    m = memory()
    p1 = mod("proposal").build(m, run_info(), CREATED)
    d = decision(p1)
    m["postings"][p1["entries"][0]["key"]]["status"] = "unconfirmed"
    m["postings"][p1["entries"][1]["key"]]["last_seen"] = "2099-01-01T12:30:00+00:00"
    p2 = mod("proposal").build(m, run_info(), CREATED)
    assert "fingerprint" in _refused(_root(), p2, d)


def check_only_nishant_u_approves():
    p = proposal()
    for who in ("Claude", "Claude Code", "automation"):
        assert "approver" in _refused(_root(), p, decision(p, approver=who)), who


CASES = [
    ("1 subset fingerprint", js5_mutants.subset_fingerprint, check_edited_claim_is_refused),
    ("2 truthy approval", js5_mutants.truthy_approval, check_truthy_values_do_not_approve),
    ("3 two-step single use", js5_mutants.two_step_single_use, check_concurrent_use_writes_once),
    ("4 machine-clock expiry", js5_mutants.machine_clock_expiry, check_expiry_uses_the_passed_in_time),
    ("5 survives a changed posting", js5_mutants.survives_a_changed_posting, check_changed_posting_voids_approval),
    ("6 any approver", js5_mutants.any_approver, check_only_nishant_u_approves),
]


class WrongVersionsAreCaught(unittest.TestCase):
    def tearDown(self):
        while _ROOTS:
            shutil.rmtree(_ROOTS.pop(), ignore_errors=True)

    def test_each_check_passes_on_the_real_gate(self):
        for name, _, check in CASES:
            with self.subTest(name=name):
                check()

    def test_each_wrong_version_is_caught(self):
        for name, mutant, check in CASES:
            with self.subTest(name=name):
                with mutant():
                    with self.assertRaises(AssertionError):
                        check()


if __name__ == "__main__":
    unittest.main()
