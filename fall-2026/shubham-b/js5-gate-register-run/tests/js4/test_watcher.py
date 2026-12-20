"""W4 under review item C1: missing stays checkable, relisted is not new, 404 gone."""

from __future__ import annotations

import json
import time
from pathlib import Path

from job_search_agent.js4 import memory as memory_mod
from job_search_agent.js4 import plan as plan_mod
from job_search_agent.js4.watcher import LIST_URL, Budget, Watcher
from tests.conftest import REPO_ROOT

BOARD = "greenhouse/stripe"
URL = LIST_URL["greenhouse"].format(t="stripe")


def body(ids: list[int]) -> bytes:
    jobs = [
        {
            "id": i,
            "title": "Software Engineer",
            "location": {"name": "Seattle, WA"},
            "content": "&lt;p&gt;Python&lt;/p&gt;",
            "first_published": "2026-11-20T00:00:00Z",
            "departments": [],
        }
        for i in ids
    ]
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode()


def day(tmp: Path, ids: list[int], gone: set[int], run: str) -> dict:
    plan = plan_mod.load(REPO_ROOT / "PLAN.md")
    calls: list[str] = []

    def get(url: str) -> tuple[int | None, bytes | None, str | None]:
        calls.append(url)
        if url == URL:
            return 200, body(ids), None
        return (
            (404, b"", "HTTP_STATUS")
            if int(url.rsplit("/", 1)[1]) in gone
            else (200, b"{}", None)
        )

    w = Watcher(
        REPO_ROOT,
        plan,
        "gh",
        [BOARD],
        tmp / "mem",
        tmp / run / "gh",
        run,
        get,
        Budget(20, 1, time.time() + 60),
        min_postings={BOARD: 1},
    )
    return w.run()


def status(tmp: Path) -> dict[str, str]:
    doc = memory_mod.read_newest(tmp / "mem").doc
    return {
        k.rsplit("/", 1)[1]: r["status"]["value"] for k, r in doc["postings"].items()
    }


def test_missing_gone_relisted_across_days(tmp_path: Path) -> None:
    t1 = day(tmp_path, [1, 2, 3, 4], set(), "d1")
    assert t1["counts"]["new"] == 4
    # day 2: 2, 3 and 4 are off the list; the per-job budget is 1, so only the oldest
    # is checked (404 -> gone); the others stay missing (C1: not lost, not new)
    t2 = day(tmp_path, [1], {2, 3, 4}, "d2")
    assert status(tmp_path) == {
        "1": "listed",
        "2": "gone",
        "3": "missing",
        "4": "missing",
    }
    assert t2["budget"]["stopped"] == ["max_per_job_checks"]
    # day 3: 3 is back (relisted, not new); 4 is still off and now gets its check
    t3 = day(tmp_path, [1, 3], {4}, "d3")
    assert status(tmp_path) == {"1": "listed", "2": "gone", "3": "listed", "4": "gone"}
    assert (t3["counts"]["new"], t3["counts"]["relisted"]) == (0, 1)
    doc = memory_mod.read_newest(tmp_path / "mem").doc
    first = doc["postings"]["greenhouse/stripe/3"]["first_seen"]
    assert (
        first["source"]
        != doc["postings"]["greenhouse/stripe/3"]["last_listed"]["source"]
    )
    assert (
        doc["sources"][doc["postings"]["greenhouse/stripe/4"]["status"]["source"]][
            "check"
        ]
        == "K1 per-job"
    )


def test_incomplete_list_changes_nothing(tmp_path: Path) -> None:
    day(tmp_path, [1, 2], set(), "d1")
    before = memory_mod.read_newest(tmp_path / "mem")
    plan = plan_mod.load(REPO_ROOT / "PLAN.md")
    w = Watcher(
        REPO_ROOT,
        plan,
        "gh",
        [BOARD],
        tmp_path / "mem",
        tmp_path / "d2" / "gh",
        "d2",
        lambda u: (503, b"down", "HTTP_STATUS"),
        Budget(20, 15, time.time() + 60),
        min_postings={BOARD: 1},
    )
    t = w.run()
    after = memory_mod.read_newest(tmp_path / "mem")
    assert (
        t["counts"]["boards_incomplete"] == 1 and len(t["requests"]) == 2
    )  # one retry
    assert after.doc["postings"] == before.doc["postings"]
