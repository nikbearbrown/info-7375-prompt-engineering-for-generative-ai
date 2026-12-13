"""PLAN.md §11a executable v2 graph. One day's run; the stale-write recovery is unrolled as S6′ → S7′.

S1 (seeded) and S2 (live) are alternatives: day 1 uses S1, day 2 uses S2. J0 is the all-board barrier
after every board's S5; J1 waits for both watchers' accepted writes.
"""
NODES = ("S0", "S1", "S2", "S3", "S4", "S5", "J0", "S6", "S7", "S6'", "S7'", "J1", "S8", "S9")
EDGES = (
    ("S0", "S1"), ("S0", "S2"),
    ("S1", "S3"), ("S2", "S3"),
    ("S3", "S4"), ("S4", "S5"),
    ("S5", "J0"), ("S5", "S9"),
    ("J0", "S6"), ("S6", "S7"),
    ("S7", "S6'"), ("S6'", "S7'"),          # only after one stale rejection; a second rejection stops
    ("S7", "J1"), ("S7'", "J1"),
    ("J1", "S8"), ("S8", "S9"),
)


class CycleError(Exception):
    pass


def topological_order(edges):
    """Kahn's algorithm, deterministic. Raises CycleError if the edges contain a cycle."""
    nodes = []
    for a, b in edges:
        for n in (a, b):
            if n not in nodes:
                nodes.append(n)
    indegree = {n: 0 for n in nodes}
    for _a, b in edges:
        indegree[b] += 1
    ready = [n for n in nodes if indegree[n] == 0]
    order = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for a, b in edges:
            if a == n:
                indegree[b] -= 1
                if indegree[b] == 0:
                    ready.append(b)
    if len(order) != len(nodes):
        raise CycleError(f"cycle among {sorted(set(nodes) - set(order))}")
    return order
