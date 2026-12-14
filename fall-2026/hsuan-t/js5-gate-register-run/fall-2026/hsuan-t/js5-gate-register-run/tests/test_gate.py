"""Gate decisions (APPROVAL.md Predicate/Outcomes) and the fingerprint rule."""

import copy
import importlib
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Import the JS5 folder directly, so the tests also collect when conftest.py is not loaded.
_JS5_DIR = str(Path(__file__).resolve().parents[1])
if _JS5_DIR not in sys.path:
    sys.path.insert(0, _JS5_DIR)
_decide = importlib.import_module("gate.decide")
Approval, decide = _decide.Approval, _decide.decide
fingerprint_postings = importlib.import_module("gate.fingerprint").fingerprint_postings

NOW = datetime(2026, 12, 12, 12, 0)
POSTINGS = [
    {"board": "acme", "posting_id": 1, "url": "u1", "title": "Software Engineer", "location": "NY", "claims": []},
    {"board": "acme", "posting_id": 2, "url": "u2", "title": "Backend Engineer", "location": "SF", "claims": []},
]
FP = fingerprint_postings(POSTINGS)


def approval(**kw):
    base = dict(cleared_by="Reviewer", approved_fingerprint=FP, approved_at=NOW - timedelta(hours=1),
                actions=frozenset({"run"}), boards=frozenset({"acme"}))
    base.update(kw)
    return Approval(**base)


def test_same_fingerprint_approves():
    assert decide(approval(), fingerprint_postings(copy.deepcopy(POSTINGS)), NOW, "run", {"acme"}).outcome == "approve"


def test_edited_posting_refuses_old_approval():
    edited = copy.deepcopy(POSTINGS)
    edited[0]["title"] += " (edited)"
    assert decide(approval(), fingerprint_postings(edited), NOW, "run", {"acme"}).outcome == "refuse"


def test_expired_approval_refused():
    old = approval(approved_at=NOW - timedelta(hours=73))
    assert decide(old, FP, NOW, "run", {"acme"}).outcome == "refuse"


def test_scope_mismatch_refused():
    assert decide(approval(), FP, NOW, "apply", {"acme"}).outcome == "refuse"
    assert decide(approval(), FP, NOW, "run", {"other"}).outcome == "refuse"


def test_returns_refuse():
    assert decide(approval(approved_fingerprint="0" * 64), FP, NOW, "run", {"acme"}).outcome == "refuse"


def test_returns_defer():
    assert decide(approval(cleared_by="PENDING"), FP, NOW, "run", {"acme"}).outcome == "defer"


def test_returns_escalate():
    assert decide(None, FP, NOW, "run", {"acme"}).outcome == "escalate"
    assert decide(approval(), None, NOW, "run", {"acme"}).outcome == "escalate"


def test_fingerprint_ignores_order_and_notes():
    noted = copy.deepcopy(list(reversed(POSTINGS)))
    noted[0]["claims"] = [{"note": "x"}]
    assert fingerprint_postings(noted) == FP
    assert fingerprint_postings(POSTINGS[:1]) != FP
