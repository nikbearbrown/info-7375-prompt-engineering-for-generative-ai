#!/usr/bin/env python3
"""How much of a run's wall clock the machine spent asleep.

Written because the first held-out attempt was reported as a slow model when it
was in fact a sleeping laptop, and the figure that misled -- wall clock divided
by model calls -- looked like a latency. This separates the two for good:

  * successful calls, timed by the harness and cross-checked against ollama's
    own total_duration_s
  * failed calls, which across a sleep are not latencies at all
  * wall clock the machine spent asleep, from pmset's log

    python3 scripts/sleep_audit.py 'evidence/runs/held-*-a1'
    python3 scripts/sleep_audit.py 'evidence/runs/held2-*-a1' --json out.json

Reads only. Writes nothing unless --json is given.
"""
import argparse
import datetime
import glob
import json
import os
import re
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_pmset(text):
    """[(sleep_start, wake_end)] for every completed sleep in pmset's log.

    pmset reports local time with an explicit offset, which is kept rather than
    normalised away: a run that straddles a DST change would otherwise acquire
    or lose an hour of apparent sleep.
    """
    events = []
    for line in text.splitlines():
        match = re.match(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d) ([-+]\d{4})\s+(\S+)", line)
        if not match:
            continue
        if "Entering Sleep state" in line:
            kind = "sleep"
        elif "DarkWake" in line or "Wake from" in line or "FullWake" in line:
            kind = "wake"
        else:
            continue
        offset = match.group(3)
        stamp = datetime.datetime.fromisoformat(
            "%sT%s%s:%s" % (match.group(1), match.group(2), offset[:3], offset[3:]))
        events.append((stamp, kind))
    events.sort()
    naps, start = [], None
    for stamp, kind in events:
        if kind == "sleep" and start is None:
            start = stamp
        elif kind == "wake" and start is not None:
            naps.append((start, stamp))
            start = None
    return naps


def asleep_between(naps, begin, end):
    total = 0.0
    for start, stop in naps:
        low, high = max(begin, start), min(end, stop)
        if high > low:
            total += (high - low).total_seconds()
    return total


def stamp(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pattern", help="glob of run directories, relative to the project root")
    parser.add_argument("--json", default=None, metavar="PATH", help="also write the findings")
    parser.add_argument("--pmset", default=None, metavar="PATH",
                        help="read a saved pmset log instead of calling pmset")
    args = parser.parse_args(argv)

    if args.pmset:
        text = open(os.path.join(ROOT, args.pmset)).read()
    else:
        text = subprocess.run(["pmset", "-g", "log"], capture_output=True, text=True).stdout
    naps = parse_pmset(text)

    rows, ok_calls, bad_calls = [], [], []
    for directory in sorted(glob.glob(os.path.join(ROOT, args.pattern))):
        manifest_path = os.path.join(directory, "manifest.json")
        if not os.path.isfile(manifest_path):
            continue
        manifest = json.load(open(manifest_path))
        begin, end = stamp(manifest["started_at"]), stamp(manifest["ended_at"])
        wall = (end - begin).total_seconds()
        slept = asleep_between(naps, begin, end)
        steps_path = os.path.join(directory, "steps.json")
        steps = json.load(open(steps_path)) if os.path.isfile(steps_path) else []
        for step in steps:
            telemetry = step.get("telemetry") or {}
            latency = telemetry.get("latency_s")
            if latency is None:
                continue
            record = {
                "run_id": manifest["run_id"], "step": step.get("step"),
                "latency_s": latency,
                "ollama_total_duration_s": telemetry.get("total_duration_s"),
                "deadline_s": telemetry.get("call_deadline_s"),
                "error": telemetry.get("model_error"),
            }
            (bad_calls if telemetry.get("model_error") else ok_calls).append(record)
        rows.append({
            "run_id": manifest["run_id"], "stop_reason": manifest.get("stop_reason"),
            "wall_s": wall, "asleep_s": slept, "awake_s": wall - slept,
            "percent_asleep": (100.0 * slept / wall) if wall else 0.0,
            "model_calls": manifest.get("runtime_model_calls"),
        })

    if not rows:
        print("no run directories matched %s" % args.pattern)
        return 2

    print("%-42s %8s %8s %8s %8s %6s" % ("run", "wall", "asleep", "awake", "%asleep", "calls"))
    for row in rows:
        print("%-42s %8.0f %8.0f %8.0f %7.0f%% %6s"
              % (row["run_id"], row["wall_s"], row["asleep_s"], row["awake_s"],
                 row["percent_asleep"], row["model_calls"]))
    wall = sum(r["wall_s"] for r in rows)
    slept = sum(r["asleep_s"] for r in rows)
    print("%-42s %8.0f %8.0f %8.0f %7.0f%%"
          % ("TOTAL", wall, slept, wall - slept, 100.0 * slept / wall if wall else 0))
    print()

    if ok_calls:
        values = [c["latency_s"] for c in ok_calls]
        print("successful calls: n=%d  median %.2fs  min %.2f  max %.2f"
              % (len(values), statistics.median(values), min(values), max(values)))
        straddlers = [c for c in ok_calls
                      if c["ollama_total_duration_s"]
                      and c["latency_s"] - c["ollama_total_duration_s"] > 5.0]
        for call in straddlers:
            print("    %s step %s: harness %.1fs vs ollama %.1fs -- %.0fs the process was not running"
                  % (call["run_id"], call["step"], call["latency_s"],
                     call["ollama_total_duration_s"],
                     call["latency_s"] - call["ollama_total_duration_s"]))
    else:
        print("successful calls: none")

    if bad_calls:
        values = [c["latency_s"] for c in bad_calls]
        print("failed calls:     n=%d  median %.2fs  min %.2f  max %.2f"
              % (len(values), statistics.median(values), min(values), max(values)))
        print("    these are NOT latencies: across a system sleep the deadline is")
        print("    enforced at the next moment the process runs, which is the wake.")
        for call in bad_calls:
            if call["deadline_s"]:
                print("    %s step %s: %.0fs against a %.0fs deadline (+%.0fs)"
                      % (call["run_id"], call["step"], call["latency_s"],
                         call["deadline_s"], call["latency_s"] - call["deadline_s"]))
    else:
        print("failed calls:     none")

    verdict = 0 if slept < 1.0 else 1
    print()
    if verdict == 0:
        print("CLEAN: the machine did not sleep at any point inside these runs.")
    else:
        print("CONTAMINATED: %.0f seconds of these runs (%.0f%%) were spent asleep."
              % (slept, 100.0 * slept / wall if wall else 0))

    if args.json:
        with open(os.path.join(ROOT, args.json), "w") as handle:
            json.dump({"pattern": args.pattern, "runs": rows,
                       "successful_calls": ok_calls, "failed_calls": bad_calls,
                       "total_wall_s": wall, "total_asleep_s": slept,
                       "clean": verdict == 0}, handle, indent=2)
            handle.write("\n")
        print("wrote %s" % args.json)
    return verdict


if __name__ == "__main__":
    sys.exit(main())
