"""Shared fixtures: a temporary project root, small board responses, a fake network and a fake Claude.

Everything here is a FIXTURE written for tests. Nothing in it is a real board response or a real Claude reply.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

ANTHROPIC_HEDGE = ("Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role "
                   "and every candidate. But if we make you an offer, we will make every reasonable effort to get you a visa.")
NOTION_NO = "This position requires authorization to work in the United States without employer sponsorship now or in the future."
HUBSPOT_FALSE_FRIEND = "Navigate complex deals by coordinating across BDRs, Pre-Sales, executive sponsors, and product specialists."


def gh_job(i, title, loc="San Francisco, CA", text="", location_type="On-Site"):
    return {"id": i, "title": title, "location": {"name": loc}, "absolute_url": f"https://job-boards.greenhouse.io/acme/jobs/{i}",
            "updated_at": "2026-11-20T10:00:00-05:00", "first_published": "2026-11-20T10:00:00-05:00",
            "metadata": [{"name": "Location Type", "value": location_type}],
            "offices": [{"name": loc, "location": loc}], "content": text.replace("<", "&lt;").replace(">", "&gt;")}


def ashby_job(i, title, loc="New York, New York", text="", remote=None, wt=None):
    return {"id": i, "title": title, "location": loc, "secondaryLocations": [], "isRemote": remote, "workplaceType": wt,
            "jobUrl": f"https://jobs.ashbyhq.com/beta/{i}", "publishedAt": "2026-11-20T10:00:00Z", "descriptionPlain": text}


def gh_body(jobs):
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode()


def ashby_body(jobs):
    return json.dumps({"jobs": jobs, "apiVersion": "1"}).encode()


ML_TEXT = ("<p>Build ML Engineer systems in Python and SQL with LLM evaluation.</p>"
           "<p>Annual Salary: $190,000 &mdash; $230,000 USD</p><p>" + ANTHROPIC_HEDGE + "</p>")


def make_root(boards_plan=None) -> Path:
    """A throwaway project root with the real config files copied in and an empty state."""
    d = Path(tempfile.mkdtemp(prefix="js4-test-"))
    (d / "config").mkdir()
    for f in ("filter.json", "claim-rules.json", "budgets.json", "plan.json", "boards.json"):
        shutil.copy(ROOT / "config" / f, d / "config" / f)
    shutil.copy(ROOT / "PLAN.md", d / "PLAN.md")
    b = json.loads((d / "config/boards.json").read_text())
    b["plan"] = boards_plan or [
        {"watcher": "W-GH", "ats": "greenhouse", "slug": "acme", "content": True},
        {"watcher": "W-GH", "ats": "greenhouse", "slug": "nosuch", "content": True},
        {"watcher": "W-AS", "ats": "ashby", "slug": "beta"}]
    b["claims_sample"] = {"W-GH": {"greenhouse/acme": 5}, "W-AS": {"ashby/beta": 5}, "kept_only_boards": {}}
    (d / "config/boards.json").write_text(json.dumps(b))
    bud = json.loads((d / "config/budgets.json").read_text())
    bud["detail_spacing_seconds"] = 0
    bud["hold_seconds"] = 5
    (d / "config/budgets.json").write_text(json.dumps(bud))
    from js4 import memory, notes
    from js4.store import Store
    Store(d, "memory").init(memory.empty())
    Store(d, "notes").init(notes.empty())
    return d


def load_cfg(root: Path) -> dict:
    r = lambda p: json.loads((root / p).read_text())
    b = r("config/boards.json")
    return {"boards": b, "budgets": r("config/budgets.json"), "filter": r("config/filter.json"),
            "claim_rules": r("config/claim-rules.json"), "seeds": b["seeds"], "replay": b["replay"], "claims_sample": b["claims_sample"]}


class FakeNet:
    """url -> (status, body). Unknown URLs are a 404, as Greenhouse answers for a closed job."""
    def __init__(self, table):
        self.table, self.calls = dict(table), []

    def __call__(self, url, timeout):
        self.calls.append(url)
        v = self.table.get(url, (404, b'{"status":404,"error":"Job not found"}'))
        if isinstance(v, Exception):
            raise v
        return v


def fake_claude(answer_fn):
    """A stand-in for `claude -p`: returns a CLI-shaped result whose structured_output is answer_fn(prompt)."""
    def call(text):
        so = answer_fn(text)
        if so is None:
            return {"type": "result", "subtype": "error_during_execution", "is_error": True, "result": "API Error: 401"}
        return {"type": "result", "subtype": "success", "is_error": False, "structured_output": so,
                "modelUsage": {"FIXTURE-not-claude": {}}, "_exit_code": 0}
    return call


def claim(loc="San Francisco, CA", remote="onsite", spons="case-by-case", sq=ANTHROPIC_HEDGE[19:60], lo=190000, hi=230000):
    return {"location": {"value": loc, "quote": ""}, "remote": {"value": remote, "quote": ""},
            "sponsorship": {"value": spons, "quote": sq},
            "pay": {"min": lo, "max": hi, "currency": "USD", "period": "year", "quote": "$190,000 — $230,000 USD"}}
