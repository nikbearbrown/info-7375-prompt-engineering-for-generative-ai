"""S9: does every number a summary states match the run's trace on disk? ("42 in the trace, 99 in the claim")

    python3 -m js4.trace_check out/runs/<run> [numbers.json]   # default: <run>/report_numbers.json

recompute(run_dir) rebuilds every metric from the files the watchers wrote (boards.json, kept.jsonl,
liveness.jsonl, verified.jsonl) and from the state version files. It does not read the counters the
report was generated from, so a report bug or an edited number shows up as a mismatch.
A number whose metric name is not in the trace is "unverifiable", never "ok".
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def recompute(run_dir):
    m = {}
    with open(os.path.join(run_dir, "run.json"), encoding="utf-8") as f:
        run = json.load(f)
    for w in sorted(d for d in os.listdir(run_dir) if d.startswith("W") and os.path.isdir(os.path.join(run_dir, d))):
        wd = os.path.join(run_dir, w)
        with open(os.path.join(wd, "boards.json"), encoding="utf-8") as f:
            boards = json.load(f)
        for b in boards:
            # Review item 5: count from the raw bytes with plain json, not through the watcher's parser.
            n = 0
            if b["seen"] and b.get("raw_file"):
                import gzip
                with gzip.open(os.path.join(HERE, b["raw_file"]), "rb") as f:
                    jobs = json.load(f)["jobs"]
                n = sum(1 for j in jobs if j.get("isListed") is not False and j.get("id") and isinstance(j.get("title"), str))
            m[f"{w}.{b['key']}.postings"] = n
            m[f"{w}.{b['key']}.seen"] = int(bool(b["seen"]))
        m[f"{w}.kept"] = len(_jsonl(os.path.join(wd, "kept.jsonl")))
        live = _jsonl(os.path.join(wd, "liveness.jsonl"))
        for s in ("live", "gone", "unknown"):
            m[f"{w}.liveness.{s}"] = sum(r["status"] == s for r in live)
        ver = _jsonl(os.path.join(wd, "verified.jsonl"))
        m[f"{w}.claude_calls"] = len(_jsonl(os.path.join(wd, "claims.jsonl")))
        for s in ("supported", "contradicted", "insufficient"):
            m[f"{w}.claims.{s}"] = sum(c["label"] == s for v in ver for c in v["claims"])
    vdir = os.path.join(HERE, "out", "state", "versions")
    v0, v1 = run.get("state_version_at_start"), run.get("state_version_at_end")
    if v0 is not None and v1 is not None:
        m["state.version_at_start"], m["state.version_at_end"] = v0, v1

        def load(v):
            if v == 0:
                return {"postings": {}, "boards": {}}
            with open(os.path.join(vdir, f"seen.v{v}.json"), encoding="utf-8") as f:
                return json.load(f)
        a, b = load(v0), load(v1)
        live = lambda s, u: s["postings"][u].get("live", {}).get("value")  # noqa: E731
        m["diff.added"] = len(set(b["postings"]) - set(a["postings"]))
        both = set(a["postings"]) & set(b["postings"])
        m["diff.now_gone"] = sum(live(a, u) is True and live(b, u) is False for u in both)
        m["diff.came_back"] = sum(live(a, u) is False and live(b, u) is True for u in both)
        m["state.postings_remembered"] = len(b["postings"])
    rej = _jsonl(os.path.join(HERE, "out", "state", "rejected_writes.jsonl"))
    m["stale_writes_rejected"] = sum(r.get("run") == run["run_id"] for r in rej)
    return m


def check(numbers, metrics):
    rows = []
    for n in numbers:
        name, val = n.get("metric"), n.get("value")
        if name not in metrics:
            rows.append(dict(n, trace=None, result="unverifiable"))
        else:
            rows.append(dict(n, trace=metrics[name], result="ok" if val == metrics[name] else "MISMATCH"))
    return {"checked": len(rows), "ok": sum(r["result"] == "ok" for r in rows),
            "mismatch": sum(r["result"] == "MISMATCH" for r in rows),
            "unverifiable": sum(r["result"] == "unverifiable" for r in rows), "rows": rows}


def main(argv=None):
    argv = argv or sys.argv[1:]
    run_dir = argv[0]
    path = argv[1] if len(argv) > 1 else os.path.join(run_dir, "report_numbers.json")
    with open(path, encoding="utf-8") as f:
        numbers = json.load(f)
    r = check(numbers, recompute(run_dir))
    r["numbers_file"] = os.path.relpath(path, HERE)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0 if r["mismatch"] == 0 and r["unverifiable"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
