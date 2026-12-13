"""Independent recount (after the TA review): new / gone per board, recomputed from the SAVED memory snapshot
(rebuilt from hash-checked day-1 files) and the SAVED day-2 raw file, with code that shares nothing with
diff.assess or the trace. The live run's S7/S10 compared the trace with a report built from the SAME variables,
so they were consistency checks; this is the independent one.
Usage: python3 recount.py runs/<run-id>
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def board_counts(board, snapshot, raw_path):
    data = json.loads(pathlib.Path(raw_path).read_text())
    jobs = data if isinstance(data, list) else data["jobs"]
    today = {f"{board}:{j['id']}" for j in jobs}
    before = {k for k, r in snapshot["postings"].items() if k.startswith(board + ":") and r["status"] != "gone"}
    return {"board": board, "fetched": len(today), "new": len(today - before), "gone": len(before - today)}


if __name__ == "__main__":
    import agent
    run = pathlib.Path(sys.argv[1])
    tmp = run / "_recount-v1.json"
    orig = agent.MEM
    agent.MEM = tmp
    try:
        snap = agent.replay()
    finally:
        agent.MEM = orig
        tmp.unlink(missing_ok=True)
        pathlib.Path(str(tmp) + ".lock").unlink(missing_ok=True)
    trace = [json.loads(l) for l in (run / "trace.jsonl").read_text().splitlines() if '"S3S4-diff"' in l]
    rows = []
    for t in trace:
        r = board_counts(t["board"], snap, run / "raw" / f"{t['board'].replace('/', '__')}.json")
        r.update(trace_new=t["new"], trace_gone=t["gone"], trace_fetched=t["fetched"],
                 agree=(r["new"], r["gone"], r["fetched"]) == (t["new"], t["gone"], t["fetched"]))
        rows.append(r)
    (run / "recount-independent.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(r)
    print("ALL AGREE" if all(r["agree"] for r in rows) else "MISMATCH")
