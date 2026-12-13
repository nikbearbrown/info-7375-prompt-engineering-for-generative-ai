"""PLAN.md section 2: the acyclicity check and the separate executability check.

Usage (from the js4-plan-evidence-memory folder):
    python3 scripts/plan_check.py PLAN.md

Reads the fenced block that starts with ```json plan-graph. Prints the topological order (or the
cycle), then checks each step in that order:
  (a) inputs: every file the step reads is a precondition or is written by an ancestor step
      (reachable backwards through the edges); every edge into the step comes from a step earlier
      in the order; every step but the first has an incoming edge; reads covered by read_dirs;
  (b) permissions: writes covered by write_dirs, hosts covered by hosts_allowed;
  (c) budget: each step's "requests" and "seconds" formulas (names from "budgets", + - * and
      parentheses only) are evaluated; the running worst case is compared with max_requests and
      max_seconds. A step that pushes the running total over a budget must declare "on_exceed"
      (a stop path); it is then reported as "covered by stop path", never as "within budget".
      Without "on_exceed" it is NOT RUNNABLE;
  (d) boards: boards_in_config <= max_boards.
Exit 0 when acyclic and executable, 1 otherwise. Stdlib only.

The budgets are loaded from config/budgets.json and config/js4_budgets.json (boards_in_config
from config/boards.json); the script fails if PLAN.md's "budgets" copy differs from them.

Review round 1 (C4, C5) changed this script: version 1 priced steps from hand-typed totals and
ignored time. Review round 2 (C6, C8) added per-file inputs, ancestor producers, preconditions and
the config-file budgets.
"""
import ast
import json
import re
import sys

BLOCK = re.compile(r"```json plan-graph\n(.*?)\n```", re.S)
_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b}


def load(path):
    m = BLOCK.search(open(path, encoding="utf-8").read())
    if not m:
        raise SystemExit(f"{path}: no ```json plan-graph block")
    return json.loads(m.group(1))


