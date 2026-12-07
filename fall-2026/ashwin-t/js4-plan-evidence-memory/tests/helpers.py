"""Test fixtures: throwaway project roots and SEEDED Greenhouse-shaped responses. No network, ever."""
from __future__ import annotations

import html
import json
import shutil
import tempfile
from pathlib import Path

from agent4.config import job_url, list_url
from agent4.net import ReplayTransport

HERE = Path(__file__).resolve().parent.parent

KEEP_CONTENT = ("<p>Build backend services in Python with PostgreSQL and Docker.</p>"
                "<p>Base pay range for US locations: $120,000 - $150,000 USD per year.</p>")


def job(i, title="Data Analyst", content="<p>Spreadsheets.</p>", loc="Boston, MA"):
    return {"id": i, "title": title, "content": html.escape(content), "location": {"name": loc},
            "absolute_url": f"https://example.invalid/{i}", "updated_at": "2026-11-30T00:00:00-05:00",
            "first_published": "2026-11-01T00:00:00-05:00", "offices": []}


def board(jobs, total=None) -> bytes:
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs) if total is None else total}}).encode()


def make_root() -> Path:
    (HERE / "tests" / "tmp").mkdir(exist_ok=True)   # ignored by git, so a fresh clone or the zip lacks it
    root = Path(tempfile.mkdtemp(prefix="js4-test-", dir=str(HERE / "tests" / "tmp")))
    shutil.copytree(HERE / "config", root / "config")
    shutil.copy(HERE / "FILTER.md", root / "FILTER.md")
    return root


def standard_jobs():
    k = [job(100 + i) for i in range(10)] + [job(8000, "Software Engineer", KEEP_CONTENT)]
    h = [job(500 + i, loc="Remote - USA") for i in range(10)]
    return k, h


def transport(k_jobs, h_jobs, extra=None) -> ReplayTransport:
    table = {list_url("klaviyo"): (200, board(k_jobs)), list_url("hubspotjobs"): (200, board(h_jobs))}
    for j in k_jobs:
        table[job_url("klaviyo", str(j["id"]))] = (200, json.dumps({"id": j["id"]}).encode())
    for j in h_jobs:
        table[job_url("hubspotjobs", str(j["id"]))] = (200, json.dumps({"id": j["id"]}).encode())
    table.update(extra or {})
    return ReplayTransport(table, default_404=True)  # SEEDED: unknown per-job ids answer 404 in tests only


def cleanup(root: Path) -> None:
    shutil.rmtree(root, ignore_errors=True)
