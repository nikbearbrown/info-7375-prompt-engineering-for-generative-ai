"""S0, the static preflight (PLAN.md "Dependencies"). It refuses a broken plan before any collection.

    python3 preflight.py          check plan.json, PLAN.md, the config, and the budgets; exit 0 or 3

Six checks:
1. no cycles;
2. every input of every step is produced by a step it (transitively) depends on, or exists on disk
   before the run;
3. every step's permission tokens cover what its outputs and uses need, and grant nothing extra;
4. the budgets allow the minimum work (requests and boards needed by the config);
5. plan.json agrees with the PLAN.md step table (ids, dependencies, permission tokens);
6. the policy root is this folder.
It checks DECLARED permissions only. It cannot see what a run will actually do: S10 audits that.
"""
import json
import os
import re
import sys

import policy

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS = {"read", "write:runs", "write:state", "net:boards", "claude"}
USES = {"S2": {"net:boards"}, "S6": {"claude"}}  # uses that no output reveals
NOT_FILES = {"preflight", "write_audit"}           # results reported, not written as artifacts


def topo(steps):
    deps = {s["id"]: set(s["depends"]) for s in steps}
    order, ready = [], sorted(k for k, d in deps.items() if not d)
    while ready:
        k = ready.pop(0)
        order.append(k)
        for j in sorted(deps):
            if k in deps[j]:
                deps[j].discard(k)
                if not deps[j] and j not in order and j not in ready:
                    ready.append(j)
    return order if len(order) == len(steps) else None


def ancestors(steps, sid):
    by = {s["id"]: s for s in steps}
    seen, todo = set(), list(by[sid]["depends"])
    while todo:
        k = todo.pop()
        if k not in seen:
            seen.add(k)
            todo += by[k]["depends"]
    return seen


def needed_tokens(step):
    need = set(USES.get(step["id"], set()))
    for out in step["outputs"]:
        if out.startswith("state/"):
            need.add("write:state")
        elif out not in NOT_FILES:
            need.add("write:runs")
    return need


def plan_md_table(text):
    """{step id: (depends, tokens)} from the PLAN.md 'Steps' table."""
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\| (S\d+) \|", line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        depends = [] if cells[4] in ("—", "-", "") else [d.strip() for d in cells[4].split(",")]
        tokens = re.findall(r"`([a-z:]+)`", cells[5])
        rows[m.group(1)] = (depends, tokens)
    return rows


def check(plan, plan_md, config, root=HERE):
    problems = []
    steps = plan["steps"]
    if topo(steps) is None:
        problems.append("1 cycle: the dependency graph has a cycle")
    produced = {s["id"]: set(s["outputs"]) for s in steps}
    for s in steps:
        if topo(steps) is None:
            break
        have = set(plan["pre_existing"])
        for a in ancestors(steps, s["id"]):
            have |= produced[a]
        for i in s["inputs"]:
            if i not in have:
                problems.append(f"2 producer: {s['id']} needs {i!r}, which no step it depends on produces")
    for s in steps:
        got, need = set(s["permissions"]), needed_tokens(s)
        if not got <= TOKENS:
            problems.append(f"3 permissions: {s['id']} has unknown tokens {sorted(got - TOKENS)}")
        if need - got:
            problems.append(f"3 permissions: {s['id']} needs {sorted(need - got)} but is not given it")
        if got - need - {"read"}:
            problems.append(f"3 permissions: {s['id']} is given {sorted(got - need - {'read'})} it doesn't need")
    boards = config["boards"]
    requests = sum(2 if b["system"] == "greenhouse" else 1 for b in boards)
    if requests > plan["budgets"]["requests"]:
        problems.append(f"4 budget: {requests} requests needed, {plan['budgets']['requests']} allowed")
    if len(boards) > plan["budgets"]["boards"]:
        problems.append(f"4 budget: {len(boards)} boards configured, {plan['budgets']['boards']} allowed")
    table = plan_md_table(plan_md)
    mine = {s["id"]: (s["depends"], s["permissions"]) for s in steps}
    if table != mine:
        for k in sorted(set(table) | set(mine)):
            if table.get(k) != mine.get(k):
                problems.append(f"5 sync: PLAN.md says {k} = {table.get(k)}, plan.json says {mine.get(k)}")
    if os.path.realpath(policy.HERE) != os.path.realpath(root):
        problems.append(f"6 root: the policy root is {policy.HERE}, not this folder")
    return problems, {"requests_needed": requests, "boards": len(boards), "order": topo(steps)}


def load(root=HERE):
    with open(os.path.join(root, "plan.json")) as f:
        plan = json.load(f)
    with open(os.path.join(root, "PLAN.md"), encoding="utf-8") as f:
        md = f.read()
    with open(os.path.join(root, "config", "boards.json")) as f:
        config = json.load(f)
    return plan, md, config


def main():
    problems, info = check(*load())
    print(f"preflight: order {info['order']}; {info['boards']} boards need {info['requests_needed']} requests")
    for p in problems:
        print(f"  REFUSED {p}")
    print("preflight: ok" if not problems else f"preflight: {len(problems)} problem(s)")
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main())
