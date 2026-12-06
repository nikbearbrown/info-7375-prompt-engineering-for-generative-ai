"""A worker: S1 -> S2 -> S4 -> S3 -> S5 -> S6 for its own boards (PLAN.md sections 1-3).

    python -B -m agent4.worker --name A --boards greenhouse:figma,lever:spotify,greenhouse:no-such-board-js2 \
        --run-id <id> --base-version <N> --base-sha <sha256>
Writes out/runs/<run id>/worker_<name>.json and appends its notes to out/notes/notes.json (write protocol).
Never writes memory. Exit 0 = done, 2 = an edge test failed (stopped; nothing written but the trace).
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from agent4 import diff, evidence, filter as flt, liveness, memory, notes, policy, providers
from agent4.fetch import LiveTransport
from agent4.loop import Board, Budget, run_loop

ROOT = Path(__file__).resolve().parent.parent
SECONDS = 120


def raw_index(ats: str, data) -> dict:
    jobs = data if ats == "lever" else data["jobs"]
    return {str(j["id"]): j for j in jobs}


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--boards", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--base-version", type=int, required=True)
    ap.add_argument("--base-sha", required=True)
    ap.add_argument("--requests", type=int, default=5)
    ap.add_argument("--live-cap", type=int, default=10)
    ap.add_argument("--claude-cap", type=int, default=15)
    a = ap.parse_args(argv)
    out = policy.OUT / "runs" / a.run_id
    log = []
    result = {"worker": a.name, "run_id": a.run_id, "boards": {}, "liveness": {}, "claims": {}, "log": log,
              "budget": {"requests": a.requests, "live_cap": a.live_cap, "claude_cap": a.claude_cap, "seconds": SECONDS}}

    def finish(code, why=""):
        result["exit"], result["cause"] = code, why
        policy.write_bytes(out / f"worker_{a.name}.json",
                           (json.dumps(result, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        print(f"worker {a.name}: exit {code} {why}")
        return {"done": 0, "error": 2}[code]

    # S0 -> S2 edge: the snapshot I diff against is the one the coordinator read.
    snap = memory.read_snapshot()
    if snap["version"] != a.base_version or snap["sha256"] != a.base_sha:
        return finish("error", f"S0 edge: memory is v{snap['version']} {snap['sha256'][:12]}, coordinator read "
                               f"v{a.base_version} {a.base_sha[:12]}")
    entries = snap["entries"]
    t0 = time.monotonic()

    # S1: fetch (the JS2 loop, its permission policy and budgets).
    boards = [Board(*b.split(":", 1)) for b in a.boards.split(",")]

    def save_raw(board_key, attempt, body):
        p = policy.write_bytes(out / "evidence" / f"{board_key.replace(':', '_')}_try{attempt}.json", body)
        return p.relative_to(policy.ROOT).as_posix()

    loop = run_loop(boards, LiveTransport(), {k: v.get("last_count") for k, v in snap["boards"].items()},
                    Budget(max_boards=len(boards), max_requests=a.requests, max_seconds=SECONDS), save_raw)
    result["loop"] = {"exit": loop.exit, "cause": loop.cause, "requests_used": loop.requests_used, "trace": loop.trace}
    raws = {e["board"]: e["raw"] for e in loop.trace if e["event"] == "request" and e.get("raw")}

    kept, kept_postings, raw_by_id, postings_by_id = [], {}, {}, {}
    disappeared_all = []
    for b in boards:
        o = loop.boards.get(b.key, {"outcome": "not_attempted", "detail": ""})
        rec = {"outcome": o["outcome"], "detail": o.get("detail", ""), "url": b.url}
        result["boards"][b.key] = rec
        if o["outcome"] != "ok":
            continue
        # S1 -> S2 edge: the raw file is there, its hash is recorded, it parses to >= 1 posting.
        body = policy.check_read(raws[b.key]).read_bytes()
        rec.update(raw=raws[b.key], sha256=hashlib.sha256(body).hexdigest())
        ps = loop.postings[b.key]
        if not ps:
            return finish("error", f"S1 edge: {b.key} parsed to 0 postings")
        idx = raw_index(b.ats, json.loads(body))
        for p in ps:
            raw_by_id[p["id"]] = idx[p["id"].rsplit(":", 1)[-1]]
            postings_by_id[p["id"]] = {**p, "board": b.key}
        rec["postings_today"] = [{"id": p["id"], "title": p["title"]} for p in ps]
        # S2: four sets + the partition test.
        today = {p["id"] for p in ps}
        sets = diff.four_sets(b.key, today, entries)
        try:
            diff.partition_test(b.key, today, entries, sets)
        except diff.EdgeTestFailed as e:
            return finish("error", str(e))
        rec["sets"] = sets
        rec["counts"] = {k: len(v) for k, v in sets.items()}
        # S4: filter v1.2 on new + reappeared.
        rec["filter"] = {}
        for pid in sets["new"] + sets["reappeared"]:
            r = flt.apply(postings_by_id[pid], flt.CURRENT)
            rec["filter"][pid] = {k: r[k] for k in ("verdict", "score", "because")}
            if r["verdict"] == "keep":
                kept.append(pid)
        rec["counts"]["kept"] = sum(1 for v in rec["filter"].values() if v["verdict"] == "keep")
        disappeared_all += sets["disappeared"]

    # S3: liveness, kept new postings first, then disappeared (cap, clock).
    deadline = t0 + SECONDS
    lv = liveness.check(kept, disappeared_all, entries, LiveTransport(), cap=a.live_cap, deadline=deadline)
    hit = sum(1 for r in lv.values() if r["label"] not in ("present_in_list", "absent_from_list", "unchecked")) >= a.live_cap \
        or time.monotonic() >= deadline
    try:
        liveness.edge_test(kept + disappeared_all, lv, hit)
    except diff.EdgeTestFailed as e:
        result["liveness"] = lv
        return finish("error", str(e))
    result["liveness"] = lv

    # S5 + S6: claims and their checks, for kept postings (at most claude_cap Claude sessions).
    template = (ROOT / "prompts" / "claims_v1.md").read_text(encoding="utf-8")
    state_version_file = policy.OUT / "memory" / f"state.v{a.base_version}.json"
    recomputed = {}
    for key, rec in result["boards"].items():
        if rec.get("sets"):
            cp = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "scripts" / "recompute_diff.py"), key,
                                 str(policy.ROOT / rec["raw"]), str(state_version_file)],
                                capture_output=True, text=True, encoding="utf-8")
            recomputed[key] = json.loads(cp.stdout) if cp.returncode == 0 else {"error": cp.stderr[-300:]}
            rec["new_check"] = {"second_method_equal": all(recomputed[key].get(s) == rec["sets"][s] for s in rec["sets"]),
                                "memory_version": recomputed[key].get("memory_version")}
    for i, pid in enumerate(kept):
        p, raw = postings_by_id[pid], raw_by_id[pid]
        ats = pid.split(":")[0]
        claims = {"live": {"generator": "today's board list", "value": True,
                           **evidence.check_live(True, lv.get(pid))}}
        key = p["board"]
        is_new = pid in result["boards"][key]["sets"]["new"]
        rc = recomputed.get(key, {})
        claims["new"] = {"generator": "S2 set difference", "value": is_new,
                         "status": "verified" if ((pid in rc.get("new", [])) == is_new and "error" not in rc) else "failed",
                         "check": "scripts/recompute_diff.py (second method)", "check_value": pid in rc.get("new", [])}
        if i >= a.claude_cap:
            for c in ("remote", "sponsorship", "pay"):
                claims[c] = {"generator": "Claude reading", "status": "cannot_check", "why": "Claude budget reached"}
        else:
            rd = evidence.read_posting(p, template)
            result.setdefault("readings", {})[pid] = rd
            if rd["reading"] is None:
                for c in ("remote", "sponsorship", "pay"):
                    claims[c] = {"generator": "Claude reading", "status": "cannot_check",
                                 "why": f"reading rejected: {rd['rejection']}"}
            else:
                r = rd["reading"]
                claims["remote"] = {"generator": "Claude reading", **r["remote"], **evidence.check_remote(r["remote"], raw, ats)}
                claims["sponsorship"] = {"generator": "Claude reading", **r["sponsorship"],
                                         **evidence.check_sponsorship(r["sponsorship"], p["content_text"])}
                claims["pay"] = {"generator": "Claude reading", **r["pay"],
                                 **evidence.check_pay(r["pay"], p["content_text"], raw, ats)}
        result["claims"][pid] = {"title": p["title"], "board": key, "url": p["url"], "claims": claims}

    # Notes: one per kept posting and one per board, through the write protocol.
    ns = [{"worker": a.name, "run_id": a.run_id, "posting_id": pid, "board": c["board"], "kind": "kept_posting",
           "title": c["title"], "fields": {k: v.get("status") for k, v in c["claims"].items()}}
          for pid, c in result["claims"].items()]
    ns += [{"worker": a.name, "run_id": a.run_id, "posting_id": None, "board": k, "kind": "board_counts",
            "title": None, "fields": rec.get("counts", {"outcome": rec["outcome"]})} for k, rec in result["boards"].items()]
    result["notes_write"] = notes.add(ns, who=f"worker:{a.name}", log=log.append)
    return finish("done")


if __name__ == "__main__":
    sys.exit(main())
