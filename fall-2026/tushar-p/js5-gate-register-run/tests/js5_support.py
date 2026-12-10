"""Test support: a temporary copy of the JS5 project with small SYNTHETIC evidence.

Nothing here is employer data. Every posting below is invented for the unit tests and is
labeled synthetic inside its bytes. The evaluation's own fixtures are not used by unit tests.
"""

import html
import json
import shutil
from pathlib import Path

from agent import PROJECT_DIR
from agent.gate import SYNTHETIC, approved_dir
from agent.gate.proposal import new_request

LABEL = "SYNTHETIC UNIT-TEST EVIDENCE: invented text, not an employer posting"
OBSERVED = "2026-12-04T17:51:13.000000Z"
T_YES = "2026-12-04T18:00:00.000000Z"
BASE_TEXT = ("We build backend services and a public API for payments. You will write Python and SQL, "
             "operate distributed systems, and improve infrastructure reliability across teams. "
             "New graduates are welcome to apply for this role in our engineering group.")


def make_project(tmp_path: Path) -> Path:
    """tmp/js5 (code + config) and tmp/js1-contract-and-watch/persona (the real fictional persona)."""
    root = tmp_path / "js5"
    root.mkdir()
    for folder in ("agent", "checks", "config"):
        shutil.copytree(PROJECT_DIR / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("requirements.txt", "build-inputs.json"):
        shutil.copy2(PROJECT_DIR / name, root / name)
    persona_src = PROJECT_DIR.parent / "js1-contract-and-watch" / "persona" / "cole-palmer.example.json"
    (tmp_path / "js1-contract-and-watch" / "persona").mkdir(parents=True)
    shutil.copy2(persona_src, tmp_path / "js1-contract-and-watch" / "persona" / "cole-palmer.example.json")
    return root


def gh_job(pid: int, *, title="Backend Engineer, Payments", location="San Francisco, CA", offices=("US",),
           text=BASE_TEXT, extra_sentence=None) -> dict:
    body = text + ((" " + extra_sentence) if extra_sentence else "")
    return {"id": pid, "title": title, "location": {"name": location},
            "offices": [{"id": i, "name": o} for i, o in enumerate(offices)],
            "content": html.escape(f"<p>{body}</p>", quote=False),
            "absolute_url": f"https://stripe.com/jobs/search?gh_jid={pid}",
            "first_published": "2026-11-01T00:00:00-05:00"}


def write_evidence(tmp_path: Path, jobs: list[dict], *, statuses: dict | None = None, name="ev",
                   observed=OBSERVED) -> dict:
    """Write a synthetic greenhouse/stripe listing + meta + memory. Returns paths relative to tmp/js5."""
    ev = tmp_path / name
    raw_dir = ev / "runs" / "run-x" / "raw" / "greenhouse" / "stripe"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "attempt-1.raw").write_text(json.dumps({"_synthetic_label": LABEL, "jobs": jobs}))
    (raw_dir / "attempt-1.meta.json").write_text(json.dumps({
        "_synthetic_label": LABEL, "target": "listing greenhouse/stripe", "observed_at": observed,
        "kind": "response", "status": 200}))
    statuses = statuses or {}
    postings = {}
    for job in jobs:
        value = statuses.get(job["id"], "live")
        postings[f"greenhouse/stripe/{job['id']}"] = {"status": {
            "value": value, "observed_at": observed, "source": "listing:run-x",
            "evidence": "runs/run-x/raw/greenhouse/stripe/attempt-1.raw", "note": f"synthetic {value}"}}
    memory = {"_synthetic_label": LABEL, "format": "js4-memory/1", "postings": postings,
              "boards": {"greenhouse/stripe": {"last_listing": {"value": "accepted"}}}}
    (ev / "memory.json").write_text(json.dumps(memory))
    return {"raw": f"../{name}/runs/run-x/raw/greenhouse/stripe/attempt-1.raw",
            "meta": f"../{name}/runs/run-x/raw/greenhouse/stripe/attempt-1.meta.json",
            "memory": f"../{name}/memory.json", "evidence_bases": [{"prefix": "runs/", "base": f"../{name}/runs/"}]}


def spec(paths: dict, pid) -> dict:
    return {"provider": "greenhouse", "board": "stripe", "id": str(pid),
            "text": {"raw": paths["raw"], "meta": paths["meta"]},
            "status_store": {"path": paths["memory"], "evidence_bases": paths["evidence_bases"]}}


def request(paths: dict, pids, *, proposal_id="p1", revision=1, mode=SYNTHETIC, destination=None,
            action="create_file_once", persona="../js1-contract-and-watch/persona/cole-palmer.example.json") -> dict:
    return new_request(proposal_id=proposal_id, revision=revision, run_id="run-test", mode=mode,
                       destination=destination or f"{approved_dir(mode)}/{proposal_id}-r{revision}.json",
                       persona=persona, postings=[spec(paths, p) for p in pids], action=action)
