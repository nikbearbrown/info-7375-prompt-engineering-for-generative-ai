"""The memory history of one run: rejected and committed writes, and the version chain.

    .venv/bin/python checks/memory_history.py <run_dir> <memory_dir> <memory.json>

<memory_dir> holds v1.json, v2.json, ... . Read-only; imports nothing from agent/. It prints:
- every write request in <run_dir>/writes/ with its base version, and the trace's verdict
  (memory-reject with expected/current version, or memory-commit with the new version);
- each snapshot's version, sha256, the commit record inside it, and its posting count;
- whether memory.json equals the newest snapshot byte for byte;
- the source labels used in the newest snapshot (first_seen, status, facts) with counts;
- whether every posting in v{n-1} is still present in v{n} (nothing lost by a merge) and
  whether v{n} contains both workers' boards' observations from this run.
Exit 0 if the chain is consistent, 1 otherwise, 2 if unreadable.
"""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    run_dir, mem_dir, mem_path = map(Path, argv)
    problems = []
    try:
        events = [json.loads(l) for l in (run_dir / "trace.jsonl").read_text().splitlines() if l.strip()]
        run_id = events[0]["run_id"]
        snaps = sorted(mem_dir.glob("v*.json"), key=lambda p: int(p.stem[1:]))
        docs = {int(p.stem[1:]): (p.read_bytes(), json.loads(p.read_bytes())) for p in snaps}
        current = mem_path.read_bytes()
    except (OSError, ValueError, KeyError, IndexError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    print(f"run {run_id}")
    print("-- write requests (runs/<id>/writes/) and the trace's verdicts")
    verdicts = {e["request"]: e for e in events if e["operation"] in ("memory-reject",) and e.get("request")}
    commits = [e for e in events if e["operation"] == "memory-commit"]
    for w in sorted((run_dir / "writes").glob("*.json")):
        req = json.loads(w.read_bytes())
        rel = f"runs/{run_id}/writes/{w.name}"
        v = verdicts.get(rel)
        c = next((e for e in commits if e["worker"] == req["worker"] and e["try_no"] == req["try"]), None)
        if v:
            outcome = f"REJECTED (expected_version {v['expected_version']}, current_version {v['current_version']}): {v['error']}"
        elif c:
            outcome = f"COMMITTED as v{c['new_version']} (base v{c['base_version']}, sha256 {c['sha256']})"
        else:
            outcome = "no verdict in trace"
            problems.append(f"{w.name}: no verdict")
        boards = [f"{b['provider']}/{b['token']}" for b in req["patch"]["boards"]]
        print(f"{w.name:<26} worker={req['worker']:<10} try={req['try']} base_version={req['base_version']} boards={boards}")
        print(f"{'':<26} -> {outcome}")
    rereads = [e for e in events if e["operation"] == "memory-reread"]
    for e in rereads:
        print(f"re-read by {e['worker']}: version {e['version']}")
    print("-- snapshots")
    for n, (raw, doc) in docs.items():
        last = doc["commits"][-1] if doc["commits"] else None
        print(f"v{n}: sha256 {hashlib.sha256(raw).hexdigest()}  postings {len(doc['postings'])}  "
              f"commit {last}")
        if doc["version"] != n:
            problems.append(f"v{n}.json says version {doc['version']}")
    newest = max(docs)
    same = docs[newest][0] == current
    print(f"memory.json equals v{newest}.json byte for byte: {same}")
    problems += [] if same else ["memory.json differs from the newest snapshot"]
    for n in sorted(docs)[1:]:
        lost = set(docs[n - 1][1]["postings"]) - set(docs[n][1]["postings"])
        print(f"v{n - 1} -> v{n}: postings lost {len(lost)}; added {len(set(docs[n][1]['postings']) - set(docs[n - 1][1]['postings']))}")
        if lost:
            problems.append(f"v{n} lost {len(lost)} postings")
    doc = docs[newest][1]
    for field in ("first_seen", "last_seen", "status"):
        c = Counter(rec[field]["source"] for rec in doc["postings"].values())
        print(f"v{newest} {field} sources: {dict(c)}")
    c = Counter((rec["status"]["value"], rec["status"]["source"]) for rec in doc["postings"].values())
    print(f"v{newest} status value x source: {dict(sorted(c.items()))}")
    c = Counter(f["source"] for rec in doc["postings"].values() for f in rec["facts"].values())
    print(f"v{newest} posting-fact sources: {dict(c)}")
    c = Counter(h["source"] for rec in doc["postings"].values() for h in rec["history"])
    print(f"v{newest} history entries by source: {dict(c)}")
    run_boards = Counter(f"{r['provider']}/{r['board']}" for r in doc["postings"].values()
                         if r["status"]["source"] in (f"listing:{run_id}", f"lookup:{run_id}"))
    print(f"v{newest} postings whose status comes from this run, per board: {dict(run_boards)}")
    for p in problems:
        print("PROBLEM", p)
    print("RESULT:", "FAIL" if problems else "PASS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
