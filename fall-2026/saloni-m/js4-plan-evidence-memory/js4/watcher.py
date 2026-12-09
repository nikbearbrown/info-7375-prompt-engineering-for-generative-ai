"""One watcher: S1/S2 collect, S3 filter, S4 read memory, S5 liveness, S6 Claude, S7 verify, S8 write.

    python3 -m js4.watcher --run <run_id> --name W1 [--seeded <js3 snapshot>] [--claims 5]
                           [--simulate-fetch-failure]

Started by js4/run.py, two at once. Everything it produces goes under out/runs/<run>/<name>/, and
its only shared writes are out/state/seen.json (compare-and-swap) and out/state/notes.jsonl.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys

from js4 import checks, claude, memory
from js4.boards import collect_watcher, load_snapshot_boards
from js4.fetch import FetchResult, make_fetcher
from js4.filter import load_filter, score
from js4.policy import Policy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "out")
STATE = os.path.join(OUT, "state", "seen.json")
NOTES = os.path.join(OUT, "state", "notes.jsonl")


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(policy, path, obj):
    policy.write_bytes(path, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode())


def write_jsonl(policy, path, rows):
    policy.write_bytes(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode())


def remembered_posting(uid):
    system, board, pid = uid.split(":", 2)
    return {"uid": uid, "system": system, "board": board, "id": pid}


def run_watcher(run_id, name, seeded=None, claims_n=0, simulate_fetch_failure=False, simulate_truncated=False):
    cfg = jload(os.path.join(HERE, "config", "sources.json"))
    budgets = jload(os.path.join(HERE, "config", "budgets.json"))
    w = cfg["watchers"][name]
    wd = os.path.join(OUT, "runs", run_id, name)
    policy = Policy(HERE, OUT, cfg["allowed_hosts"])
    trace = {"run": run_id, "watcher": name, "system": w["system"], "boards": w["boards"],
             "mode": "seeded (saved JS3 responses, no network)" if seeded else "live",
             "simulated_fetch_failure": simulate_fetch_failure, "simulated_truncated_list": simulate_truncated, "started_utc": memory.utcnow(), "edges": {}}
    budget = {"board_gets": len(w["boards"]),
              "liveness_gets": budgets["liveness_gets_per_run"] if w["system"] == "greenhouse" else 0}

    # S1/S2 collect
    if seeded:
        postings, reports = load_snapshot_boards(name, w["system"], w["boards"], seeded)
        now = reports[0]["observed_utc"]
    else:
        fetch = make_fetcher(policy)
        if simulate_fetch_failure:  # the premortem trigger (PREMORTEM.md): every board GET times out
            fetch = lambda url, timeout: FetchResult(None, b"", "timeout (SIMULATED for the premortem)")  # noqa: E731
        if simulate_truncated:  # review item 4 trigger: a real 200 whose job list is cut to 10% (SIMULATED)
            real = fetch

            def fetch(url, timeout):
                r = real(url, timeout)
                if r.status == 200 and ("?content=true" in url or "/posting-api/" in url):  # board lists only
                    d = json.loads(r.body)
                    if isinstance(d.get("jobs"), list) and len(d["jobs"]) > 10:
                        d["jobs"] = d["jobs"][: len(d["jobs"]) // 10]
                        return FetchResult(200, json.dumps(d).encode(), None)
                return r
        now = memory.utcnow()
        peek, _, _ = memory.read_state(STATE)  # only for the completeness rule's last counts
        postings, reports = collect_watcher(name, w["system"], w["boards"], os.path.join(wd, "snapshot"), fetch,
                                            policy, cfg["request_timeout_seconds"], budget,
                                            memory.last_complete_counts(peek))
    write_json(policy, os.path.join(wd, "boards.json"), reports)
    sha_ok = []
    for r in reports:
        if r.get("raw_file"):
            with gzip.open(os.path.join(HERE, r["raw_file"]), "rb") as f:
                sha_ok.append(hashlib.sha256(f.read()).hexdigest() == r["raw_sha256"])
    trace["edges"]["S1/S2->S3"] = {"boards_seen": [r["key"] for r in reports if r["seen"]],
                                   "boards_not_seen": [r["key"] for r in reports if not r["seen"]],
                                   "raw_sha256_recomputed_matches": sha_ok}

    # S3 filter
    flt = load_filter()
    results = {p["uid"]: score(p, flt) for p in postings}
    kept = [p for p in postings if results[p["uid"]]["decision"] == "keep"]
    write_jsonl(policy, os.path.join(wd, "kept.jsonl"),
                [{"uid": p["uid"], "title": p["title"], "score": results[p["uid"]]["score"],
                  "filter_version": flt["filter_version"]} for p in kept])
    trace["edges"]["S3->S5"] = {"kept": len(kept), "filter_version": flt["filter_version"],
                                "all_kept_in_snapshot": all(p["uid"] in results for p in kept)}

    # S4 read memory
    state, v_read, sha_read = memory.read_state(STATE)
    trace["edges"]["S4->S5,S8"] = {"version_read": v_read, "sha256_read": sha_read}

    # S5 liveness: remembered-as-live kept postings this run did not list come first (fresh is not true)
    fresh = {p["uid"] for p in postings}
    keys = {f"{w['system']}:{b}" for b in w["boards"]}
    remembered_live = sorted(u for u, r in state["postings"].items()
                             if r["board"]["value"] in keys and r.get("live", {}).get("value") is True
                             and r.get("kept_by_filter", {}).get("value") and u not in fresh)
    to_check = [] if seeded else [remembered_posting(u) for u in remembered_live] + kept
    live = checks.liveness(to_check, fetch if not seeded else None, cfg["request_timeout_seconds"], budget,
                           reports, fresh) if to_check else []
    for r in live:
        if r["uid"] in remembered_live:
            mem = state["postings"][r["uid"]]["live"]
            r["memory_said"] = {"live": mem["value"], "observed_utc": mem["observed_utc"], "source": mem["source"]}
    write_jsonl(policy, os.path.join(wd, "liveness.jsonl"), live)
    trace["edges"]["S5->S6"] = {"records": len(live), "unique_uids": len({r["uid"] for r in live}),
                                "every_record_has_url_status_time": all(
                                    r.get("url") and r["status"] in ("live", "gone", "unknown") and r["checked_utc"]
                                    for r in live)}

    # S6 Claude reads claims (budgeted; no identical retry)
    live_uids = {r["uid"] for r in live if r["status"] == "live"}
    order = sorted((p for p in kept if p["uid"] in live_uids), key=lambda p: (-results[p["uid"]]["score"], p["uid"]))
    n = min(claims_n, budgets["claims_calls_per_watcher"])
    claims, notes = [], []
    for p in order[:n]:
        rec = claude.call(claude.fill("prompts/claims_v1.md", POSTING=claude.posting_block(p)))
        rec.update(uid=p["uid"], prompt="prompts/claims_v1.md")
        try:
            parsed = claude.parse_json_reply(rec["raw"])
            rec["claims"], rec["notes"] = parsed.get("claims", []), parsed.get("notes")
        except (ValueError, TypeError, AttributeError):
            rec["claims"], rec["unverified"] = [], "reply did not parse; not retried (PLAN.md section 5)"
        claims.append(rec)
    write_jsonl(policy, os.path.join(wd, "claims.jsonl"), claims)
    unread = [p["uid"] for p in order[n:]]

    # S7 verify
    by_uid = {p["uid"]: p for p in postings}
    verified = [{"uid": c["uid"], "started_utc": c["started_utc"], "claims": checks.verify(c, by_uid[c["uid"]])}
                for c in claims]
    write_jsonl(policy, os.path.join(wd, "verified.jsonl"), verified)
    trace["edges"]["S6->S7"] = {"replies": len(claims), "parsed": sum(not c.get("unverified") for c in claims),
                                "not_read_budget": len(unread)}
    trace["edges"]["S7->S8"] = {"claims_labelled": sum(len(v["claims"]) for v in verified),
                                "all_have_label_and_check": all(c.get("label") and c.get("check")
                                                                for v in verified for c in v["claims"])}

    # notes: data only
    for r in reports:
        notes.append({"utc": memory.utcnow(), "writer": name, "run": run_id, "uid": None, "kind": "board-status",
                      "data": f"{r['key']}: {r['status']}", "source": r["url"], "flags": []})
    for p in postings:
        f = checks.instruction_flags(p.get("text"))
        if f:
            notes.append({"utc": memory.utcnow(), "writer": name, "run": run_id, "uid": p["uid"],
                          "kind": "flagged-posting-text", "data": (p.get("text") or "")[:400], "source": p.get("url"),
                          "flags": f})
    for c in claims:
        if c.get("notes"):
            notes.append({"utc": memory.utcnow(), "writer": name, "run": run_id, "uid": c["uid"],
                          "kind": "claude-reader-note", "data": str(c["notes"])[:400],
                          "source": f"claude reply {c['started_utc']}", "flags": checks.instruction_flags(str(c["notes"]))})

    # S8 write memory: compare-and-swap, one re-read and retry on a stale write
    def apply(s):
        counts = [memory.apply_board(s, r, [p for p in postings if f"{p['system']}:{p['board']}" == r["key"]] if r["seen"] else [],
                                     results, now, run_id, name) for r in reports]
        memory.apply_liveness(s, live, run_id, name)
        memory.apply_claims(s, verified, run_id, name)
        return counts
    attempts = []
    counts = apply(state)
    summary = {"boards": counts, "liveness": len(live), "claims": len(verified)}
    try:
        new = memory.cas_write(policy, STATE, state, v_read, name, run_id, summary, expected_sha=sha_read)
        attempts.append({"expected": v_read, "result": f"wrote v{new['version']}"})
    except memory.StaleWrite as e:
        attempts.append({"expected": e.expected, "found": e.found, "result": "REJECTED (stale)"})
        state2, v2, sha2 = memory.read_state(STATE)
        counts = apply(state2)
        summary = {"boards": counts, "liveness": len(live), "claims": len(verified), "after_stale_reread_of": v2}
        try:
            new = memory.cas_write(policy, STATE, state2, v2, name, run_id, summary, expected_sha=sha2)
            attempts.append({"expected": v2, "result": f"wrote v{new['version']} after re-read and re-apply"})
        except memory.StaleWrite as e2:
            attempts.append({"expected": e2.expected, "found": e2.found, "result": "REJECTED again; stopped"})
            write_json(policy, os.path.join(wd, "unwritten_update.json"), summary)
            new = None
    memory.append_notes(policy, NOTES, notes)
    trace["edges"]["S8->S9"] = {"write_attempts": attempts, "notes_appended": len(notes)}
    trace["memory_counts"] = counts
    trace["finished_utc"] = memory.utcnow()
    write_json(policy, os.path.join(wd, "trace.json"), trace)
    return trace


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--name", required=True, choices=["W1", "W2"])
    ap.add_argument("--seeded")
    ap.add_argument("--claims", type=int, default=0)
    ap.add_argument("--simulate-fetch-failure", action="store_true")
    ap.add_argument("--simulate-truncated", action="store_true")
    a = ap.parse_args(argv)
    t = run_watcher(a.run, a.name, a.seeded, a.claims, a.simulate_fetch_failure, a.simulate_truncated)
    print(json.dumps(t["edges"]["S8->S9"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
