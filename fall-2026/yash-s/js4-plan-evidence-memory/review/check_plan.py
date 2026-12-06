"""Check PLAN.md mechanically: the graph, the permissions and the budget arithmetic.

    python3 review/check_plan.py [PLAN.md]

Reads only PLAN.md. It checks:
  1. the Mermaid graph in section 3 has no cycle (and prints one valid order);
  2. every step named as a producer in a step's Inputs is an ancestor of that step;
  3. the folder of every input is in the step's Reads column;
  4. the folder of every output is in the step's Writes column;
  5. every step appears in both section 2 tables and in the graph;
  6. the section 6 budget arithmetic: total requests, the lookup time rule, and the
     worst-case time for each worker.
Exit code 0 means every check passed. Standard library only, Python 3.9 or newer.
"""
import re
import sys
from pathlib import Path

FOLDERS = ("js2/", "js3/", "config/", "memory/", "runs/", "run/", "checks/")  # "runs/" before "run/"


def section(text, number):
    m = re.search(rf"^## {number}\. .*?$(.*?)(?=^## \d+\. |\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"section {number} not found")
    return m.group(1)


def table_rows(block, first_header):
    """Rows of the markdown table whose header row starts with `first_header`."""
    lines = block.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("| " + first_header + " |"):
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip().strip("|").split(" | ")])
            return rows
    raise SystemExit(f"table starting with {first_header!r} not found")


def folders(cell):
    out = set()
    for token in re.findall(r"`([^`]+)`", cell):
        for f in FOLDERS:
            if token.startswith(f):
                out.add(f)
                break
    return out


def producers(cell):
    return {int(n) for group in re.findall(r"\(([^)]*)\)", cell) for n in re.findall(r"\bS(\d+)\b", group)}


def main(path):
    text = Path(path).read_text(encoding="utf-8")
    ok = True

    def report(passed, label, detail=""):
        nonlocal ok
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'}  {label}" + (f": {detail}" if detail else ""))

    # The graph
    graph_block = re.search(r"```mermaid\n(.*?)```", section(text, 3), re.S).group(1)
    edges = {(int(a), int(b)) for a, b in re.findall(r"S(\d+)(?:\[[^\]]*\])?\s*-->\s*S(\d+)", graph_block)}
    nodes = {n for e in edges for n in e}
    indeg = {n: 0 for n in nodes}
    for a, b in edges:
        indeg[b] += 1
    order, ready = [], sorted(n for n in nodes if indeg[n] == 0)
    while ready:
        n = ready.pop(0)
        order.append(n)
        for a, b in sorted(edges):
            if a == n:
                indeg[b] -= 1
                if indeg[b] == 0:
                    ready.append(b)
                    ready.sort()
    report(len(order) == len(nodes), "1. graph is acyclic",
           "order " + ", ".join(f"S{n}" for n in order) if len(order) == len(nodes) else "a cycle remains")
    ancestors = {n: set() for n in nodes}
    for n in order:
        for a, b in edges:
            if b == n:
                ancestors[n] |= {a} | ancestors[a]

    # The two step tables
    s2 = section(text, 2)
    inputs = {int(r[0][1:]): r[2] for r in table_rows(s2, "ID | Step | Inputs")}
    perms = {int(r[0][1:]): r for r in table_rows(s2, "ID | Outputs | Reads | Writes | Network")}
    steps = set(range(0, 13))
    report(set(inputs) == steps and set(perms) == steps and nodes == steps, "5. every step S0-S12 is in both tables and the graph",
           f"inputs {sorted(set(inputs) ^ steps) or 'all'}, permissions {sorted(set(perms) ^ steps) or 'all'}, graph {sorted(nodes ^ steps) or 'all'}")

    bad_prod, bad_read, bad_write = [], [], []
    for s in sorted(steps):
        for p in producers(inputs[s]):
            if p not in ancestors.get(s, set()):
                bad_prod.append(f"S{s} uses S{p}, which is not an ancestor")
        _, outputs, reads, writes, _net = perms[s]
        for f in folders(inputs[s]):
            if f not in folders(reads) and f.rstrip("/") not in reads:
                bad_read.append(f"S{s} reads {f} but its Reads are: {reads}")
        for f in folders(outputs):
            if f not in folders(writes):
                bad_write.append(f"S{s} writes {f} but its Writes are: {writes}")
    report(not bad_prod, "2. every input's producing step runs earlier (is an ancestor)", "; ".join(bad_prod))
    report(not bad_read, "3. every input's folder is in the step's Reads", "; ".join(bad_read))
    report(not bad_write, "4. every output's folder is in the step's Writes", "; ".join(bad_write))

    # Budgets (section 6)
    s6 = dict((r[0], r[1]) for r in table_rows(section(text, 6), "Budget | Limit"))
    num = lambda key: int(re.search(r"\d+", s6[key]).group())
    listing = num("Listing requests per worker per run") + (1 if "plus 1 retry" in s6["Listing requests per worker per run"] else 0)
    lookups, total = num("Liveness lookups per run"), num("Total network requests per run")
    seconds, timeout = num("Time per worker run"), num("Per-request timeout")
    wait, reserve = num("Wait before the listing retry"), num("Reserve kept for S7–S11")
    stated_start = int(re.search(r"at most (\d+) s elapsed", s6["Lookup time rule"]).group(1))
    workers = 2
    requests = workers * listing + lookups
    report(requests <= total, "6a. worst-case requests fit the budget",
           f"{workers} workers x {listing} listing + {lookups} lookups = {requests} <= {total}")
    start = seconds - timeout - reserve
    report(start == stated_start, "6b. the lookup time rule matches the budgets",
           f"{seconds} - {timeout} - {reserve} = {start} (plan says {stated_start})")
    listing_worst = timeout + wait + timeout
    a_worst = max(listing_worst, start + timeout) + reserve
    b_worst = listing_worst + reserve
    report(a_worst <= seconds and b_worst <= seconds, "6c. each worker's worst case fits its time budget",
           f"A: max({listing_worst}, {start}+{timeout}) + {reserve} = {a_worst} s; B: {listing_worst} + {reserve} = {b_worst} s; budget {seconds} s")

    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "PLAN.md"))
