"""The orchestrator O and steps S0, S9, S10, S11 (PLAN.md section 1).

O runs S0, starts the two watchers as two separate processes at the same moment (so both read the same memory
version in S1 and the second save is a real stale write), waits for both exit files, and kills a watcher still running
kill_grace_seconds after its deadline. Then S9 asks Claude for the summary from the counts only, S10 recomputes every
count (C6), and S11 puts a PLANTED copy of the summary through the same check.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from . import checks, claims, common, memory, plancheck, summary

ORDER = ["stopped", "error", "pending", "budget-exhausted", "incomplete", "finished"]


def watcher_status(exit_info):
    s = exit_info.get("status", "error")
    if s == "committed":
        c = exit_info.get("counts") or {}
        if c.get("boards_failed", 0) - c.get("expected_failures", 0) > 0:
            return "incomplete"
        return "finished"
    if s == "failed":
        return "error"
    return s if s in ORDER else "error"


def run_status(exits):
    statuses = [watcher_status(e) for e in exits.values()] or ["error"]
    worst = min(statuses, key=ORDER.index)
    expected = sum((e.get("counts") or {}).get("expected_failures", 0) for e in exits.values())
    return worst + (f", {expected} expected failure" + ("s" if expected != 1 else "") if expected and worst == "finished" else "")


def start_watchers(run_id, run_dir, watchers, memory_dir, replay, no_claude, python=sys.executable):
    procs = {}
    for name in watchers:
        cmd = [python, "-m", "agent4", "watcher", "--name", name, "--run", run_id, "--memory", str(memory_dir)]
        if replay:
            cmd += ["--replay", str(replay)]
        if no_claude:
            cmd += ["--no-claude"]
        procs[name] = subprocess.Popen(cmd, cwd=common.ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return procs


def wait(procs, limit_seconds, clock=time.monotonic, sleep=time.sleep):
    """Wait for every watcher; kill any still running after limit_seconds. Returns {name: (returncode, output, killed)}."""
    t0 = clock()
    while any(p.poll() is None for p in procs.values()) and clock() - t0 < limit_seconds:
        sleep(0.5)
    out = {}
    for name, p in procs.items():
        killed = p.poll() is None
        if killed:
            p.kill()
        text, _ = p.communicate()
        out[name] = (p.returncode, text or "", killed)
    return out


def read_exits(run_dir, run_id, watchers, results, pol):
    exits = {}
    for name in watchers:
        path = run_dir / f"exit-{name}.json"
        rc, text, killed = results.get(name, (None, "", False))
        if killed or not path.exists():
            reason = ("killed: still running after its deadline plus the grace time" if killed
                      else f"no exit file; the process ended with code {rc}")
            info = {"watcher": name, "run": run_id, "status": "error", "reason": reason, "output_tail": text[-1500:]}
            common.write_json(pol, path, info)
        exits[name] = json.loads(path.read_text(encoding="utf-8"))
    return exits


def rel(path):
    p = Path(path).resolve()
    return str(p.relative_to(common.ROOT)) if p.is_relative_to(common.ROOT) else str(p)


def c6_table(claimed, recomputed):
    rows = []
    for name in checks.COUNT_NAMES:
        c, r = claimed.get(name), recomputed.get(name)
        rows.append((name, c, r, "yes" if c == r else "NO"))
    return rows


def run(run_id=None, replay=None, no_claude=False, memory_dir=common.MEMORY, pol=None, caller=claims.call_claude):
    pol = pol or common.policy()
    run_id = run_id or common.stamp()
    run_dir = common.RUNS / run_id
    started = common.now_iso()
    budgets = common.load_config("budgets")
    watchers = common.load_config("watchers")
    report = {"run": run_id, "started_at": started, "replay": str(replay) if replay else None,
              "no_claude": no_claude, "memory_dir": rel(memory_dir)}

    # S0
    passed, lines = plancheck.check(plancheck.load(common.ROOT / "plan.json"), memory_dir=memory_dir)
    pol.write_text(run_dir / "plan-check.txt", f"S0 plan check, run {run_id}, {started}\n" + "\n".join(lines) + "\n")
    report["plan_check"] = "pass" if passed else "fail"
    if not passed:
        report.update(status="stopped", reason="stop R10: the plan check failed; nothing was fetched")
        return finish(report, run_dir, pol)
    version_before = memory.versions(memory_dir)[-1]
    report["memory_version_before"] = version_before

    # O
    limit = budgets["watcher_deadline_seconds"] + budgets["kill_grace_seconds"]
    procs = start_watchers(run_id, run_dir, watchers, memory_dir, replay, no_claude)
    results = wait(procs, limit)
    exits = read_exits(run_dir, run_id, watchers, results, pol)
    report["watchers"] = exits
    report["status"] = run_status(exits)
    report["memory_version_after"] = memory.versions(memory_dir)[-1]

    # S9: the counts the watchers reported, and nothing else
    reported = summary.counts_from_exits(exits)
    report["counts_reported_by_watchers"] = reported
    if no_claude:
        summ, problem = None, "not asked: run with --no-claude"
    else:
        summ, problem = summary.write_summary(reported, run_dir, pol, caller=caller, timeout=budgets["claude_timeout_seconds"])
    report["summary"] = summ
    report["summary_problem"] = problem

    # S10: C6 against counts recomputed from the trace and the final memory
    recomputed = summary.recompute(run_dir, run_id, memory_dir, watchers, version=report["memory_version_after"])
    report["counts_recomputed"] = recomputed
    report["watcher_counts_match_recomputed"] = all(reported[n] == recomputed[n] for n in checks.COUNT_NAMES)
    if summ is not None:
        c6_ok, c6_problems = checks.c6_summary(summ, recomputed)
        report["c6"] = {"result": "accepted" if c6_ok else "rejected (stop R8)", "problems": c6_problems,
                        "table": c6_table(summ.get("counts") or {}, recomputed)}
    else:
        report["c6"] = {"result": "not run: no summary", "problems": [problem], "table": []}

    # S11: the PLANTED copy must be rejected
    base = summ if summ is not None else {
        "counts": dict(recomputed),
        "paragraph": " ".join(f"{recomputed[n]} {p}." for n, p in checks.COUNT_NAMES.items()),
        "source": "built by agent4/orchestrate.py from the recomputed counts because no Claude summary was asked; not a Claude answer"}
    planted, name, old, new = summary.planted_copy(base, recomputed)
    p_ok, p_problems = checks.c6_summary(planted, recomputed)
    report["planted"] = {"label": planted["label"], "count": name, "real": old, "planted": new,
                         "c6": "accepted (THE CHECK MISSED IT)" if p_ok else "rejected", "problems": p_problems}
    common.write_json(pol, run_dir / "planted-summary.json", planted)
    pol.write_text(run_dir / "planted-check.txt",
                   f"S11 planted check, run {run_id}, {common.now_iso()}\n{planted['label']}\n"
                   f"C6 on the PLANTED copy: {report['planted']['c6']}\n" + "\n".join("  " + p for p in p_problems) + "\n")
    return finish(report, run_dir, pol)


def finish(report, run_dir, pol):
    report["finished_at"] = common.now_iso()
    common.write_json(pol, run_dir / "report.json", report)
    pol.write_text(run_dir / "report.md", render(report))
    return report


def render(r):
    L = [f"# Run {r['run']}", "",
         f"Started {r['started_at']}, finished {r.get('finished_at', '?')}. Status: {r.get('status', '?')}.", ""]
    if r.get("replay"):
        L += [f"REPLAY: the board lists were read from the saved run {r['replay']}, not the network.", ""]
    if r.get("no_claude"):
        L += ["No Claude calls in this run (--no-claude).", ""]
    L += [f"S0 plan check: {r.get('plan_check')} (plan-check.txt).", ""]
    if r.get("reason"):
        L += [r["reason"], ""]
    if "watchers" not in r:
        return "\n".join(L) + "\n"
    L += [f"Memory: version {r['memory_version_before']} before the run, {r['memory_version_after']} after.", "",
          "## Watchers", "", "| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, e in r["watchers"].items():
        L.append(f"| {name} | {', '.join(e.get('boards', []))} | {e.get('status')} | {e.get('version_read', '')} | "
                 f"{e.get('version_written', '')} | {len(e.get('stale_rejections', []))} | {e.get('lookups', '')} | "
                 f"{e.get('claude_calls', '')} | {e.get('seconds', '')} |")
    for name, e in r["watchers"].items():
        for s in e.get("stale_rejections", []):
            L.append(f"\nWatcher {name}: {s}." + (" It re-read the newest version, re-applied only its own changes and wrote once more."
                                                    if e.get("recovered_from_stale_write") else ""))
        if e.get("reason"):
            L.append(f"\nWatcher {name}: {e['reason']}")
        if e.get("budgets_reached"):
            L.append(f"\nWatcher {name} reached: {', '.join(e['budgets_reached'])}.")
    L += ["", "## Summary (S9)", ""]
    s = r.get("summary")
    if s:
        L += [f"Claude, {s.get('asked_at')}: {s.get('paragraph', '')}", ""]
    else:
        L += [f"No summary: {r.get('summary_problem')}", ""]
    L += [f"## C6 (S10): {r['c6']['result']}", ""]
    if r["c6"]["table"]:
        L += ["| Count | Summary says | Recomputed | Match |", "|---|---|---|---|"]
        L += [f"| {n} | {c} | {x} | {m} |" for n, c, x, m in r["c6"]["table"]]
    L += [""] + [f"- {p}" for p in r["c6"]["problems"] if p]
    L += ["", f"The watchers' own reported counts {'match' if r['watcher_counts_match_recomputed'] else 'DO NOT match'} the recomputed counts.",
          "", "## PLANTED check (S11)", "", r["planted"]["label"],
          f"C6 on the PLANTED copy: {r['planted']['c6']}."] + [f"- {p}" for p in r["planted"]["problems"]]
    return "\n".join(L) + "\n"
