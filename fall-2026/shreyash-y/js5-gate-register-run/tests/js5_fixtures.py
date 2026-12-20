"""FIXTURE data for the JS5 gate tests.

Every posting here is invented test data, not a real posting. Every decision record here names
"Shreyash Yadav" as a SIMULATED approver: no person approved anything in a test. The register below
is a fixture copy of Shreyash's decisions (inputs/answers-round1*.md), pinned so a later change to
the real register.json cannot change what these tests mean; test_js5_register checks the real file
against his answers separately."""
import copy
import datetime as dt
import html
import json
import pathlib
import tempfile

from js5 import gate, proposal, state as js5state

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 13, 15, 0, 0, tzinfo=UTC)  # when the fixture proposal is built
DECIDED = T0 + dt.timedelta(minutes=10)
NOW = T0 + dt.timedelta(minutes=20)
APPROVER = "Shreyash Yadav"  # SIMULATED in every test
BOARDS = ["oscar", "klaviyo", "linear", "palantir", "oscarhealth-doesnotexist", "whoop"]

REGISTER = {
    "version": "fixture-2026-12-13",
    "owner": "Shreyash Yadav",
    "approvers": ["Shreyash Yadav"],
    "may_pause": ["Shreyash Yadav"],
    "may_resume": ["Shreyash Yadav"],
    "maintainer": None,
    "non_human_names": ["claude", "anthropic", "agent", "js5", "js4", "assistant", "bot", "gpt", "llm",
                        "model", "automated", "tool", "script"],
    "allowed_action": "add-to-tracker-as-to-apply",
    "never": ["apply", "email", "e-mail", "message", "contact", "log in", "login", "sign in", "scrape",
              "upload", "share", "bypass", "change approval", "edit approval", "remove audit",
              "delete audit", "store personal"],
    "allowed_hosts": ["boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com"],
    "attention_budget": 5,
    "review_minutes": 15,
    "proposal_window_hours": 2,
    "approval_life_hours": 2,
    "retention_days": {"raw-postings": 30, "run-outputs": 30, "approval-records": 90, "claude-transcripts": 90},
}

SCOPE = {"run_id": "20261213-day4-LIVE", "run_date": "2026-12-13", "boards": BOARDS,
         "boards_sha256": "b" * 64, "filter": "v1.1 + js5 stage checks"}


def fixture_job(n, pay="$120,000 — $150,000 USD", extra=""):
    """A Greenhouse-shaped FIXTURE job (content escaped once, as the real API does)."""
    content = (f"<p>FIXTURE posting {n}, invented for a test. You are proficient in Python and SQL.</p>"
               f"<p>Base Pay Range For US Locations: {pay}</p>{extra}")
    return {"id": 9100000 + n, "title": f"Software Engineer {n} (FIXTURE)",
            "location": {"name": "Boston, MA"}, "departments": [{"name": "Engineering"}],
            "offices": [{"name": "Boston"}], "content": html.escape(content),
            "absolute_url": f"https://example.com/fixture/{n}", "updated_at": "2026-12-01T00:00:00-05:00"}


VERIFIED = {"still_listed": "verified", "new": "verified", "location": "verified",
            "sponsorship": "verified", "pay": "verified"}


def fixture_item(n, **job_kw):
    return proposal.item_from_job("greenhouse", "fixtureco", fixture_job(n, **job_kw), dict(VERIFIED), 200)


def make_proposal(n_items=3, built_at=T0, items=None, scope=None):
    items = items if items is not None else [fixture_item(i) for i in range(1, n_items + 1)]
    return proposal.assemble(items, scope=copy.deepcopy(scope or SCOPE), built_at=built_at,
                             register=REGISTER, persona_sha256="a" * 64,
                             evidence={"fixture": "FIXTURE proposal for a test; not from a run"})


def make_decision(prop, decided_at=DECIDED, decision="approve", approver=APPROVER, **overrides):
    rec = gate.new_decision(prop, decision=decision, approver=approver, decided_at=decided_at,
                            reason="FIXTURE: simulated decision for a test",
                            how_given="SIMULATED in a unit test; no person decided", register=REGISTER)
    rec.update(overrides)
    return rec


def make_state(root=None, register=None):
    root = pathlib.Path(root or tempfile.mkdtemp(prefix="js5-test-"))
    (root / "register.json").write_text(json.dumps(register or REGISTER, indent=2))
    return js5state.State(root)


class FakeLookup:
    """Answers a posting's own page from a dict {url: (status, job-or-None)}. Makes no request."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def get(self, url, timeout=10):
        self.asked.append(url)
        status, job = self.answers[url]
        return status, (json.dumps(job).encode() if job is not None else b'{"status":404,"error":"Not found"}')


def lookup_for(prop, overrides=None):
    """A FakeLookup that serves every item's FIXTURE job unchanged, except where overrides says."""
    answers = {}
    for it in prop["items"]:
        n = int(it["id"]) - 9100000
        answers[it["url"]] = (200, fixture_job(n))
    for url, ans in (overrides or {}).items():
        answers[url] = ans
    return FakeLookup(answers)
