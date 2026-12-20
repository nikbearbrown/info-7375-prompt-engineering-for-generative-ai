"""JS4 S0: check PLAN.md's structure (PLAN.md sections 2-3). It checks that the plan can run, not that the plan is right.

No cycles is not enough. The plan is refused if any of the five cases in section 3 holds:
  1 missing-input   a step reads a path that neither exists before the run nor is written by a step it needs (transitively)
  2 permission      a token not in section 6a, a path no token covers, or requests without net:get (or net:get with none)
  3 budget          a run's requests exceed the ceiling, or a network step can't fit even one worst-case action
  4 runner          a runner's order is not a topological order of the table, or mixes the runs
  5 no-fallback     a step has no row in "If an input is missing"
"""
import hashlib
import json
import re
from pathlib import Path

from . import policy

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- executable:start -->", "<!-- executable:end -->"


class PlanError(Exception):
    pass


def executable_text(text):
    if START not in text or END not in text:
        raise PlanError("PLAN.md has no executable markers")
    return text.split(START, 1)[1].split(END, 1)[0]


def executable_sha256(text):
    return hashlib.sha256(executable_text(text).encode()).hexdigest()


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _paths(cell):
    return [p.strip().strip("`") for p in cell.split(";") if p.strip() and p.strip() != "—"]


def parse(text):
    """Returns {"steps": {id: step}, "order": [ids], "fallback": set(ids), "preexisting": [paths]}."""
    ex = executable_text(text)
    lines = ex.splitlines()
    steps, order = {}, []
    head = next((i for i, l in enumerate(lines) if l.startswith("| id | run | worker |")), None)
    if head is None:
        raise PlanError("no steps table")
    for l in lines[head + 2:]:
        if not l.startswith("|"):
            break
        c = _cells(l)
        if len(c) != 9:
            raise PlanError(f"steps row has {len(c)} cells, expected 9: {l[:60]}")
        sid = c[0]
        steps[sid] = {"id": sid, "runs": [r.strip() for r in c[1].split(",")], "worker": c[2], "step": c[3],
                      "needs": [] if c[4] in ("—", "") else [n.strip() for n in c[4].split(",")],
                      "reads": _paths(c[5]), "writes": _paths(c[6]), "tokens": c[7].split(), "requests": int(c[8])}
        order.append(sid)
    m = re.search(r"\*\*Inputs that exist before any run:\*\*(.*)", ex)
    pre = re.findall(r"`([^`]+)`", m.group(1)) if m else []
    fb, fb_head = set(), next((i for i, l in enumerate(lines) if l.startswith("| id | What it outputs when an input is missing")), None)
    if fb_head is not None:
        for l in lines[fb_head + 2:]:
            if not l.startswith("|"):
                break
            fb.update(x.strip() for x in _cells(l)[0].split(","))
    return {"steps": steps, "order": order, "fallback": fb, "preexisting": pre}


def _ancestors(steps, sid, seen=None):
    seen = set() if seen is None else seen
    for n in steps[sid]["needs"]:
        if n in steps and n not in seen:
            seen.add(n)
            _ancestors(steps, n, seen)
    return seen


def find_cycle(steps):
    state = {}

    def visit(s, path):
        state[s] = 1
        for n in steps[s]["needs"]:
            if n not in steps:
                continue
            if state.get(n) == 1:
                return path + [s, n]
            if n not in state:
                r = visit(n, path + [s])
                if r:
                    return r
        state[s] = 2
        return None

    for s in steps:
        if s not in state:
            r = visit(s, [])
            if r:
                return r
    return None


