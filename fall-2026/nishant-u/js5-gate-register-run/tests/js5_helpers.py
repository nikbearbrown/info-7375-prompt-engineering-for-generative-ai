"""Shared fakes for the JS5 tests. CONSTRUCTED: every posting, id, hash, date and decision here is made up.

The tests are written from APPROVAL.md and REGISTER.md (2026-12-12), before any JS5 gate code.
They define the contract agent5 must meet:

  agent5.gate      fingerprint(proposal) -> 64 hex chars, SHA-256 of
                       json.dumps(proposal, sort_keys=True, separators=(",", ":"))
                   check(proposal, decision, now, root) -> list of reason codes; [] means it counts.
                       Codes, one per APPROVAL.md predicate condition:
                       "approved"    decision["approved"] is not exactly True
                       "approver"    decision["approver"] is not exactly "Nishant U"
                       "prefix"      decision["typed_prefix"] != decision["fingerprint"][:12]
                       "fingerprint" decision["fingerprint"] != fingerprint(proposal), fresh
                       "expired"     now (passed in, aware) is not before proposal["expires_at"]
                       "revoked"     the decision_id was revoked
                       "used"        approved/<decision_id>.md already exists
                       plus "paused" (a PAUSE file in root) and "decision_id" (not a safe file name)
                   write_approved(root, proposal, decision, now) -> Path of approved/<decision_id>.md.
                       Calls check() and consume() through the module, so tests can patch them.
                       Raises GateRefused (with .reasons) if check() returns any reason, or
                       GateRefused(["used"]) if consume() raises FileExistsError.
                   consume(path, text) -> creates the file atomically; FileExistsError if it exists.
                   revoke(root, decision_id, by, reason, now) -> record dict
                   record(root, outcome, proposal, now, **details) -> record dict, also appended to
                       approved/outcomes.jsonl. outcome is "refuse" (needs reason), "defer" (needs
                       condition, checker, by) or "escalate" (needs to, question). Every record carries
                       outcome, at and fingerprint. A missing detail raises ValueError.
                   paused(root) -> bool; GateRefused; Paused
  agent5.proposal  build(memory, run, created_at) -> proposal. run is {"run_id", "date", "boards",
                       "body_sha256": {source_url: sha256}}. Entries are the memory postings with status
                       "live", filter_verdict "accept" and filter_version 2, sorted by key.
                       expires_at = created_at + 48 hours.
  agent5.attention queue(entries, budget=8) -> {"order": str, "shown": [entries], "deferred": [keys]}
  agent5.evaluate  judge(candidate) -> {"key", "outcome": "skip"|"defer"|"keep", "check", "reason", ...}
  agent5.run       run(root, run_id, client, clock): raises gate.Paused before any request if paused.

Modules are imported lazily, so before agent5 exists every test fails on its own.
No test touches the network and no test reads the machine clock: time is always passed in.
"""
import copy
import importlib
import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

APPROVER = "Nishant U"
CHECKS = {"filter", "liveness", "location", "authorization", "keyword"}

# A constructed clock far from the real date, so a test that silently used the machine clock fails.
CREATED = datetime(2099, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
EXPIRES = CREATED + timedelta(hours=48)
BEFORE_EXPIRY = EXPIRES - timedelta(seconds=1)

GH_FAIRE = "https://boards-api.greenhouse.io/v1/boards/faire/jobs?content=true"
GH_INSTACART = "https://boards-api.greenhouse.io/v1/boards/instacart/jobs?content=true"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/poshmark"
BOARDS = ["greenhouse:faire", "greenhouse:instacart", "ashby:poshmark"]


def mod(name):
    return importlib.import_module(f"agent5.{name}")


def gate():
    return mod("gate")


def tmp(testcase):
    d = tempfile.TemporaryDirectory()
    testcase.addCleanup(d.cleanup)
    return Path(d.name)


def key(i):
    return f"greenhouse:faire:{9000000100 + i}"


def entry(i, **over):
    """One CONSTRUCTED shortlist entry with every field APPROVAL.md lists."""
    e = {
        "key": key(i),
        "title": f"Constructed Data Scientist {i}",
        "location": "San Francisco, CA",
        "body_sha256": f"{i:064x}",
        "filter_verdict": "accept",
        "filter_version": 2,
        "claims": [
            {"claim": "location", "value": "San Francisco, CA", "verdict": "verified",
             "evidence": {"kind": "quote", "field": "location.name", "quote": "San Francisco, CA"}},
            {"claim": "pay", "value": {"currency": "USD", "min": 100000.0 + i, "max": 150000.0},
             "verdict": "verified", "evidence": {"kind": "quote", "field": "content", "quote": "$100,000"}},
        ],
        "status": "live",
        "last_seen": "2099-01-01T11:00:00+00:00",
    }
    e.update(over)
    return e


def proposal(n=3):
    return {
        "run_id": "2099-01-01-constructed",
        "run_date": "2099-01-01",
        "scope": {"boards": list(BOARDS)},
        "created_at": CREATED.isoformat(),
        "expires_at": EXPIRES.isoformat(),
        "entries": [entry(i) for i in range(1, n + 1)],
    }


def decision(p, decision_id="d-0001", **over):
    """A SIMULATED decision record for proposal p, labeled as a fixture. Not a person's approval."""
    fp = gate().fingerprint(p)
    d = {
        "decision_id": decision_id,
        "approved": True,
        "approver": APPROVER,
        "typed_prefix": fp[:12],
        "fingerprint": fp,
        "recorded_at": CREATED.isoformat(),
        "simulated": True,
    }
    d.update(over)
    return d


def changed(p, fn):
    q = copy.deepcopy(p)
    fn(q)
    return q


# --- memory v6-shaped records for agent5.proposal.build -----------------------------------------
def mem_record(i, status="live", verdict="accept", version=2, source=GH_FAIRE, last_seen="2099-01-01T11:00:00+00:00"):
    return {
        "title": f"Constructed Data Scientist {i}",
        "status": status,
        "filter_verdict": verdict,
        "filter_version": version,
        "first_seen": "2098-12-01T00:00:00+00:00",
        "last_seen": last_seen,
        "last_checked": None,
        "source": source,
        "facts": [
            {"claim": "location", "value": "San Francisco, CA", "verdict": "verified", "kind": "verbatim",
             "rule": "LOC-substring", "evidence": {"kind": "quote", "field": "location.name", "quote": "San Francisco, CA"}},
        ],
    }


def memory():
    return {
        "version": 6,
        "postings": {
            key(1): mem_record(1),
            key(2): mem_record(2),
            key(3): mem_record(3, verdict="reject"),
            key(4): mem_record(4, status="gone"),
            key(5): mem_record(5, status="unconfirmed"),
            key(6): mem_record(6, version=1),
        },
    }


def run_info():
    return {"run_id": "2099-01-01-constructed", "date": "2099-01-01", "boards": list(BOARDS),
            "body_sha256": {GH_FAIRE: "a" * 64, GH_INSTACART: "b" * 64, ASHBY: "c" * 64}}


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


# --- candidates for agent5.evaluate.judge -----------------------------------------------------
def candidate(**over):
    """A CONSTRUCTED candidate that should be kept: accepted, live, US, no restriction, no false friend."""
    c = {
        "key": "greenhouse:faire:9000000200",
        "title": "Senior Data Scientist",
        "location": "San Francisco, CA",
        "text": "You will build models in Python and SQL with the analytics team.",
        "status": "live",
        "filter_verdict": "accept",
        "filter_rule": None,
        "constructed": True,
    }
    c.update(over)
    return c