def evaluate(formula, names):
    """Integer arithmetic over budget names; anything else raises ValueError."""

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise ValueError(f"unknown budget name {node.id!r}")
            return names[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError(f"unsupported expression in {formula!r}")

    return ev(ast.parse(str(formula), mode="eval"))


def topo(steps, edges):
    """Kahn's algorithm. Returns (order, cycle_nodes); ties broken by step order in the file."""
    names = list(steps)
    indeg = {s: 0 for s in names}
    out = {s: [] for s in names}
    for e in edges:
        out[e["from"]].append(e["to"])
        indeg[e["to"]] += 1
    ready = [s for s in names if indeg[s] == 0]
    order = []
    while ready:
        s = ready.pop(0)
        order.append(s)
        for t in out[s]:
            indeg[t] -= 1
            if indeg[t] == 0:
                ready.append(t)
        ready.sort(key=names.index)
    return order, [s for s in names if indeg[s] > 0]


def covered(path, allowed):
    parts = path.rstrip("/").split("/")
    return any(parts[: len(a.rstrip("/").split("/"))] == a.rstrip("/").split("/") for a in allowed)


def config_budgets(root="."):
    """The budgets the code will read: config/budgets.json + config/js4_budgets.json + board count."""
    out = {}
    for name in ("config/budgets.json", "config/js4_budgets.json"):
        with open(f"{root}/{name}", encoding="utf-8") as f:
            out.update({k: v for k, v in json.load(f).items() if type(v) is int})
    with open(f"{root}/config/boards.json", encoding="utf-8") as f:
        out["boards_in_config"] = len(json.load(f)["boards"])
    return out


def ancestors(step, edges):
    seen, todo = set(), [step]
    while todo:
        cur = todo.pop()
        for e in edges:
            if e["to"] == cur and e["from"] not in seen:
                seen.add(e["from"])
                todo.append(e["from"])
    return seen


def main(path):
    g = load(path)
    steps, edges, perm, bud = g["steps"], g["edges"], g["permissions"], g["budgets"]
    pre = g.get("preconditions", [])
    problems = []
    cfg = config_budgets()
    for k, v in bud.items():
        if cfg.get(k) != v:
            problems.append(f"budget {k}: PLAN.md says {v}, config files say {cfg.get(k)}")
    if not problems:
        print(f"budgets: PLAN.md copy equals config/budgets.json + config/js4_budgets.json ({len(bud)} values)")
    for e in edges:
        for end in ("from", "to"):
            if e[end] not in steps:
                problems.append(f"edge {e['from']}->{e['to']}: unknown step {e[end]}")
        if not e.get("cond", "").strip():
            problems.append(f"edge {e['from']}->{e['to']}: no condition")
    if problems:
        print("\n".join(problems))
        return 1
    order, cyc = topo(steps, edges)
    if cyc:
        print(f"CYCLE: steps never become ready: {', '.join(cyc)}")
        return 1
    print(f"acyclic: topological order {' -> '.join(order)}")

    pos = {s: i for i, s in enumerate(order)}
    incoming = {s: [e for e in edges if e["to"] == s] for s in steps}
    req_total = sec_total = 0
    stop_covered = []
    for s in order:
        st = steps[s]
        notes = []
        if pos[s] > 0 and not incoming[s]:
            notes.append("no incoming edge (runs with no hand-off)")
        for e in incoming[s]:
            if pos[e["from"]] >= pos[s]:
                notes.append(f"input from {e['from']} is not earlier")
        anc = ancestors(s, edges)
        for r in st["reads"]:
            if r in pre:
                continue
            producers = [a for a in anc if any(covered(r, [w]) for w in steps[a]["writes"])]
            if not producers:
                notes.append(f"reads {r}, which no ancestor step writes and is not a precondition")
        notes += [f"read {r} not in read_dirs" for r in st["reads"] if not covered(r, perm["read_dirs"])]
        notes += [f"write {w} not in write_dirs" for w in st["writes"] if not covered(w, perm["write_dirs"])]
        notes += [f"host {h} not allowed" for h in st["hosts"] if h not in perm["hosts_allowed"]]
        try:
            req, sec = evaluate(st["requests"], bud), evaluate(st["seconds"], bud)
        except (KeyError, ValueError, SyntaxError) as e:
            notes.append(f"budget formula: {e}")
            req = sec = 0
        req_total += req
        sec_total += sec
        over = []
        if req_total > bud["max_requests"]:
            over.append(f"worst-case requests {req_total} > max_requests {bud['max_requests']}")
        if sec_total > bud["max_seconds"]:
            over.append(f"worst-case seconds {sec_total} > max_seconds {bud['max_seconds']}")
        cover = ""
        if over and req == 0 and sec == 0:
            over = []  # this step adds nothing; an earlier step already declared how it stops
        if over:
            if st.get("on_exceed"):
                cover = f"; covered by stop path: {st['on_exceed']} ({'; '.join(over)})"
                stop_covered.append(s)
            else:
                notes += over
        status = "ok" if not notes else "NOT RUNNABLE: " + "; ".join(notes)
        print(f"{s}: {len(incoming[s])} input edge(s); requests {req} (running {req_total}/{bud['max_requests']}); "
              f"seconds {sec} (running {sec_total}/{bud['max_seconds']}): {status}{cover}")
        problems += [f"{s}: {n}" for n in notes]
    if bud["boards_in_config"] > bud["max_boards"]:
        problems.append(f"boards_in_config {bud['boards_in_config']} > max_boards {bud['max_boards']}")
    if problems:
        print(f"executable: NO ({len(problems)} problem(s))")
        return 1
    within = "requests within budget" if req_total <= bud["max_requests"] else "requests covered by stop path"
    secs = "seconds within budget" if sec_total <= bud["max_seconds"] else \
        f"seconds covered by stop path in {', '.join(stop_covered)}"
    print(f"executable: yes (worst case {req_total} requests: {within}; {sec_total} s: {secs})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "PLAN.md"))
