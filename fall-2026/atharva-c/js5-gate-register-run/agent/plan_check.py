"""Check plan.json: acyclic, and executable in the listed order.

    python3 -m agent.plan_check            # checks plan.json
    python3 -m agent.plan_check other.json

Acyclic: Kahn's algorithm over edges derived from needs/makes.
Executable: walking the steps in the listed order, every input a step needs is
either on disk (listed in on_disk and present) or made by an EARLIER step, and
every permission it uses is in `granted`. A plan can pass the first and fail
the second (an input made by a later step, a file that is not there, a
permission nobody granted), which is the point of checking both.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def producers(steps):
    made = {}
    for s in steps:
        for m in s["makes"]:
            if m in made:
                raise ValueError(f"{m!r} is made by both {made[m]} and {s['id']}")
            made[m] = s["id"]
    return made


def edges(steps):
    made = producers(steps)
    out = set()
    for s in steps:
        for n in s["needs"]:
            if n in made and made[n] != s["id"]:
                out.add((made[n], s["id"]))
    return sorted(out)


def find_cycle(steps):
    """None if acyclic, else the ids left over after Kahn's algorithm."""
    ids = [s["id"] for s in steps]
    es = edges(steps)
    indeg = {i: 0 for i in ids}
    for _, b in es:
        indeg[b] += 1
    ready = [i for i in ids if indeg[i] == 0]
    seen = []
    while ready:
        i = ready.pop(0)
        seen.append(i)
        for a, b in es:
            if a == i:
                indeg[b] -= 1
                if indeg[b] == 0:
                    ready.append(b)
    left = [i for i in ids if i not in seen]
    return left or None


def executable(plan, root: Path):
    """[] if the listed order runs, else a list of problems."""
    problems = []
    have = set()
    for f in plan.get("on_disk", []):
        if (root / f).exists():
            have.add(f)
        else:
            problems.append(f"on_disk file missing: {f}")
    granted = set(plan.get("granted", []))
    for s in plan["steps"]:
        for n in s["needs"]:
            if n not in have:
                problems.append(f"{s['id']} needs {n!r}, which no earlier step makes and is not on disk")
        for p in s["perm"]:
            if p not in granted:
                problems.append(f"{s['id']} uses permission {p!r}, which is not granted")
        have.update(s["makes"])
    return problems


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0] if argv else "plan.json")
    plan = json.loads(path.read_text(encoding="utf-8"))
    root = path.resolve().parent
    es = edges(plan["steps"])
    print(f"{path} {plan.get('version')}: {len(plan['steps'])} steps, {len(es)} edges")
    print("  edges: " + ", ".join(f"{a}->{b}" for a, b in es))
    cyc = find_cycle(plan["steps"])
    print("  acyclic: " + ("yes" if cyc is None else f"NO, cycle among {cyc}"))
    probs = executable(plan, root)
    print("  executable in listed order: " + ("yes" if not probs else "NO"))
    for p in probs:
        print("    - " + p)
    return 0 if cyc is None and not probs else 1


if __name__ == "__main__":
    raise SystemExit(main())
