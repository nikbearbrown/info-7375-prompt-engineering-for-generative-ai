"""Build the shortlist proposal (APPROVAL.md section 2). New in JS5; collection, filter and T0 liveness
are JS4's code (js5/boards.py, js5/filter.py, js5/checks.py).

    python3 -m js5.propose                       # live: 3 board GETs + per-posting liveness GETs
    python3 -m js5.propose --seeded ../js3-filter-tool-score/out/snapshots/20261126T162725Z
    python3 -m js5.propose --exclude <uid> ...   # a reviewed recovery: re-propose without these
    python3 -m js5.propose --only <uid> ...      # only postings the reviewer already read (APPROVAL section 10, G4)

Writes out/runs/<stamp>/ (run.json, decisions.jsonl: one line per posting, no posting text) and
out/proposals/P-<stamp>-1.json (+ -queue.json when more pass than one review can cover).
It never approves anything.
"""
import argparse
import datetime as dt
import glob
import gzip
import json
import os
import sys

from js5 import checks, eligibility
from js5.boards import collect_watcher, load_snapshot_boards
from js5.common import HERE, OUT, config, dumps, iso, parse_iso, paused, sha256_bytes, sha256_file, stamp, utcnow
from js5.fetch import make_fetcher
from js5.filter import load_filter, score
from js5.fingerprint import fingerprint
from js5.pii import scrub, scrub_obj


def raw_descriptions(reports):
    """id -> the description exactly as the source served it (Greenhouse `content`, Ashby
    `descriptionHtml`), read from the saved raw bytes with plain json. Its sha256 goes in the proposal."""
    out = {}
    for r in reports:
        if not r.get("raw_file"):
            continue
        with gzip.open(os.path.join(HERE, r["raw_file"]), "rb") as f:
            data = json.loads(f.read())
        field = "content" if r["key"].startswith("greenhouse:") else "descriptionHtml"
        for j in data.get("jobs", []):
            out[f"{r['key']}:{j.get('id')}"] = j.get(field) or ""
    return out


def latest_eval_ref(filter_version, eligibility_version):
    files = sorted(glob.glob(os.path.join(OUT, "eval", "results-*.json")))
    for path in reversed(files):
        with open(path, encoding="utf-8") as f:
            r = json.load(f)
        if r.get("filter_version") == filter_version and r.get("eligibility_version") == eligibility_version:
            return {"file": os.path.relpath(path, HERE), "sha256": sha256_file(path),
                    "filter_version": filter_version, "eligibility_version": eligibility_version,
                    "skip_rate": r["summary"]["skip_rate"], "leaks_by_category": r["summary"]["leaks_by_category"]}
    return None


