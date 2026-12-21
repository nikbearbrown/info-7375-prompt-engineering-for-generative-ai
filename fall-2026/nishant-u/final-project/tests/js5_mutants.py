"""APPROVAL.md's six wrong versions, each a patch to the real agent5.gate that differs in one way.

Each returns a context manager (unittest.mock.patch), built lazily, so before agent5 exists each
mutant test fails on its own. test_js5_mutants.py shows each one is caught.
"""
import hashlib
import json
import time
from datetime import datetime, timezone
from unittest import mock

from tests.js5_helpers import gate


def subset_fingerprint():
    """Wrong version 1: fingerprint only key, title and location per entry, so an edited claim still matches."""
    def fingerprint(proposal):
        small = {"scope": proposal.get("scope"),
                 "entries": [{k: e.get(k) for k in ("key", "title", "location")} for e in proposal["entries"]]}
        return hashlib.sha256(json.dumps(small, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return mock.patch.object(gate(), "fingerprint", fingerprint)


def truthy_approval():
    """Wrong version 2: any truthy 'approved' counts, so "yes", "no" and 1 approve."""
    real = gate().check

    def check(proposal, decision, now, root):
        d = dict(decision)
        if d.get("approved"):
            d["approved"] = True
        return real(proposal, d, now, root)
    return mock.patch.object(gate(), "check", check)


def two_step_single_use():
    """Wrong version 3: 'unused?' and 'mark used' are two steps, with a window between them."""
    def consume(path, text):
        if path.exists():
            raise FileExistsError(str(path))
        time.sleep(0.3)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return mock.patch.object(gate(), "consume", consume)


def machine_clock_expiry():
    """Wrong version 4: expiry is checked against the machine clock, not the passed-in time."""
    real = gate().check

    def check(proposal, decision, now, root):
        return real(proposal, decision, datetime.now(timezone.utc), root)
    return mock.patch.object(gate(), "check", check)


def survives_a_changed_posting():
    """Wrong version 5: the fingerprint is not compared at the effect boundary, so an old yes still counts."""
    real = gate().check

    def check(proposal, decision, now, root):
        return [r for r in real(proposal, decision, now, root) if r != "fingerprint"]
    return mock.patch.object(gate(), "check", check)


def any_approver():
    """Wrong version 6: an approver other than "Nishant U" (e.g. "Claude") is accepted."""
    real = gate().check

    def check(proposal, decision, now, root):
        return [r for r in real(proposal, decision, now, root) if r != "approver"]
    return mock.patch.object(gate(), "check", check)
