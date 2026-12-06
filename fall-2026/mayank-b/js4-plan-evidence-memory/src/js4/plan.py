"""S1: the plan as data (config/plan.json). Acyclic is checked by Chapter 10's order(); runnable separately.

Runnable (PLAN.md §2): every input of every step is produced by a step EARLIER IN THE ORDER, or is an
external precondition that holds now. A graph can be acyclic and still not runnable: a step that needs
a host off the allow-list, a memory file that does not exist, a CLI that is logged out, or a budget too
small for the requests the plan itself says it will make.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import policy


def order(steps: list[dict]) -> list[str]:
    """Chapter 10's order(), unchanged in behaviour: refuses duplicates, unknown prerequisites, cycles."""
    graph = {}
    for step in steps:
        if step["id"] in graph:
            raise ValueError(f"duplicate step {step['id']}")
        graph[step["id"]] = set(step.get("after", []))
    unknown = {d for deps in graph.values() for d in deps} - graph.keys()
    if unknown:
        raise ValueError(f"unknown prerequisite {sorted(unknown)}")
    result = []
    while graph:
        ready = sorted(k for k, deps in graph.items() if not deps)
        if not ready:
            raise ValueError(f"dependency cycle among {sorted(graph)}")
        for k in ready:
            result.append(k)
            del graph[k]
        for deps in graph.values():
            deps.difference_update(ready)
    return result


def runnable(plan: dict, facts: dict) -> list[str]:
    """-> a list of failures (empty = runnable). `facts` are the preconditions as observed now:
    {"files": set of existing paths, "claude_ok": bool, "hosts": set, "budgets": dict}."""
    failures = []
    steps = {s["id"]: s for s in plan["steps"]}
    seq = order(plan["steps"])
    produced: dict[str, str] = {}
    for sid in seq:
        s = steps[sid]
        for inp in s.get("inputs", []):
            if inp in produced:
                continue
            pre = plan["preconditions"].get(inp)
            if pre is None:
                failures.append(f"{sid}: input {inp!r} is produced by no earlier step and is not a precondition")
            elif pre["kind"] == "file" and pre["path"] not in facts["files"]:
                failures.append(f"{sid}: precondition {inp!r}: file {pre['path']} does not exist")
            elif pre["kind"] == "claude" and not facts["claude_ok"]:
                failures.append(f"{sid}: precondition {inp!r}: the claude CLI probe failed")
        for host in s.get("hosts", []):
            if host not in policy.ALLOWED_HOSTS:
                failures.append(f"{sid}: host {host} is not on the allow-list")
        for out in s.get("outputs", []):
            produced.setdefault(out, sid)
    b = facts["budgets"]
    worst = plan["worst_case_list_requests"]
    if worst > b["list_requests"]:
        failures.append(f"budget: the plan's worst case needs {worst} list requests, budget is {b['list_requests']}")
    return failures


def load(root) -> dict:
    return json.loads(policy.read_bytes(root, "config/plan.json").decode("utf-8"))


def observe(root, plan: dict, claude_ok: bool, budgets: dict) -> dict:
    files = {p["path"] for p in plan["preconditions"].values() if p["kind"] == "file" and Path(root, p["path"]).exists()}
    return {"files": files, "claude_ok": claude_ok, "budgets": budgets}
