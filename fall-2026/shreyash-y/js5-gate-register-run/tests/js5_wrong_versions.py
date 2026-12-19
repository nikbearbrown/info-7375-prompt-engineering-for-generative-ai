"""Deliberately wrong gates (Chapter 13's three wrong versions). The tests show each one passing a
case the real gate refuses, so a test that cannot tell them apart from js5/gate.py is too weak.

W1  fingerprints only the six named fields, so a changed shortlist keeps the old fingerprint.
W2  treats any truthy decision value as "approve", so "yes" and even "refuse" approve.
W3  checks the single-use ledger and marks it in two separate steps, so two copies of the agent
    can both pass the check before either marks it (case 11)."""
import hashlib
import json
import time
import types
from contextlib import contextmanager
from unittest import mock

from js5 import gate

SIX = ("action", "target", "reason", "effects", "evidence", "rollback")


def fingerprint_six_fields(prop):
    part = {k: prop.get(k) for k in SIX}
    return hashlib.sha256(json.dumps(part, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@contextmanager
def w1():
    with mock.patch.object(gate, "fingerprint", fingerprint_six_fields):
        yield


def truthy_decision_value(rec):
    return "approve" if rec.get("decision") else None


@contextmanager
def w2():
    with mock.patch.object(gate, "decision_value", truthy_decision_value):
        yield


def _w3_consume(self, decision_id):
    path = self.ledger_dir / f"{decision_id}.used"
    if path.exists():                      # step 1: check
        return False
    time.sleep(0.3)                        # the gap between check and mark, made wide so the race repeats
    path.write_text(json.dumps({"decision_id": decision_id, "impl": "W3 check-then-mark"}))  # step 2: mark
    return True


def act_check_then_mark(prop, decision, now, st):
    st.consume = types.MethodType(_w3_consume, st)
    return gate.act(prop, decision, now, st)
