#!/usr/bin/env python3
"""One day's run: both workers at the same time (two processes), then S12 (PLAN.md v1.1, sections 2 and 8).

usage (from this folder):
  python3 run_day.py --live --run-id day1-2026-12-05 [--earlier <run-id>]
  python3 run_day.py --seeded <folder with greenhouse-anthropic.json and ashby-openai.json> \\
      --demo <name> --run-id <id> [--earlier <run-id>]

--live   uses runs/, memory/ and checks/, and makes real requests (at most 14).
--seeded uses demo/<name>/runs, demo/<name>/memory and demo/<name>/checks, makes no request,
         and labels every fact "seeded". Its memory must already exist (build_memory_v1.py
         --memory-dir demo/<name>/memory).
The two workers start together, so they really do share memory: if both read the same
version, the second write is rejected as stale and rebuilt once (section 7).
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run both workers, then S12.")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--seeded", metavar="REPLAY_FOLDER")
    ap.add_argument("--demo", help="with --seeded: the demo/<name> folder to use")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--earlier", help="an earlier run id, for S12's two-run diff")
    ap.add_argument("--seed", type=int, help="S6's lookup seed (PLAN §4: 20261205 on day 1, 20261206 on day 2); "
                                             "without it each worker uses the UTC date, which is already the next day after 19:00 ET")
    a = ap.parse_args(argv)
    if a.live:
        runs, memory, checks, extra = HERE / "runs", HERE / "memory", HERE / "checks", ["--mode", "live"]
    else:
        if not a.demo:
            ap.error("--seeded needs --demo <name>")
        base = HERE / "demo" / a.demo
        runs, memory, checks = base / "runs", base / "memory", base / "checks"
        extra = ["--mode", "seeded", "--replay", a.seeded, "--runs-dir", str(runs), "--memory-dir", str(memory)]
    if a.seed is not None:
        extra += ["--seed", str(a.seed)]
    if not (memory / "postings.json").is_file():
        print(f"REFUSED: {memory} has no memory yet; run build_memory_v1.py first", file=sys.stderr)
        return 2
    procs = [subprocess.Popen([sys.executable, str(HERE / "watcher.py"), "--worker", w, "--run-id", a.run_id, *extra])
             for w in ("anthropic", "openai")]
    codes = [p.wait() for p in procs]
    s12 = [sys.executable, str(HERE / "s12_checks.py"), "--run-id", a.run_id, "--runs-dir", str(runs),
           "--memory-dir", str(memory), "--checks-dir", str(checks)]
    if a.earlier:
        s12 += ["--earlier", a.earlier]
    code12 = subprocess.call(s12)
    print(f"workers: anthropic exit {codes[0]}, openai exit {codes[1]}; S12 exit {code12}")
    return 0 if codes == [0, 0] and code12 == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