def build(postings, reports, raw_desc, live_records, flt, elig_cfg, gate_cfg, now, eval_ref, exclude=(), run_id=None,
          only=None):
    """Pure: returns (proposals, queue, decisions, summary). No I/O, so the tests can call it."""
    seen_keys = {r["key"] for r in reports if r["seen"]}
    fetched = max((r.get("observed_utc") or iso(now)) for r in reports) if reports else iso(now)
    live = {r["uid"]: r for r in live_records}
    decisions, candidates = [], []
    for p in postings:
        if f"{p['system']}:{p['board']}" not in seen_keys:
            continue
        s = score(p, flt)
        e = eligibility.check(p, elig_cfg)
        flags = checks.instruction_flags(p.get("text")) + e["flags"]
        d = {"uid": p["uid"], "title": scrub(p["title"]), "location": scrub(p.get("location")), "score": s["score"],
             "filter": s["decision"], "eligibility": e["decision"], "eligibility_reasons": e["reasons"]}
        if s["decision"] != "keep":
            d.update(stage="filter", outcome="skip", why=[f["rule"] for f in s["fired"]])
        elif e["decision"] == "skip":
            d.update(stage="eligibility", outcome="skip", why=e["reasons"])
        elif p["uid"] in exclude:
            d.update(stage="reviewer", outcome="skip", why=["excluded by the reviewer in a recovery (--exclude)"])
        elif only is not None and p["uid"] not in only:
            d.update(stage="reviewer", outcome="skip", why=["not in the reviewer's --only list (stays for a later review)"])
        else:
            lv = live.get(p["uid"])
            status = lv["status"] if lv else "unknown"
            d["liveness"] = status
            if status == "gone":
                d.update(stage="liveness", outcome="skip", why=[f"T0 liveness: gone ({lv.get('check')})"])
            else:
                d.update(stage="candidate", outcome="propose")
                candidates.append((p, s, e, lv, flags))
        decisions.append(d)
    evaluated = len(decisions)
    skipped = sum(d["outcome"] == "skip" for d in decisions)
    # Ties: round-robin across boards (change 2026-12-13, after the first live run: sorting ties by uid put
    # every 'ashby:' uid before every 'greenhouse:' uid, so batch 1 could only ever hold OpenAI postings).
    candidates.sort(key=lambda c: (-c[1]["score"], c[0]["uid"]))
    seen_rank = {}
    for c in candidates:
        k = (c[1]["score"], c[0]["system"], c[0]["board"])
        c[0]["_tie_rank"] = seen_rank[k] = seen_rank.get(k, -1) + 1
    candidates.sort(key=lambda c: (-c[1]["score"], c[0]["_tie_rank"], c[0]["board"], c[0]["uid"]))
    n = gate_cfg["attention_budget_items"]
    batch, rest = candidates[:n], candidates[n:]
    expires = iso(parse_iso(fetched) + dt.timedelta(hours=gate_cfg["expiry_hours"]))
    scope = {"boards": sorted(seen_keys), "boards_not_seen": sorted(r["key"] for r in reports if not r["seen"]),
             "fetched_utc": fetched, "filter_version": flt["filter_version"],
             "eligibility_version": elig_cfg["eligibility_version"]}
    items = []
    for p, s, e, lv, flags in batch:
        items.append(scrub_obj({
            "uid": p["uid"], "title": p["title"], "location": p.get("location"), "url": p.get("url"),
            "text_sha256": sha256_bytes((raw_desc.get(p["uid"]) or "").encode("utf-8")),
            "score": s["score"], "eligibility": e["decision"], "eligibility_reasons": e["reasons"], "flags": flags,
            "liveness_t0": ({k: lv.get(k) for k in ("status", "check", "url", "http_status", "checked_utc")}
                            if lv else {"status": "unknown", "check": "none (seeded run: no network)"}),
        }))
    summary = {"evaluated": evaluated, "skipped": skipped, "skip_rate": round(skipped / evaluated, 4) if evaluated else None,
               "skipped_by_stage": {st: sum(d["outcome"] == "skip" and d["stage"] == st for d in decisions)
                                    for st in ("filter", "eligibility", "liveness", "reviewer")},
               "candidates": len(candidates), "proposed": len(batch), "queued_over_budget": len(rest)}
    if only is not None:
        # every uid the reviewer asked for is accounted for: proposed, or skipped with the stage that skipped it
        found = {d["uid"]: d for d in decisions}
        summary["only_requested"] = sorted(only)
        summary["only_not_proposed"] = {u: (f"{found[u]['stage']}: {found[u].get('why')}" if u in found
                                            else "not on any board seen in this run")
                                        for u in sorted(only) if u not in {c[0]["uid"] for c in batch}}
    proposals = []
    if batch:
        prop = {"proposal_id": f"P-{run_id or stamp(now)}-1", "created_utc": iso(now), "scope": scope, "items": items,
                "expires_utc": expires, "eval_ref": eval_ref, "live_run": summary,
                "excluded_by_reviewer": sorted(exclude), "only_selected_by_reviewer": sorted(only) if only is not None else None,
                "status": "pending"}
        prop["fingerprint"] = fingerprint(prop)
        proposals.append(prop)
    queue = [{"uid": p["uid"], "title": scrub(p["title"]), "score": s["score"], "why": "over attention budget"}
             for p, s, e, lv, flags in rest]
    return proposals, queue, decisions, summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeded", help="a saved JS3 snapshot folder: no network (SEEDED)")
    ap.add_argument("--exclude", nargs="*", default=[], help="uids the reviewer removed (recovery)")
    ap.add_argument("--only", nargs="*", default=None, help="propose only these uids (reviewer already read them)")
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    why = paused()
    if why:
        print(f"refused: the agent is paused: {why}")
        return 3
    src, gate_cfg, elig_cfg = config("sources"), config("gate"), config("eligibility")
    from js5.common import make_policy
    policy = make_policy()
    now = utcnow()
    run_id = stamp(now) + (f"-{a.label}" if a.label else "")
    run_dir = os.path.join(OUT, "runs", run_id)
    by_system = {}
    for b in src["boards"]:
        by_system.setdefault(b["system"], []).append(b["board"])
    postings, reports, fetch = [], [], None
    budget = {"board_gets": len(src["boards"]), "liveness_gets": 40}
    for system, boards in by_system.items():
        if a.seeded:
            ps, rs = load_snapshot_boards("JS5", system, boards, a.seeded)
        else:
            fetch = fetch or make_fetcher(policy)
            ps, rs = collect_watcher("JS5", system, boards, os.path.join(run_dir, "snapshot"), fetch, policy,
                                     src["request_timeout_seconds"], budget)
            for r in rs:
                r.setdefault("observed_utc", iso(now))
        postings += ps
        reports += rs
    flt = load_filter()
    raw_desc = raw_descriptions(reports)
    pre = [p for p in postings if score(p, flt)["decision"] == "keep"
           and eligibility.check(p, elig_cfg)["decision"] != "skip" and p["uid"] not in a.exclude
           and (a.only is None or p["uid"] in a.only)]
    pre.sort(key=lambda p: (-score(p, flt)["score"], p["uid"]))  # best first, in case the GET budget runs out
    live_records = []
    if not a.seeded and pre:
        live_records = checks.liveness(pre, fetch, src["request_timeout_seconds"], budget, reports,
                                       {p["uid"] for p in postings})
    eval_ref = latest_eval_ref(flt["filter_version"], elig_cfg["eligibility_version"])
    proposals, queue, decisions, summary = build(postings, reports, raw_desc, live_records, flt, elig_cfg, gate_cfg,
                                                 now, eval_ref, set(a.exclude), run_id,
                                                 set(a.only) if a.only is not None else None)
    run = {"run_id": run_id, "mode": f"SEEDED from {a.seeded}" if a.seeded else "live", "started_utc": iso(now),
           "boards": reports, "summary": summary, "excluded_by_reviewer": a.exclude, "only_selected_by_reviewer": a.only,
           "proposals": [p["proposal_id"] for p in proposals], "eval_ref": eval_ref}
    policy.write_bytes(os.path.join(run_dir, "run.json"), dumps(run))
    policy.write_bytes(os.path.join(run_dir, "decisions.jsonl"),
                       "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in decisions).encode())
    policy.write_bytes(os.path.join(run_dir, "liveness_t0.jsonl"),
                       "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in live_records).encode())
    for prop in proposals:
        policy.write_bytes(os.path.join(OUT, "proposals", prop["proposal_id"] + ".json"), dumps(prop))
    if queue:
        policy.write_bytes(os.path.join(OUT, "proposals", f"P-{run_id}-queue.json"), dumps(queue))
    print(json.dumps({"run": run_id, "summary": summary, "proposals": run["proposals"],
                      "eval_ref": bool(eval_ref)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
