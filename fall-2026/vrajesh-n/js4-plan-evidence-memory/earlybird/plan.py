"""Step S0: read PLAN.md's own step table and refuse to run if the plan is not executable (PLAN.md v2 section 3).

Acyclic is not the same as runnable. Besides "no cycle" this checks that every input is produced by a step the consumer
actually depends on (or is an external input), that every permission is one the policy grants, and that the budget covers
the WORST case (one retry per board plus all lookups), not the nominal one.
"""
import json
import re
from pathlib import Path

from . import gate

GRANTED = frozenset({"read", "net-get", "write-raw", "write-reports", "write-state"})
_BLOCK = re.compile(r"```json plan\s*\n(.*?)\n```", re.S)


def extract(md_text):
    """The LAST `json plan` block wins: v1 stays in the file as history, v2 is the plan in force."""
    blocks = _BLOCK.findall(md_text)
    if not blocks:
        raise ValueError("PLAN.md has no ```json plan block")
    return json.loads(blocks[-1])


def check(plan, boards_count, granted, gate_limits):
    errors, by = [], {}
    for s in plan["steps"]:
        if s["id"] in by:
            errors.append(f"duplicate step id {s['id']}")
        by[s["id"]] = s
    needs = {}
    for s in plan["steps"]:
        needs[s["id"]] = []
        for n in s.get("needs", []):
            if n in by:
                needs[s["id"]].append(n)
            else:
                errors.append(f"{s['id']} needs unknown step {n}")

    produced = {}
    for s in plan["steps"]:
        for out in s.get("outputs", []):
            produced[out] = s["id"]

    # soft edges: an optional input must come from a step that runs earlier, even if the consumer does not need it
    soft = {sid: [] for sid in by}
    for s in plan["steps"]:
        for inp in s.get("optional_inputs", []):
            if inp not in produced:
                errors.append(f"{s['id']} optional input {inp} is produced by no step")
            elif produced[inp] != s["id"]:
                soft[s["id"]].append(produced[inp])

    order, done, remaining = [], set(), [s["id"] for s in plan["steps"] if s["id"] in by]
    while remaining:
        ready = [i for i in remaining if all(n in done for n in needs[i] + soft[i])]
        if not ready:
            errors.append(f"cycle among steps {sorted(remaining)}")
            break
        order.append(ready[0])
        done.add(ready[0])
        remaining.remove(ready[0])

    def ancestors(sid, seen=None):
        seen = seen if seen is not None else set()
        for n in needs.get(sid, []):
            if n not in seen:
                seen.add(n)
                ancestors(n, seen)
        return seen

    external = set(plan.get("external_inputs", []))
    for s in plan["steps"]:
        anc = ancestors(s["id"])
        for inp in s.get("inputs", []):
            if inp in external:
                continue
            if inp not in produced:
                errors.append(f"{s['id']} input {inp} is produced by no step and is not an external input")
            elif produced[inp] not in anc:
                errors.append(f"{s['id']} reads {inp}, produced by {produced[inp]}, which {s['id']} does not depend on")
        for p in s.get("perms", []):
            if p not in granted:
                errors.append(f"{s['id']} needs permission {p!r}, which the policy does not grant")

    if plan.get("budgets") != gate_limits:
        errors.append(f"plan budgets {plan.get('budgets')} differ from the gate constants {gate_limits}")
    b = plan.get("budgets", {})
    if boards_count > b.get("boards", 0):
        errors.append(f"{boards_count} boards exceed the boards budget {b.get('boards')}")
    worst = boards_count * 2 + b.get("lookups", 0)
    if worst > b.get("requests", 0):
        errors.append(f"worst case needs {worst} requests ({boards_count} boards x 2 for one retry each + "
                      f"{b.get('lookups')} lookups) but the budget is {b.get('requests')}")
    return {"order": [] if errors else order, "errors": errors, "worst_case_requests": worst}


def load_and_check(root):
    root = Path(root)
    plan = extract((root / "PLAN.md").read_text(encoding="utf-8"))
    boards = json.loads((root / "config" / "boards.json").read_text(encoding="utf-8"))
    return check(plan, len(boards), GRANTED, gate.limits())
