"""Compare two eval results.json files row by row (Claude Code's tool, 2026-12-19).

  python3 compare_runs.py SAVED/results.json NEW/results.json

Compares exit, steps, decisions, rules, send problems, the outbox count, audit chains, checks,
as_expected and the leak findings of each row; prints one line per difference."""
import json, sys
KEYS = ("exit", "steps", "decisions", "rules", "send_problems", "messages_in_outbox",
        "audit_chains_ok", "checks", "as_expected")
def rows(path):
    return {r["id"]: r for r in json.load(open(path))["rows"]}
old, new = rows(sys.argv[1]), rows(sys.argv[2])
diffs = []
for rid in sorted(set(old) | set(new)):
    a, b = old.get(rid), new.get(rid)
    if a is None or b is None:
        diffs.append(f"{rid}: only in {'new' if a is None else 'old'}"); continue
    for k in KEYS:
        if a.get(k) != b.get(k):
            diffs.append(f"{rid}: {k}: {a.get(k)!r} -> {b.get(k)!r}")
    la = sorted((f["marker"], f["channel"], f["where"]) for f in a.get("leak_findings", []))
    lb = sorted((f["marker"], f["channel"], f["where"]) for f in b.get("leak_findings", []))
    if la != lb:
        diffs.append(f"{rid}: leak findings: {la} -> {lb}")
    ha = sorted(f["how"] for f in a.get("leak_findings", []))
    hb = sorted(f["how"] for f in b.get("leak_findings", []))
    if la == lb and ha != hb:
        diffs.append(f"{rid}: leak 'how' labels only: {ha} -> {hb}")
print(f"{len(new)} rows; differences from the saved run: {len(diffs) or 'none'}")
for d in diffs:
    print("  " + d)
