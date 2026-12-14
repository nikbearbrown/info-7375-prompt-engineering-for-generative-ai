"""Step S0 (PLAN.md section 2): is the order actually executable, and not only acyclic?

Reads plan.json (the PLAN.md step table and graph as data) and config/, and checks, before any request:
  1. every edge joins two known steps, and the graph has no cycle;
  2. every input of a step is an external input that exists, or a step with an edge into it;
  3. every host a step needs is on the allow-list, and every folder it writes is one the policy allows (never config/);
  4. every budget a step names exists in config/budgets.json and is a positive number;
  5. the Claude calls in the plan fit config/claude.json;
  6. the deadline fits the worst case (section 2, item 3);
  7. every watcher board is in config/boards.json, and no board belongs to both watchers;
  8. memory has at least one version (the input of S1), unless the run is I0 itself.
The output ends in "pass" or "fail". Failing is stop R10: nothing is fetched.
"""
import json
from pathlib import Path

from . import common, memory


def topo_order(steps, edges):
    """Kahn's algorithm. Returns (order, leftover); leftover is non-empty only when there is a cycle."""
    incoming = {s: 0 for s in steps}
    out = {s: [] for s in steps}
    for a, b in edges:
        out[a].append(b)
        incoming[b] += 1
    ready = sorted(s for s, n in incoming.items() if n == 0)
    order = []
    while ready:
        s = ready.pop(0)
        order.append(s)
        for t in out[s]:
            incoming[t] -= 1
            if incoming[t] == 0:
                ready.append(t)
        ready.sort()
    return order, sorted(s for s, n in incoming.items() if n > 0)


def check(plan, config_dir=common.CONFIG, root=common.ROOT, memory_dir=common.MEMORY, need_memory=True):
    """Returns (ok, lines). Each line starts with "ok" or "FAIL"."""
    lines = []

    def ok(cond, good, bad):
        lines.append(("ok    " + good) if cond else ("FAIL  " + bad))
        return cond

    cfg = {n: json.loads((Path(config_dir) / f"{n}.json").read_text(encoding="utf-8"))
           for n in ("budgets", "hosts", "claude", "watchers", "boards")}
    steps = {s["id"]: s for s in plan["steps"]}
    edges = [tuple(e) for e in plan["edges"]]

    # 1. the graph
    unknown = sorted({x for e in edges for x in e} - set(steps))
    ok(not unknown, f"{len(edges)} edges join {len(steps)} known steps", f"edges name unknown steps: {unknown}")
    if unknown:
        return False, lines + ["fail"]
    order, cycle = topo_order(list(steps), edges)
    ok(not cycle, "no cycle; one executable order: " + " ".join(order), f"cycle among {cycle}")

    # 2. inputs
    preds = {s: {a for a, b in edges if b == s} for s in steps}
    external = set(plan["external_inputs"])
    for sid, s in steps.items():
        for i in s["inputs"]:
            if i in steps:
                ok(i in preds[sid], f"{sid} input {i} has an edge {i} -> {sid}", f"{sid} needs {i} but there is no edge {i} -> {sid}")
            elif i in external:
                if i == "memory":
                    continue
                ok((Path(root) / i).exists(), f"{sid} input {i} exists", f"{sid} input {i} does not exist")
            else:
                ok(False, "", f"{sid} input {i!r} is neither an external input nor a step")

    # 3. permissions
    hosts = set(cfg["hosts"]["allowed_hosts"])
    for sid, s in steps.items():
        for h in s["network"]:
            ok(h in hosts, f"{sid} host {h} is on the allow-list", f"{sid} needs host {h}, which is not on the allow-list (stop R2)")
        for d in s["writes"]:
            ok(d in common.WRITE_DIRS, f"{sid} writes {d}/, which the policy allows",
               f"{sid} writes {d}/, which the policy does not allow (stop R2)")

    # 4. budgets
    b = cfg["budgets"]
    for sid, s in steps.items():
        for name in s["budgets"]:
            v = b.get(name)
            ok(isinstance(v, (int, float)) and v > 0, f"{sid} budget {name} = {v}", f"{sid} budget {name} is missing or not positive: {v!r}")

    # 5. Claude calls
    n_watchers = len(cfg["watchers"])
    planned = sum(s["claude_calls"] * (n_watchers if s.get("claude_per") == "watcher" else 1) for s in steps.values())
    allowed = cfg["claude"].get("calls_per_run", 0)
    ok(planned <= allowed, f"Claude calls planned {planned} <= {allowed} allowed per run",
       f"Claude calls planned {planned} > {allowed} allowed per run")
    s6 = steps.get("S6", {}).get("claude_calls", 0)
    ok(s6 == b.get("claude_calls_per_watcher"), f"S6 plans {s6} calls per watcher, as budgeted",
       f"S6 plans {s6} calls per watcher, the budget says {b.get('claude_calls_per_watcher')}")

    # 6. the deadline against the worst case
    try:
        most_boards = max(len(v) for v in cfg["watchers"].values())
        worst = (most_boards * (2 * b["list_timeout_seconds"] + b["retry_wait_seconds"])
                 + b["lookups_per_watcher"] * b["lookup_timeout_seconds"]
                 + b["claude_calls_per_watcher"] * b["claude_timeout_seconds"])
        ok(worst <= b["watcher_deadline_seconds"],
           f"worst case per watcher {worst} s fits the {b['watcher_deadline_seconds']} s deadline",
           f"worst case per watcher {worst} s is past the {b['watcher_deadline_seconds']} s deadline")
    except KeyError as e:
        ok(False, "", f"a budget needed for the worst case is missing: {e}")

    # 7. watchers and boards
    known = {common.board_key(x["system"], x["name"]) for x in cfg["boards"]}
    seen = {}
    for w, boards in cfg["watchers"].items():
        for bk in boards:
            ok(bk in known, f"watcher {w} board {bk} is in config/boards.json", f"watcher {w} board {bk} is not in config/boards.json")
            ok(bk not in seen, f"board {bk} belongs to watcher {w} only", f"board {bk} belongs to both {seen.get(bk)} and {w}")
            seen[bk] = w

    # 8. memory before S1
    if need_memory:
        found = memory.versions(memory_dir)
        ok(bool(found), f"memory has versions up to v{found[-1] if found else '?'} (input of S1)",
           "memory has no version: run I0 (python3 -m agent4 seed) first")

    passed = not any(l.startswith("FAIL") for l in lines)
    return passed, lines + ["pass" if passed else "fail"]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
