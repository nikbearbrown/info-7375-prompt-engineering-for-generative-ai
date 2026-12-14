"""Is the plan acyclic, and is it executable?

PLAN.md section 7 makes two claims and the second is the one that usually
goes unchecked. Everything here runs before the first step starts; a failure
is a refusal with a code from PLAN.md section 8 and nothing runs at all.

Rule 1 is implemented exactly as PLAN.md section 7 words it, which premortem
P1 predicts is vacuous. `rule1_mode` exists so the vacuity can be pinned in a
test rather than argued about.
"""

from __future__ import annotations

from collections import defaultdict

from plan import caps as capsmod

RULE1_FROZEN = "zero_indegree"      # PLAN.md 7 rule 1, as written
RULE1_DECLARED = "declared_roots"   # what amendment A1 changes it to


class PlanRefused(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def nodes_of(plan: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for step in plan["steps"]:
        if step["id"] in out:
            raise PlanRefused("R-DUPID", f"two steps share the id {step['id']}")
        out[step["id"]] = step
    return out


def edges_of(plan: dict, nodes: dict[str, dict]) -> list[dict]:
    for e in plan["edges"]:
        for end in ("from", "to"):
            if e[end] not in nodes:
                raise PlanRefused(
                    "R-BADEDGE", f"edge {e['from']}->{e['to']} names unknown step {e[end]}"
                )
    return list(plan["edges"])


def topological_order(nodes: dict[str, dict], edges: list[dict]) -> list[str]:
    """Kahn, in a fixed order so the run is reproducible. R-CYCLE on a cycle."""
    indegree = {n: 0 for n in nodes}
    succ: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        indegree[e["to"]] += 1
        succ[e["from"]].append(e["to"])

    ready = sorted(n for n, d in indegree.items() if d == 0)
    order: list[str] = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for m in sorted(succ[n]):
            indegree[m] -= 1
            if indegree[m] == 0:
                ready.append(m)
        ready.sort()

    if len(order) != len(nodes):
        stuck = sorted(set(nodes) - set(order))
        raise PlanRefused("R-CYCLE", f"the graph is not acyclic; stuck on {stuck}")
    return order


def reachable(nodes: dict[str, dict], edges: list[dict], roots: list[str]) -> set[str]:
    succ: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        succ[e["from"]].append(e["to"])
    seen: set[str] = set()
    stack = list(roots)
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        stack.extend(succ[n])
    return seen


def zero_indegree(nodes: dict[str, dict], edges: list[dict]) -> list[str]:
    has_incoming = {e["to"] for e in edges}
    return sorted(n for n in nodes if n not in has_incoming)


# --------------------------------------------------------------------------
# the four executability rules
# --------------------------------------------------------------------------

def rule1_reachable(plan, nodes, edges, mode: str) -> None:
    """Every node reachable from a root.

    mode=zero_indegree is PLAN.md section 7 as frozen: roots are the nodes
    with no incoming edges. Premortem P1 says this cannot fail, because the
    forgotten unwired step IS a zero-indegree node.

    mode=declared_roots is amendment A1: roots come from plan["roots"], so a
    step nobody wired up is not a root by accident.
    """
    if mode == RULE1_FROZEN:
        roots = zero_indegree(nodes, edges)
    elif mode == RULE1_DECLARED:
        roots = list(plan.get("roots") or [])
        unknown = [r for r in roots if r not in nodes]
        if unknown:
            raise PlanRefused("R-BADROOT", f"plan.roots names unknown steps {unknown}")
        if not roots:
            raise PlanRefused("R-BADROOT", "plan.roots is empty; A1 requires declared roots")
    else:                                                     # pragma: no cover
        raise ValueError(mode)

    seen = reachable(nodes, edges, roots)
    orphans = sorted(set(nodes) - seen)
    if orphans:
        raise PlanRefused(
            "R-UNREACHABLE",
            f"steps not reachable from {roots}: {orphans}",
        )


def rule2_inputs_have_a_producer(plan, nodes, edges) -> None:
    """Every declared input is produced upstream, or is an external given."""
    # A2: a `human` given is a producer of last resort and carries no hash.
    # A3: a step that appends to a path is a producer of it, like one that
    # owns it outright.
    givens = {capsmod.norm(g["path"]) for g in plan.get("givens", [])}
    produced: dict[str, set[str]] = defaultdict(set)
    for step in nodes.values():
        for path in step.get("outputs", []) + step.get("appends", []):
            produced[capsmod.norm(path)].add(step["id"])

    pred: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        pred[e["to"]].append(e["from"])

    def ancestors(start: str) -> set[str]:
        seen, stack = set(), list(pred[start])
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            stack.extend(pred[n])
        return seen

    for sid, step in nodes.items():
        up = ancestors(sid)
        for raw in step.get("inputs", []):
            path = capsmod.norm(raw)
            if path in givens:
                continue
            makers = produced.get(path, set())
            if not makers:
                raise PlanRefused(
                    "R-NOPRODUCER",
                    f"step {sid} declares input {path}, which no step produces "
                    f"and PLAN.md section 2 does not list as an external given",
                )
            if not (makers & up):
                raise PlanRefused(
                    "R-NOPRODUCER",
                    f"step {sid} declares input {path}, produced only by "
                    f"{sorted(makers)}, none of which is upstream of {sid}",
                )


def rule3_no_output_collision(plan, nodes) -> None:
    """No two steps declare the same *exclusive* output.

    A3: `appends` is deliberately not checked here. Rule 3 exists so that an
    exclusive artifact has exactly one owner; an append-only log has no owner
    by design, which is why rule 3 as frozen forbade PLAN.md section 10. What
    holds `appends` to its promise instead is the runner's R-APPEND check.
    """
    owner: dict[str, str] = {}
    for sid, step in nodes.items():
        for raw in step.get("outputs", []):
            path = capsmod.norm(raw)
            if path in owner:
                raise PlanRefused(
                    "R-COLLISION",
                    f"steps {owner[path]} and {sid} both declare output {path}",
                )
            owner[path] = sid


def rule4_conditions_exist(plan, edges, registry) -> None:
    for e in edges:
        name = e.get("condition")
        if name is None:
            raise PlanRefused(
                "R-NOCOND",
                f"edge {e['from']}->{e['to']} names no condition; use "
                f"\"nothing\" if the edge is deliberately unguarded",
            )
        if name not in registry:
            raise PlanRefused(
                "R-NOCOND",
                f"edge {e['from']}->{e['to']} names condition {name!r}, which "
                f"is not defined in plan/conditions.py",
            )


def human_givens(plan: dict) -> list[dict]:
    """A2: givens a human writes. They have no sha256 and are not verified."""
    return [g for g in plan.get("givens", []) if g.get("kind") == "human"]


def check(plan: dict, registry: dict, *, rule1_mode: str = RULE1_DECLARED) -> list[str]:
    """All of PLAN.md section 7. Returns the topological order, or refuses."""
    nodes = nodes_of(plan)
    edges = edges_of(plan, nodes)
    order = topological_order(nodes, edges)
    rule1_reachable(plan, nodes, edges, rule1_mode)
    rule2_inputs_have_a_producer(plan, nodes, edges)
    rule3_no_output_collision(plan, nodes)
    rule4_conditions_exist(plan, edges, registry)
    for g in human_givens(plan):
        if g.get("sha256"):
            raise PlanRefused(
                "R-BADGIVEN",
                f"given {g['path']} is of kind `human` and carries a sha256. "
                f"PLAN.md section 2.4: there is nothing to compare it against "
                f"until a human has written it, so a hash here would have been "
                f"recorded after the fact.",
            )
    return order
