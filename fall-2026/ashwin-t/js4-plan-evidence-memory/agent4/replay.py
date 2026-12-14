"""SEEDED two-day memory replay (PLAN.md section 7 "Seeded alternative"; MY-DECISIONS A6). No network, ever.

Day 1 replays JS2's saved 2026-11-09 list responses; day 2 replays this folder's 2026-12-06 live run (its list
responses and the per-job responses that run actually received). Both days run the normal S1-S6 pipeline in a
separate project root, `seeded-memory-nov9-dec6/`, with its own state, notes, runs and approvals, in namespace
"seeded-nov9-dec6". The live state/ is never opened. Original observation times are kept as the source times;
replay execution times are recorded separately. A URL with no saved response fails as "no response": nothing is
invented. Memory moves only through approve and commit, with the student's own approval, like a live run.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .canon import bytes_hash, utc_now, write_json
from .config import list_url
from .net import ReplayTransport

SEEDED_ROOT = "seeded-memory-nov9-dec6"
NAMESPACE = "seeded-nov9-dec6"
BOARDS = ("klaviyo", "hubspotjobs")
JS2_NOV9 = "../js2-loop-tools-diff/runs/2026-11-09T20-21-52Z-live/raw/greenhouse__{board}__attempt-1.json"
DEC6_RUN = "runs/2026-12-06T18-57-28Z-live"


def day_spec(project: Path, day: int) -> dict:
    project = Path(project)
    if day == 1:
        return {"run_id": "day1-2026-11-09T20-21-52Z-seeded", "observed": "2026-11-09T20:21:52Z",
                "lists": {b: JS2_NOV9.format(board=b) for b in BOARDS}, "per_job": []}
    if day == 2:
        status = json.loads((project / DEC6_RUN / "status.json").read_text())
        checks = json.loads((project / DEC6_RUN / "checks.json").read_text())
        per_job = [{"url": c["url"], "status": c["http_status"], "checked_utc": c["checked_utc"],
                    "raw": f"{DEC6_RUN}/{c['raw']}"} for c in checks["_liveness"] + checks["_absence"]
                   if c["outcome"] == "http"]
        return {"run_id": "day2-2026-12-06T18-57-28Z-seeded", "observed": status["boards"]["greenhouse/klaviyo"]["observed_utc"],
                "lists": {b: f"{DEC6_RUN}/{status['boards'][f'greenhouse/{b}']['source_raw']}" for b in BOARDS},
                "per_job": per_job}
    raise ValueError("day must be 1 or 2")


def prepare_root(project: Path) -> Path:
    project = Path(project)
    root = project / SEEDED_ROOT
    if not root.exists():
        (root / "config").mkdir(parents=True)
        for f in ("boards.json", "budgets.json", "filter.json"):
            shutil.copy(project / "config" / f, root / "config" / f)
        shutil.copy(project / "FILTER.md", root / "FILTER.md")
        (root / "README.md").write_text(
            "# SEEDED memory replay: 2026-11-09 then 2026-12-06\n\n"
            "Everything in this folder is SEEDED: saved responses replayed offline through the normal pipeline, in "
            "namespace `seeded-nov9-dec6`. It is not a live observation and it never touches `../state/`. "
            "See `agent4/replay.py` and each run's `replay-sources.json`.\n")
    return root


def replay_day(project: Path, day: int, sleep=None) -> int:
    from .run import run
    project = Path(project)
    spec = day_spec(project, day)
    root = prepare_root(project)
    table, sources, times = {}, [], {}
    for b, rel in spec["lists"].items():
        body = (project / rel).read_bytes()
        table[list_url(b)] = (200, body)
        times[b] = spec["observed"]
        sources.append({"url": list_url(b), "status": 200, "original_utc": spec["observed"], "from": rel,
                        "sha256": bytes_hash(body)})
    for pj in spec["per_job"]:
        body = (project / pj["raw"]).read_bytes()
        table[pj["url"]] = (pj["status"], body)
        times[pj["url"]] = pj["checked_utc"]
        sources.append({"url": pj["url"], "status": pj["status"], "original_utc": pj["checked_utc"], "from": pj["raw"],
                        "sha256": bytes_hash(body)})
    started = utc_now()
    code = run(root, mode="seeded", transport=ReplayTransport(table), run_id=spec["run_id"], namespace=NAMESPACE,
               source_times=times, sleep=sleep)
    write_json(root / "runs" / spec["run_id"] / "replay-sources.json",
               {"label": "SEEDED replay: saved responses, no network", "day": day, "replay_started_utc": started,
                "replay_finished_utc": utc_now(), "sources": sources,
                "not_saved": "any other URL the run requested had no saved response and failed as no response"})
    return code
