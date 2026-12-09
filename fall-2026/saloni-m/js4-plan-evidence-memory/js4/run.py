"""One run: two watchers at once (two processes, one shared memory), then S9 report and trace check.

    python3 -m js4.run --label day2 [--claims 5] [--summary]
    python3 -m js4.run --label day1-seeded --seeded ../js3-filter-tool-score/out/snapshots/20261126T162725Z
    python3 -m js4.run --label premortem --fail W2          # W2's board GET forced to fail (simulated)

Writes out/runs/<run_id>/: run.json, W1/, W2/, diff.json, report_numbers.json, REPORT.md,
trace_check.json, and with --summary a real Claude summary plus its own trace check.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys

from js4 import claude, memory, trace_check
from js4.policy import Policy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "out")
STATE = os.path.join(OUT, "state", "seen.json")


def wj(policy, path, obj):
    policy.write_bytes(path, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode())


def report(run_dir, policy, run):
    m = trace_check.recompute(run_dir)
    numbers = [{"metric": k, "value": v, "sentence": f"{k} = {v}"} for k, v in sorted(m.items())]
    wj(policy, os.path.join(run_dir, "report_numbers.json"), numbers)
    tc = trace_check.check(numbers, trace_check.recompute(run_dir))
    wj(policy, os.path.join(run_dir, "trace_check.json"), tc)
    vdir = os.path.join(OUT, "state", "versions")
    load = lambda v: memory.empty_state() if v == 0 else json.load(open(os.path.join(vdir, f"seen.v{v}.json")))  # noqa: E731
    d = memory.diff(load(run["state_version_at_start"]), load(run["state_version_at_end"]))
    wj(policy, os.path.join(run_dir, "diff.json"), d)
    lines = [f"# Run {run['run_id']} ({run['label']})", "", f"Mode: {run['mode']}. Started {run['started_utc']}, "
             f"finished {run['finished_utc']}. Memory v{run['state_version_at_start']} -> v{run['state_version_at_end']}.",
             "", "| metric | value |", "|---|---|"] + [f"| {n['metric']} | {n['value']} |" for n in numbers]
    lines += ["", "| board | added | now gone | came back | still live |", "|---|---|---|---|---|"]
    lines += [f"| {k} | {len(v['added'])} | {len(v['now_gone'])} | {len(v['came_back'])} | {len(v['unchanged_live'])} |"
              for k, v in d.items()]
    blocked = tc["mismatch"] or tc["unverifiable"]
    lines += ["", f"Trace check: {tc['ok']}/{tc['checked']} numbers match the trace on disk."]
    if blocked:
        lines = [f"# BLOCKED: {tc['mismatch']} numbers disagree with the trace (trace_check.json)", ""] + lines
    policy.write_bytes(os.path.join(run_dir, "REPORT.md"), ("\n".join(lines) + "\n").encode())
    return m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--seeded")
    ap.add_argument("--claims", type=int, default=0)
    ap.add_argument("--fail", choices=["W1", "W2"])
    ap.add_argument("--truncate", choices=["W1", "W2"], help="SIMULATED: that watcher's board lists cut to 10%")
    ap.add_argument("--summary", action="store_true", help="one real Claude call summarising the trace")
    a = ap.parse_args(argv)
    with open(os.path.join(HERE, "config", "budgets.json"), encoding="utf-8") as f:
        budgets = json.load(f)
    if 2 * a.claims + int(a.summary) > budgets["claude_calls_per_run"]:
        sys.exit(f"refused: {2 * a.claims + int(a.summary)} Claude calls > budget {budgets['claude_calls_per_run']}")
    cfg = json.load(open(os.path.join(HERE, "config", "sources.json"), encoding="utf-8"))
    policy = Policy(HERE, OUT, cfg["allowed_hosts"])
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + a.label
    run_dir = os.path.join(OUT, "runs", run_id)
    _, v0, _ = memory.read_state(STATE)
    run = {"run_id": run_id, "label": a.label, "started_utc": memory.utcnow(), "state_version_at_start": v0,
           "mode": ("SEEDED from saved JS3 responses " + a.seeded) if a.seeded else
                   ("live" + (f"; {a.fail} board GET SIMULATED to fail" if a.fail else "")
                    + (f"; {a.truncate} board lists SIMULATED truncated to 10%" if a.truncate else "")),
           "claims_per_watcher": a.claims, "budgets": budgets}
    wj(policy, os.path.join(run_dir, "run.json"), run)
    procs = []
    for w in ("W1", "W2"):
        args = [sys.executable, "-m", "js4.watcher", "--run", run_id, "--name", w, "--claims", str(a.claims)]
        if a.seeded:
            args += ["--seeded", a.seeded]
        if a.fail == w:
            args += ["--simulate-fetch-failure"]
        if a.truncate == w:
            args += ["--simulate-truncated"]
        procs.append((w, subprocess.Popen(args, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
    for w, p in procs:
        try:
            out, err = p.communicate(timeout=budgets["wall_seconds_per_run"])
        except subprocess.TimeoutExpired:  # PLAN.md section 5: the clock ran out -> stop, keep what was written
            p.kill()
            out, err = p.communicate()
            err += "\nKILLED: wall-clock budget used up"
        run.setdefault("watchers", {})[w] = {"exit": p.returncode, "stdout": out[-1500:], "stderr": err[-1500:]}
    _, v1, _ = memory.read_state(STATE)
    run.update(state_version_at_end=v1, finished_utc=memory.utcnow())
    wj(policy, os.path.join(run_dir, "run.json"), run)
    m = report(run_dir, policy, run)
    if a.summary:
        trace = {k: v for k, v in m.items()}
        rec = claude.call(claude.fill("prompts/run_summary_v1.md", TRACE=json.dumps(trace, indent=1)))
        rec["prompt"] = "prompts/run_summary_v1.md"
        try:
            parsed = claude.parse_json_reply(rec["raw"])
            rec["summary"], nums = parsed.get("summary"), parsed.get("numbers", [])
        except (ValueError, TypeError, AttributeError):
            nums = []
            rec["unverified"] = "reply did not parse; not retried"
        wj(policy, os.path.join(run_dir, "claude_summary.json"), rec)
        wj(policy, os.path.join(run_dir, "claude_summary_numbers.json"), nums)
        wj(policy, os.path.join(run_dir, "trace_check_claude_summary.json"),
           trace_check.check(nums, trace_check.recompute(run_dir)))
    print(json.dumps({"run": run_id, "watchers": {w: v["exit"] for w, v in run["watchers"].items()},
                      "memory": f"v{v0} -> v{v1}"}, indent=1))
    return 0 if all(v["exit"] == 0 for v in run["watchers"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
