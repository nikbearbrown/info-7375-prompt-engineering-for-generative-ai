"""PLAN.md §3 as code: is the plan acyclic, AND is it executable?

    python3 -m js4.plan check [--plan plan/plan.json]      exit 0 runnable · 2 not runnable (reasons printed)

order() is a topological sort that tells apart the three failures Ch. 10 names, each with its own remedy:
  DuplicateStep, UnknownPrerequisite ("a missing prerequisite is not a cycle"), DependencyCycle.
check() then asks what acyclic does not answer:
  1 inputs    every input is produced upstream (transitively) or is an external file that exists
  2 perms     every network host is on the allow-list; no step writes a protected folder
  3 budget    the static worst case per watcher fits its budget
  4 parallel  the two watchers share no board
(The Claude probe — tools — runs in S1 itself, because it costs a call: js4.run.preflight.)
"""
import argparse
import json
import os
import sys

from js3.js2 import ats, policy

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class PlanError(Exception):
    pass


class DuplicateStep(PlanError):
    pass


class UnknownPrerequisite(PlanError):
    pass


class DependencyCycle(PlanError):
    pass


def expand(plan):
    """per_watcher steps -> one instance per watcher (S3.G, S3.AL); 'after' stays inside the watcher."""
    ws = list(plan["watchers"])
    per = {s["id"] for s in plan["steps"] if s.get("per_watcher")}
    out = []
    for s in plan["steps"]:
        if s.get("per_watcher"):
            for w in ws:
                after = [f"{a}.{w}" if a in per else a for a in s["after"]]
                out.append(dict(s, id=f"{s['id']}.{w}", watcher=w, after=after, base_id=s["id"]))
        else:
            out.append(dict(s, watcher=None, base_id=s["id"]))
    return out


def order(steps):
    """Kahn's algorithm. Ties broken alphabetically (a convention, not evidence about the best order)."""
    ids = [s["id"] for s in steps]
    seen = set()
    for i in ids:
        if i in seen:
            raise DuplicateStep(f"Duplicate step {i!r}")
        seen.add(i)
    for s in steps:
        if isinstance(s["after"], str):
            raise PlanError(f"{s['id']}: 'after' must be a list, got the string {s['after']!r}")
        for a in s["after"]:
            if a not in seen:
                raise UnknownPrerequisite(f"Unknown prerequisite {a!r} for {s['id']!r}")
    indeg = {s["id"]: len(set(s["after"])) for s in steps}
    children = {i: [] for i in ids}
    for s in steps:
        for a in set(s["after"]):
            children[a].append(s["id"])
    ready = sorted(i for i, d in indeg.items() if d == 0)
    out = []
    while ready:
        i = ready.pop(0)
        out.append(i)
        for c in children[i]:
            indeg[c] -= 1
            if indeg[c] == 0:
                ready.append(c)
        ready.sort()
    if len(out) != len(ids):
        left = sorted(i for i in ids if i not in out)
        raise DependencyCycle(f"Dependency cycle among {left}")
    return out


def _ancestors(steps):
    by = {s["id"]: s for s in steps}
    memo = {}

    def anc(i):
        if i not in memo:
            memo[i] = set()
            for a in by[i]["after"]:
                memo[i] |= {a} | anc(a)
        return memo[i]
    return {i: anc(i) for i in by}


def check(plan_path=None, base=BASE, sources_path=None, budgets_path=None):
    """-> {"plan_ok", "order", "problems": [...], "budget": {...}}. Never raises for a bad plan."""
    plan_path = plan_path or os.path.join(base, "plan", "plan.json")
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    res = {"plan_version": plan.get("plan_version"), "plan_ok": False, "order": None, "problems": [],
           "budget_ok": False, "budget": {}}
    steps = expand(plan)
    try:
        res["order"] = order(steps)
    except PlanError as e:
        res["problems"].append(f"order: {e.__class__.__name__}: {e}")
        return res
    by = {s["id"]: s for s in steps}
    anc = _ancestors(steps)
    # 1. inputs
    for s in steps:
        for inp in s["inputs"]:
            if inp.startswith("external:"):
                if not os.path.exists(os.path.join(base, inp[len("external:"):])):
                    res["problems"].append(f"inputs: {s['id']} needs {inp}, which does not exist")
            elif inp.startswith("optional:"):
                continue
            elif not any(inp in by[a]["outputs"] for a in anc[s["id"]]):
                res["problems"].append(f"inputs: {s['id']} needs {inp!r}, which no upstream step produces")
    # 2. permissions
    with open(sources_path or os.path.join(base, "config", "sources.json"), encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    for src in sources:
        try:
            host = ats.board_url(src["ats"], src["slug"]).split("/")[2]
        except ats.BadSlug as e:
            res["problems"].append(f"perms: board {src.get('ats')}:{src.get('slug')}: {e}")
            continue
        if host not in policy.ALLOWED_HOSTS:
            res["problems"].append(f"perms: board {src['ats']}:{src['slug']} host {host} is not allow-listed")
    for s in steps:
        for p in s["permissions"]:
            if p.startswith("write:") and p.split(":", 1)[1] not in ("runs", "state"):
                res["problems"].append(f"perms: {s['id']} wants {p}; the agent writes only runs/ and state/")
    # 3. budget (static worst case)
    with open(budgets_path or os.path.join(base, "config", "budgets.json"), encoding="utf-8") as f:
        bud = json.load(f)
    owners = {}
    for w, spec in plan["watchers"].items():
        mine = [s for s in sources if s["ats"] in spec["ats"]]
        for s in mine:
            owners.setdefault(ats.board_key(s["ats"], s["slug"]), []).append(w)
        lim = bud["per_watcher"][w]
        lookup_boards = sum(1 for s in mine if s["ats"] in plan["lookup_ats"])
        worst = len(mine) * (1 + bud["max_retries_per_source"]) + lookup_boards * lim["max_lookups_per_board"]
        ok = worst <= lim["max_requests"]
        res["budget"][w] = {"boards": len(mine), "lookup_boards": lookup_boards, "worst_case_requests": worst,
                            "max_requests": lim["max_requests"], "ok": ok}
        if not ok:
            res["problems"].append(f"budget: watcher {w} worst case {worst} requests > max_requests {lim['max_requests']}")
    # 4. parallel safety: disjoint boards, every board owned
    for b, ws in owners.items():
        if len(ws) > 1:
            res["problems"].append(f"parallel: board {b} is owned by {ws}; watchers must be disjoint")
    for s in sources:
        if ats.board_key(s["ats"], s["slug"]) not in owners:
            res["problems"].append(f"coverage: board {s['ats']}:{s['slug']} belongs to no watcher")
    res["budget_ok"] = not any(p.startswith("budget") for p in res["problems"])
    res["plan_ok"] = not res["problems"]
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("--plan")
    a = ap.parse_args(argv)
    r = check(a.plan)
    print(f"plan {r['plan_version']}: order = {' -> '.join(r['order'] or [])}")
    for w, b in r["budget"].items():
        print(f"  watcher {w}: {b['boards']} boards, {b['lookup_boards']} lookup boards, worst case "
              f"{b['worst_case_requests']} requests <= {b['max_requests']}: {'ok' if b['ok'] else 'OVER'}")
    for p in r["problems"]:
        print("  PROBLEM:", p)
    print("RUNNABLE" if r["plan_ok"] else "NOT RUNNABLE")
    return 0 if r["plan_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
