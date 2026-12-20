"""JS4 commands: ``uv run python -m job_search_agent.js4 <command>``.

plan-check  check PLAN.md's graph: acyclic, no hidden dependency, every input produced
seed        S0, once: memory v1 from the four saved 2026-11-11 responses
            (labelled seeded)
run         one day-run: both watchers in parallel, then O1-O5 (live network)
watch       one watcher (started by ``run``; not meant to be run by hand)
plant       copy a run's real summary, plant a wrong number, run O3 on the copy
premortem   the forced stale write and the injected posting, on a copy of the memory
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

from job_search_agent.js4 import plan as plan_mod
from job_search_agent.js4.run import check_summary, dump, run_day
from job_search_agent.js4.watcher import (
    LIST_URL,
    Budget,
    Watcher,
    live_getter,
    replay_getter,
    seed,
)
from job_search_agent.resume import default_project_root

ROOT = default_project_root()
INJECTION = "tests/fixtures/js4/ashby-seeded-injection.json"


def cmd_watch(a: argparse.Namespace) -> int:
    """Runs one watcher (``watch``) over its boards; prints its result and counts."""
    plan = plan_mod.load(ROOT / "PLAN.md")
    boards = plan.watchers[a.watcher] + a.extra_board
    mins = dict(plan.min_postings) | {b: 1 for b in a.extra_board}  # seeded demo boards
    out = Path(a.run_dir) / a.watcher
    kind, get = "live_fetch", live_getter()
    if a.replay:
        files = {
            LIST_URL[b.split("/")[0]].format(t=b.split("/")[1]): Path(a.replay)
            / a.watcher
            / "raw"
            / f"{b.replace('/', '-')}.json"
            for b in boards
        }
        kind, get = "seeded_replay", replay_getter(files)
    w = Watcher(
        ROOT,
        plan,
        a.watcher,
        boards,
        Path(a.memory),
        out,
        a.run_id,
        get,
        Budget(
            plan.budget["max_requests_per_watcher"],
            plan.budget["max_per_job_checks"],
            float(a.deadline),
        ),
        source_kind=kind,
        min_postings=mins,
        pause_before_write=a.pause_before_write,
    )
    t = w.run()
    print(
        json.dumps({"watcher": a.watcher, "result": t["result"], "counts": t["counts"]})
    )
    return 0 if t["result"]["result"] == "accepted" else 3


def cmd_plant(a: argparse.Namespace) -> int:
    """Step 2.1's planted error: one wrong number in a copy of a checked summary."""
    run = Path(a.run_dir)
    real = json.loads((run / "summary.json").read_text())["summary"]
    metrics = json.loads((run / "trace.json").read_text())["metrics"]
    planted = json.loads(json.dumps(real))
    c = next(
        (c for c in planted["claims"] if c["metric"] == "new"), planted["claims"][0]
    )
    true = c["value"]
    wrong = 99 if true != 99 else 42
    c["value"] = wrong
    c["text"] = re.sub(rf"(?<!\d){true}(?!\d)", str(wrong), c["text"])
    result = check_summary(planted, metrics)
    dump(
        run / "summary.planted.json",
        {
            "label": "PLANTED: not a model reply",
            "metric": c["metric"],
            "trace_value": true,
            "planted_value": wrong,
            "summary": planted,
        },
    )
    dump(run / "summary.planted_check.json", result)
    print(
        json.dumps(
            {
                "metric": c["metric"],
                "trace": true,
                "planted": wrong,
                "verdict": result["verdict"],
                "failures": [r for r in result["results"] if r[0] == "fail"],
            },
            indent=1,
        )
    )
    return 0 if result["verdict"] == "rejected" else 1


def cmd_premortem(a: argparse.Namespace) -> int:
    """PREMORTEM.md: a memory copy, a seeded replay, gh paused before its write."""
    real_mem = ROOT / "data/js4/memory"
    src_run = Path(a.replay)
    demo_rel = (
        f"data/js4/premortem/{time.strftime('%Y-%m-%dT%H-%M-%SZ', time.gmtime())}"
    )
    demo = ROOT / demo_rel
    shutil.copytree(
        real_mem, demo / "memory", ignore=shutil.ignore_patterns("rejected")
    )
    replay = demo / "replay"
    for w in ("gh", "ashby"):
        shutil.copytree(src_run / w / "raw", replay / w / "raw")
    shutil.copy(
        ROOT / INJECTION, replay / "ashby" / "raw" / "ashby-seeded-injection.json"
    )
    run_dir = run_day(
        ROOT,
        data_rel=demo_rel,
        replay=replay,
        pause={"gh": a.pause},
        extra_boards={"ashby": ["ashby/seeded-injection"]},
        label="premortem trigger: seeded replay, copy of the memory",
    )
    print(run_dir)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parses the command line and runs one command; returns the exit code."""
    ap = argparse.ArgumentParser(prog="python -m job_search_agent.js4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan-check")
    sub.add_parser("seed")
    sub.add_parser("run")
    w = sub.add_parser("watch")
    w.add_argument("--watcher", required=True)
    w.add_argument("--run-dir", required=True)
    w.add_argument("--run-id", required=True)
    w.add_argument("--memory", required=True)
    w.add_argument("--deadline", required=True)
    w.add_argument("--replay")
    w.add_argument("--pause-before-write", type=float, default=0.0)
    w.add_argument("--extra-board", action="append", default=[])
    pl = sub.add_parser("plant")
    pl.add_argument("run_dir")
    pm = sub.add_parser("premortem")
    pm.add_argument("replay", help="a live day-run folder whose raw lists are replayed")
    pm.add_argument("--pause", type=float, default=3.0)
    a = ap.parse_args(argv)
    if a.cmd == "plan-check":
        problems = plan_mod.check(plan_mod.load(ROOT / "PLAN.md"))
        print(
            "\n".join(problems)
            or "PLAN.md graph: acyclic, every input produced by an "
            "ancestor, no hidden dependency"
        )
        return 1 if problems else 0
    if a.cmd == "seed":
        snap = seed(ROOT, plan_mod.load(ROOT / "PLAN.md"), ROOT / "data/js4/memory")
        print(
            f"v{snap.version:04d} {len(snap.doc['postings'])} postings "
            f"sha256 {snap.sha256}"
        )
        return 0
    if a.cmd == "run":
        print(run_day(ROOT).relative_to(ROOT))
        return 0
    return {"watch": cmd_watch, "plant": cmd_plant, "premortem": cmd_premortem}[a.cmd](
        a
    )


if __name__ == "__main__":
    sys.exit(main())
