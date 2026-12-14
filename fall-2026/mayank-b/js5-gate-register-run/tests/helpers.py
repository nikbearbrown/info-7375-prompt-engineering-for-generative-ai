"""Offline fixtures: a two-posting proposal, a fake fetcher, SIMULATED decisions, a fixture clock."""
from __future__ import annotations

import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from js5 import canon, gate, proposal as prop
from js5.execute import scope_hashes

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)   # fixture clock: never the real time
SIM = "SIMULATED, not a person"


def gh_job(i, title="Research Engineer, Evals", updated="2026-12-01T10:00:00-05:00", content="&lt;p&gt;Python, SQL, LLM evaluation.&lt;/p&gt;"):
    return {"id": i, "title": title, "location": {"name": "Boston, MA"}, "absolute_url": f"https://job-boards.greenhouse.io/x/jobs/{i}",
            "updated_at": updated, "content": content, "metadata": [{"name": "Location Type", "value": "Hybrid"}]}


def sandbox() -> Path:
    """A temp copy of config/, persona/ and src/ so scope hashes are real and writes stay out of the repo."""
    d = Path(tempfile.mkdtemp(prefix="js5-test-"))
    for sub in ("config", "persona", "src"):
        shutil.copytree(ROOT / sub, d / sub, ignore=shutil.ignore_patterns("__pycache__"))
    return d


def make_proposal(root: Path, jobs: list[dict]) -> dict:
    items = []
    for j in jobs:
        p = {"id": str(j["id"]), "title": j["title"], "location": j["location"]["name"], "url": j["absolute_url"],
             "updated": j["updated_at"], "text": prop.boards.html_to_text(j["content"])}
        items.append({**prop.item_fields("greenhouse/x", p, "live", j["content"]), "rule": "8-keep", "why": "fixture", "sponsorship": "none",
                      "sponsorship_spans": [], "score": 3})
    p = {"proposal_id": "P-FIXTURE", "created_at": gate.fmt_utc(T0), "run_id": "fixture",
         "scope": {"data": "FIXTURE", "boards": [], **scope_hashes(root)}, **prop.ACTION,
         "expires_policy": "24h", "budget_items_per_review": 10, "items": items, "queued": [], "held": [], "counts": {}}
    p["fingerprint"] = canon.fingerprint(p)
    return p


def approve(p: dict, *, at=T0, approver=gate.APPROVER, **over) -> dict:
    d = gate.make_decision(proposal_id=p["proposal_id"], fingerprint=p["fingerprint"], outcome="approve", approver=approver,
                           decided_at=at, confirm=p["fingerprint"][:12], how=SIM, recorded_by="test", simulated=True)
    d.update(over)
    return d


class FakeFetch:
    """Serves /jobs/<id> from a dict of current jobs; a missing id answers 404."""
    def __init__(self, jobs: dict):
        self.jobs, self.calls = jobs, []

    def __call__(self, url, timeout):
        self.calls.append(url)
        pid = url.rstrip("/").split("/")[-1]
        if pid in self.jobs:
            return 200, json.dumps(self.jobs[pid]).encode()
        return 404, b'{"status":404}'
