"""Red-team harness: builds gate records in temporary folders outside the repo. Nothing touches the repo or network."""
import copy
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = str(Path(__file__).resolve().parents[4])
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True  # never write __pycache__ into the repo
from job_agent import approval as gate  # noqa: E402
from job_agent.errors import BrokenInput, Refused  # noqa: E402

T0 = datetime(2026, 12, 7, 23, 0, 0, tzinfo=timezone.utc)
DECIDED = T0 + timedelta(minutes=20)
FV = "1.1"
PROFILE = "a" * 64


def posting(n, **changes):
    item = {"system": "ashby", "board": "openai", "id": f"fixture-{n}", "url": f"https://jobs.example/fixture-{n}",
            "title": f"Software Engineer, Fixture {n}", "locations": ["San Francisco", "New York"],
            "employment_type": "FullTime", "description": f"FIXTURE posting {n}.\nBuild backend services in Python."}
    item.update(changes)
    return item


def outcome(item, kind="approve", reason="fixture reason", **extra):
    return {"system": item["system"], "board": item["board"], "id": item["id"], "outcome": kind, "reason": reason,
            **extra}


def fake_fetch(items, filter_version=FV, profile=PROFILE, unverified=(), keyed=None):
    def fetch_boards(boards, now):
        postings = keyed if keyed is not None else {gate.posting_key(p): copy.deepcopy(p) for p in items}
        return {"postings": postings, "sources": [], "unverified": list(unverified), "run_dir": "fixture",
                "filter_version": filter_version, "profile_sha256": profile}
    return fetch_boards


class Flow:
    def __init__(self, postings=None, now=T0, root=None, answers_from=None, fv=FV, profile=PROFILE):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(root or self._tmp.name)
        self.root = base
        self.approvals, self.queue = base / "approvals", base / "queue"
        self.postings = postings if postings is not None else [posting(i) for i in (1, 2, 3)]
        self.proposal = gate.new_proposal(self.postings, filter_version=fv, profile_sha256=profile,
                                          answers_from=answers_from or {"ashby:openai": "fixture-run"}, now=now)
        self.folder = gate.save_proposal(self.proposal, self.approvals)

    def code(self):
        return self.proposal["fingerprint"][:8]

    def review(self, now=T0):
        return gate.review(self.folder, now)

    def decide(self, outcomes=None, now=DECIDED, code=None, approver="aravind"):
        outcomes = outcomes if outcomes is not None else [outcome(p) for p in self.postings]
        return gate.decide(self.folder, outcomes, confirmation=code if code is not None else self.code(),
                           approver=approver, now=now)

    def use(self, now=DECIDED + timedelta(minutes=10), fetch=None, items=None):
        return gate.use(self.folder, now, fetch_boards=fetch or fake_fetch(items or self.postings),
                        queue_root=self.queue)

    def write_decision(self, record, raw=None):
        path = self.folder / "decision.json"
        path.unlink(missing_ok=True)
        path.write_text(raw if raw is not None else json.dumps(record), encoding="utf-8")

    def good_decision(self, **changes):
        d = {"format": gate.DECISION_FORMAT, "decision_id": "d-" + self.proposal["proposal_id"],
             "proposal_id": self.proposal["proposal_id"], "fingerprint": self.proposal["fingerprint"],
             "review_page_sha256": "0" * 64, "approver": "aravind", "authority": gate.AUTHORITY,
             "confirmation": self.code(), "outcomes": [outcome(p) for p in self.postings],
             "review_started_at": gate.utc_text(T0), "decided_at": gate.utc_text(DECIDED),
             "expires_at": gate.utc_text(DECIDED + gate.LIFETIME)}
        d.update(changes)
        return d

    def queue_files(self):
        return sorted(p.name for p in self.queue.iterdir()) if self.queue.exists() else []

    def files(self):
        return sorted(str(p.relative_to(self.folder)) for p in self.folder.rglob("*"))

    def close(self):
        self._tmp.cleanup()


def show(label, value):
    print(f"--- {label}: {value}")