def check(plan, runners, budgets, js4):
    """runners: {"A": [ids], "B": [ids]}. Returns a list of (case, message); empty means runnable."""
    steps, problems = plan["steps"], []
    for s in steps.values():
        for n in s["needs"]:
            if n not in steps:
                problems.append(("missing-input", f"{s['id']} needs unknown step {n}"))
    cyc = find_cycle(steps)
    if cyc:
        problems.append(("cycle", " -> ".join(cyc)))
        return problems
    # 1. every read is pre-existing or written by an ancestor
    for s in steps.values():
        anc = _ancestors(steps, s["id"])
        produced = {w for a in anc for w in steps[a]["writes"]}
        for r in s["reads"]:
            if r not in plan["preexisting"] and r not in produced:
                problems.append(("missing-input", f"{s['id']} reads {r}, which exists before no run and no step it needs writes"))
    # 2. permissions
    for s in steps.values():
        bad = [t for t in s["tokens"] if t not in policy.JS4_TOKENS]
        if bad:
            problems.append(("permission", f"{s['id']} uses tokens not in PLAN.md section 6a: {bad}"))
        for r in s["reads"]:
            if not any(policy.js4_covers(t, "read", r) for t in s["tokens"]):
                problems.append(("permission", f"{s['id']} reads {r} without a token that covers it"))
        for w in s["writes"]:
            if not any(policy.js4_covers(t, "write", w) for t in s["tokens"]):
                problems.append(("permission", f"{s['id']} writes {w} without a token that covers it"))
        if s["requests"] > 0 and "net:get" not in s["tokens"]:
            problems.append(("permission", f"{s['id']} declares {s['requests']} requests without net:get"))
        if s["requests"] == 0 and "net:get" in s["tokens"]:
            problems.append(("permission", f"{s['id']} has net:get but declares no requests"))
    # 3. budgets, per run
    for run in ("A", "B"):
        in_run = [s for s in steps.values() if run in s["runs"]]
        total = sum(s["requests"] for s in in_run)
        if total > budgets["max_requests"]:
            problems.append(("budget", f"run {run}: {total} requests > the {budgets['max_requests']} ceiling"))
        if any(s["requests"] for s in in_run):
            if js4["worst_case_action_s"] + js4["offline_reserve_s"] > budgets["max_seconds"]:
                problems.append(("budget", f"run {run}: one worst-case action plus the reserve doesn't fit {budgets['max_seconds']} s"))
    s2 = sum(s["requests"] for s in steps.values() if s["id"] == "S2")
    s6 = sum(s["requests"] for s in steps.values() if s["id"].startswith("S6"))
    if s2 > js4["s2_max_requests"]:
        problems.append(("budget", f"S2 declares {s2} requests > {js4['s2_max_requests']}"))
    if s6 > js4["s6_max_requests"]:
        problems.append(("budget", f"S6 steps declare {s6} requests > {js4['s6_max_requests']}"))
    # 4. runners
    for run, ids in runners.items():
        expected = [s["id"] for s in steps.values() if run in s["runs"]]
        if sorted(ids) != sorted(expected):
            problems.append(("runner", f"run {run} runs {ids}, the plan says {expected}"))
        pos = {sid: i for i, sid in enumerate(ids)}
        for sid in ids:
            if sid not in steps:
                continue
            for n in steps[sid]["needs"]:
                if n in pos and pos[n] > pos[sid]:
                    problems.append(("runner", f"run {run} runs {sid} before {n}, which it needs"))
                if n not in pos and run not in steps.get(n, {"runs": []})["runs"] and run == "A":
                    problems.append(("runner", f"run A step {sid} needs {n}, which only a later run produces"))
    # 5. a fallback row for every step
    for sid in steps:
        if sid not in plan["fallback"]:
            problems.append(("no-fallback", f"{sid} has no row in 'If an input is missing'"))
    return problems


def run_check(plan_path=None, runners=None, budgets=None, js4=None):
    plan_path = Path(plan_path or ROOT / "PLAN.md")
    text = plan_path.read_text()
    if runners is None:
        from . import js4run
        runners = {"A": js4run.RUN_A, "B": js4run.RUN_B}
    budgets = budgets or json.loads((ROOT / "config" / "budgets.json").read_text())
    js4 = js4 or json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    problems = check(parse(text), runners, budgets, js4)
    return {"runnable": not problems, "problems": problems, "plan_executable_sha256": executable_sha256(text)}
