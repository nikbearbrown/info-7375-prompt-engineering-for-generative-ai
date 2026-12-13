"""PLAN.md §2: the step graph and budgets, read from the plan file itself.

``check`` answers "is this order executable?" beyond acyclicity: every input a step
reads must be external or produced by a step it (transitively) needs, so a hidden
dependency fails the check even when the graph has no cycle.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

EXTERNAL = frozenset({"memory_newest", "board_plan", "seed_files"})
"""Inputs that come from outside a day-run (``memory_newest`` is made once by S0)."""
_BLOCK = re.compile(
    r"<!-- plan:begin -->\s*```toml\n(.*?)```\s*<!-- plan:end -->", re.S
)


@dataclass(frozen=True, slots=True)
class Plan:
    """The parsed plan block: version, budgets, steps, watchers, minimums, seed."""

    version: str
    budget: dict[str, int]
    steps: dict[str, dict[str, Any]]
    watchers: dict[str, list[str]]
    min_postings: dict[str, int]
    seed_files: list[str]

    @property
    def day_steps(self) -> list[str]:
        """Steps of one day-run (``once`` steps such as S0 excluded), in file order."""
        return [k for k, s in self.steps.items() if not s.get("once")]


def parse(text: str) -> Plan:
    """Parses the plan:begin/plan:end toml block of PLAN.md's text."""
    match = _BLOCK.search(text)
    if not match:
        raise ValueError("PLAN.md has no plan:begin/plan:end toml block")
    data = tomllib.loads(match[1])
    steps = {s["id"]: s for s in data["step"]}
    if len(steps) != len(data["step"]):
        raise ValueError("duplicate step id")
    watchers = {k: v["boards"] for k, v in data["watchers"].items()}
    return Plan(
        data["version"],
        data["budget"],
        steps,
        watchers,
        data["min_postings"],
        data["seed"]["files"],
    )


def load(path: Path) -> Plan:
    """Reads and parses a PLAN.md file."""
    return parse(path.read_text(encoding="utf-8"))


def ancestors(plan: Plan, sid: str) -> set[str]:
    """Every step ``sid`` needs, directly or transitively."""
    seen: set[str] = set()
    todo = list(plan.steps[sid]["needs"])
    while todo:
        s = todo.pop()
        if s not in seen:
            seen.add(s)
            todo.extend(plan.steps[s]["needs"])
    return seen


def check(plan: Plan) -> list[str]:
    """All problems found; an empty list means the graph is executable as declared."""
    problems = [
        f"{sid} needs unknown step {n}"
        for sid, s in plan.steps.items()
        for n in s["needs"]
        if n not in plan.steps
    ]
    if problems:
        return problems
    try:
        tuple(
            TopologicalSorter(
                {k: s["needs"] for k, s in plan.steps.items()}
            ).static_order()
        )
    except CycleError as exc:
        return [f"cycle: {' -> '.join(exc.args[1])}"]
    producers: dict[str, str] = {}
    for sid, s in plan.steps.items():
        for out in s["outputs"]:
            if out in producers:
                problems.append(f"{out} produced by both {producers[out]} and {sid}")
            producers[out] = sid
    for sid, s in plan.steps.items():
        anc = ancestors(plan, sid)
        for inp in s["inputs"]:
            if inp in EXTERNAL:
                continue
            if inp not in producers:
                problems.append(f"{sid} reads {inp}, which no step produces")
            elif producers[inp] not in anc:
                problems.append(
                    f"hidden dependency: {sid} reads {inp} from "
                    f"{producers[inp]} but does not depend on it"
                )
    return problems


def is_topological(plan: Plan, executed: list[str]) -> bool:
    """True if ``executed`` runs every day step once, each after all of its needs."""
    pos = {s: i for i, s in enumerate(executed)}
    day = plan.day_steps
    return (
        set(pos) == set(day)
        and len(executed) == len(pos)
        and all(pos[n] < pos[sid] for sid in day for n in plan.steps[sid]["needs"])
    )
