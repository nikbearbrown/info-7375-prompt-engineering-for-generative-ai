# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""Shared test support: network guard, run records, SEEDED fixtures and clock times (not a test module)."""

import datetime
import hashlib
import json
import pathlib
import socket
from unittest import mock

from agent.js3 import job_filter, parsers

JS5_ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = JS5_ROOT / "fixtures"
NOV28_RECORD = JS5_ROOT / "evidence" / "run-records" / "nov28-run-record.json"
# Local only, never committed (REGISTER.md section 1); used only by the case-12 description check.
NOV28_RAW_STRIPE = (JS5_ROOT.parent / "js4-plan-evidence-memory" / "evidence" / "live-raw"
                    / "c7-live-2026-11-28" / "002-listing-stripe.json")

UTC = datetime.timezone.utc


class NetworkBlocked(AssertionError):
    """Raised (and so fails the test) on any attempt to open a network connection."""


def _blocked(*args, **kwargs):
    raise NetworkBlocked(f"network access attempted: {args!r}")


_patchers = []


def block_network():
    for target in (
        "socket.socket.connect",
        "socket.socket.connect_ex",
        "socket.socket.sendto",
        "socket.create_connection",
        "socket.getaddrinfo",
    ):
        patcher = mock.patch(target, _blocked)
        patcher.start()
        _patchers.append(patcher)


def unblock_network():
    while _patchers:
        _patchers.pop().stop()


def at(text):
    """An aware UTC datetime from ISO text."""
    return datetime.datetime.fromisoformat(text).astimezone(UTC)


HOUR = datetime.timedelta(hours=1)
SECOND = datetime.timedelta(seconds=1)

# November 28 listing responses (nov28-run-record.json sources): Databricks 22:54:25.855367, Stripe 22:54:26.535708 UTC.
# Times below keep a margin from both, so they hold whichever listing counts as "oldest relevant" (open question).
NOV28_REVIEW = at("2026-11-28T23:00:00+00:00")


_record_cache = {}


def load_run_record():
    """The committed November 28 run record (a fresh copy each call)."""
    if "nov28" not in _record_cache:
        _record_cache["nov28"] = NOV28_RECORD.read_text(encoding="utf-8")
    return json.loads(_record_cache["nov28"])


def record_posting(record, board, posting_id):
    for p in record["postings"]:
        if p["board"] == board and str(p["posting_id"]) == str(posting_id):
            return p
    return None


def load_fixture(name):
    with open(FIXTURES / name, encoding="utf-8") as f:
        return json.load(f)


def seeded_posting(fixture, case):
    return fixture["cases"][case]


def seeded_verdict(fixture, case):
    """The unchanged JS4 filter's verdict for one SEEDED posting."""
    posting = seeded_posting(fixture, case)
    parsed, _ = parsers.PARSERS[fixture["provider"]](json.dumps({"jobs": [posting]}).encode("utf-8"),
                                                     include_description=True)
    return job_filter.evaluate(parsed[0])


def seeded_run_record(fixture, cases):
    """A SEEDED run record in the same shape as nov28-run-record.json, built by the unchanged filter."""
    raw = json.dumps({"jobs": [fixture["cases"][c] for c in cases]}, sort_keys=True).encode("utf-8")
    postings = []
    for case in cases:
        e = seeded_verdict(fixture, case)
        postings.append({"board": fixture["board"], "posting_id": str(e["id"]), "title": e["title"],
                         "location": e["location"], "verdict": e["verdict"], "score": e["score"],
                         "rules": {r: e["rules"][r]["result"] for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7")},
                         "k2": "not run (SEEDED)", "k3": "not run (SEEDED)"})
    return {"run_id": f"seeded-{fixture['fixture_id']}", "label": "SEEDED",
            "sources": [{"board": fixture["board"], "provider": fixture["provider"],
                         "sha256": hashlib.sha256(raw).hexdigest(), "requested_at": fixture["requested_at"]}],
            "postings": postings, "k1": {"boards": []}}


NO_PHRASES = {"offers": [], "restrictions": []}
