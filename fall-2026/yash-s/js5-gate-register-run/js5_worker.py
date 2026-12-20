#!/usr/bin/env python3
"""One JS4 worker (S1-S11), run with JS5's OWN runs/ and memory/ folders (packet/plan.md, step G5).

JS4's watcher.py refuses a live run outside JS4's folders, so JS5 calls JS4's `run_worker` directly
(pinned, unchanged) with this folder's runs/ and memory/. JS4's committed files are never written.
Started by run_js5.py; refuses while paused.
"""
import argparse
import sys
from pathlib import Path

import pause as PAUSE
import reuse

HERE = Path(__file__).resolve().parent


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", required=True, choices=["anthropic", "openai"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--mode", choices=["live", "test"], default="live")
    a = ap.parse_args(argv)
    try:
        PAUSE.require_not_paused(HERE)
    except PAUSE.Paused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    mods = reuse.js4()
    w = mods["watcher"]
    summary, run_dir = w.run_worker(a.worker, a.run_id, HERE / "runs", HERE / "memory", reuse.JS4 / "config" / "watch.json",
                                    a.mode, w.live_get, a.seed)
    print(f"{summary['status'].upper()}  {a.worker}  requests={summary['requests_used']}  counts={summary['counts']}")
    return 0 if summary["status"] == "finished" else 1


if __name__ == "__main__":
    sys.exit(main())
