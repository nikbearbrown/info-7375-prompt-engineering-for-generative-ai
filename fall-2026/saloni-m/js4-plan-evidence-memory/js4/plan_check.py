"""Is the plan in PLAN.md actually executable? (PLAN.md section 3)

    python3 -m js4.plan_check            # checks PLAN.md's ```json plan block against config/budgets.json

Acyclic is not the same as runnable. Four checks, each with its own failure:
  1. acyclic          - a topological order exists
  2. inputs exist     - each step's `needs` is a starting resource or made by an earlier step
  3. permissions      - each step's `perms` is in `granted`
  4. budget           - the summed maximum `cost` of all steps fits config/budgets.json
  5. degraded paths   - (review item 1) for every step that can fail, replace what it makes with its
                        `on_failure_makes`; the rest of the plan must still be executable, unless the
                        step is listed in `stops_run`
The Mermaid graph in PLAN.md is generated from the same block (review item 7): `--mermaid` prints
it, and a test fails if PLAN.md's copy differs.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUDGET_KEYS = {"board_gets": "board_gets_per_run", "liveness_gets": "liveness_gets_per_run",
               "claude_calls": "claude_calls_per_run"}


def load_plan(path=os.path.join(HERE, "PLAN.md")):
    with open(path, encoding="utf-8") as f:
        doc = f.read()
    blocks = re.findall(r"```json plan\n(.*?)```", doc, re.S)
    if len(blocks) != 1:
        raise ValueError(f"PLAN.md must contain exactly one ```json plan block, found {len(blocks)}")
    return json.loads(blocks[0])


def topo_order(steps):
    """Kahn's algorithm on `needs` -> `makes` edges. Returns (order, None) or (None, cycle_members)."""
    maker = {m: s for s, d in steps.items() for m in d["makes"]}
    deps = {s: {maker[n] for n in d["needs"] if n in maker} for s, d in steps.items()}
    order, ready = [], sorted(s for s, d in deps.items() if not d)
    while ready:
        s = ready.pop(0)
        order.append(s)
        for t in sorted(deps):
            if s in deps[t]:
                deps[t].discard(s)
                if not deps[t] and t not in order and t not in ready:
                    ready.append(t)
    if len(order) != len(steps):
        return None, sorted(set(steps) - set(order))
    return order, None


def _core(plan, budgets):
    problems = []
    steps = plan["steps"]
    order, cyc = topo_order(steps)
    if order is None:
        return {"executable": False, "order": None, "problems": [f"cycle among {cyc}"]}
    have = set(plan.get("resources", []))
    for s in order:
        for n in steps[s]["needs"]:
            if n not in have:
                problems.append(f"{s} needs {n!r}, which no earlier step makes and is not a starting resource")
        have |= set(steps[s]["makes"])
        for p in steps[s].get("perms", []):
            if p not in plan.get("granted", []):
                problems.append(f"{s} needs permission {p!r}, which is not granted")
    for k, bk in BUDGET_KEYS.items():
        need = sum(steps[s].get("cost", {}).get(k, 0) for s in steps)
        if bk in budgets and need > budgets[bk]:
            problems.append(f"plan needs up to {need} {k}; budget {bk} is {budgets[bk]}")
    return {"executable": not problems, "order": order, "problems": problems}


def check(plan, budgets):
    r = _core(plan, budgets)
    if r["order"] is None:
        return r
    for s, d in plan["steps"].items():
        if "on_failure_makes" not in d or s in plan.get("stops_run", []):
            continue
        degraded = json.loads(json.dumps(plan))
        degraded["steps"][s]["makes"] = d["on_failure_makes"]
        sub = _core(degraded, budgets)
        r["problems"] += [f"if {s} fails: {p}" for p in sub["problems"]]
    r["executable"] = not r["problems"]
    return r


def mermaid(plan):
    steps = plan["steps"]
    maker = {m: s for s, d in steps.items() for m in d["makes"]}
    edges = sorted({(maker[n], s) for s, d in steps.items() for n in d["needs"] if n in maker})
    lines = ["graph LR"] + [f"  {a}[{a} {steps[a]['label']}] --> {b}[{b} {steps[b]['label']}]" for a, b in edges]
    return "\n".join(lines)


def main():
    if "--mermaid" in sys.argv:
        print(mermaid(load_plan()))
        return 0
    with open(os.path.join(HERE, "config", "budgets.json"), encoding="utf-8") as f:
        budgets = json.load(f)
    r = check(load_plan(), budgets)
    print(json.dumps(r, indent=2))
    return 0 if r["executable"] else 1


if __name__ == "__main__":
    sys.exit(main())
