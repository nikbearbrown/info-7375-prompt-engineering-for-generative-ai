"""Re-check every saved run folder with the leak scanner and send checker as they are now.

  python3 evidence/runs/2026-12-19-v1.2-recheck/recheck_saved_folders.py

Written by Claude Code on 2026-12-19 for the v1.2 re-check. It runs tools/scan_leaks.py and
tools/check_sends.py (the two checks that share no code with the firewall) on each saved run folder
and compares what they report now with what was recorded when the run was made: the row's
leak_findings and send_problems in its results.json, or controlled-failure.json for the two
controlled-failure folders. It changes nothing; it prints one line per folder and a total.
Exit status 0 when every folder matches, 1 when any differs.
"""

import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def run(tool, folder):
    done = subprocess.run([sys.executable, os.path.join(PROJECT, "tools", tool), folder, "--json"],
                          capture_output=True, text=True, cwd=PROJECT)
    return json.loads(done.stdout)


def leaks(findings):
    return sorted((f["marker"], f["channel"], f["where"]) for f in findings)


def problems(items):
    return sorted(p["problem"] if isinstance(p, dict) else p for p in items)


def main():
    checked, differ = 0, 0
    for results in sorted(glob.glob(os.path.join(PROJECT, "evidence", "runs", "*", "results.json"))):
        base = os.path.dirname(results)
        for row in json.load(open(results, encoding="utf-8"))["rows"]:
            folder = os.path.join(base, row["id"])
            if not os.path.isdir(os.path.join(folder, "logs")):
                continue  # a replay row: its run folder was not kept
            now_leaks = leaks(run("scan_leaks.py", folder)["findings"])
            now_sends = problems(run("check_sends.py", folder)["problems"])
            same = (now_leaks == leaks(row["leak_findings"])
                    and now_sends == problems(row["send_problems"]))
            checked += 1
            differ += not same
            print(f"{'same' if same else 'DIFFERENT'}  {os.path.relpath(folder, PROJECT)}: "
                  f"leaks {len(now_leaks)}, send problems {now_sends or 'none'}")
    for name in ("1-triggered-on-v0", "2-recovered"):
        folder = os.path.join(PROJECT, "evidence", "controlled-failure", name)
        recorded = json.load(open(os.path.join(folder, "controlled-failure.json"), encoding="utf-8"))
        now_sends = problems(run("check_sends.py", folder)["problems"])
        same = now_sends == problems(recorded["independent_check"]["problems"])
        checked += 1
        differ += not same
        print(f"{'same' if same else 'DIFFERENT'}  {os.path.relpath(folder, PROJECT)}: "
              f"send problems {now_sends or 'none'}")
    print(f"{checked} folders checked; {differ} differ from what was recorded")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
