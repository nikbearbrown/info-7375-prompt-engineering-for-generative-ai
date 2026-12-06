"""Evaluate PLAN.md's 23 edge conditions on a committed run (the stranger's test, run).

Usage (offline, from the js4-plan-evidence-memory folder):
    python3 scripts/edge_check.py runs/20261206T190004Z

Each edge prints PASS or FAIL. Some conditions read a live file (state/seen.json, notes/notes.json)
whose value at hand-off time a later step changed. Those are marked HANDOFF-ONLY, and the script
checks the recorded evidence of that moment instead (a PROXY), saying which. Exit 0 when no edge
FAILs. Written by Claude Code (claude-opus-5-5), 2026-12-06, in the Phase 5 TA fixes. Stdlib only.
"""
import hashlib
import json
import sys


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def J(path):
    return json.load(open(path, encoding="utf-8"))


def L(path):
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def main(run_dir):
    R = run_dir.rstrip("/")
    rid = R.split("/")[-1]
    s, m = J(f"{R}/summary.json"), J(f"{R}/manifest.json")
    b, j4b = J("config/budgets.json"), J("config/js4_budgets.json")
    t2, t4 = L(f"{R}/trace.jsonl"), L(f"{R}/js4/trace.jsonl")
    before = J(f"{R}/state_before.json")
    d, lv, ck = J(f"{R}/js4/diff.json"), J(f"{R}/js4/liveness.json"), J(f"{R}/js4/checks.json")
    cl, sw, wk, rep = L(f"{R}/js4/claims.jsonl"), J(f"{R}/js4/state_write.json"), J(f"{R}/js4/workers.json"), J(f"{R}/js4/report.json")
    ds = f"data/postings-{rid}.jsonl"
    ok_boards = {x["key"] for x in s["boards"] if x["status"] == "OK"}
    shas = {x["path"]: x["sha256"] for x in m["files"]}
    fetch4 = {x["args"]["url"]: x for x in t4 if x.get("tool") == "fetch_json"}
    results = []

    def edge(name, ok, how, kind="PASS"):
        results.append((name, "PASS" if ok else "FAIL", kind if ok else "FAIL", how))

    read_state = [x for x in t2 if x.get("tool") == "read_file" and (x.get("args") or {}).get("path") == "state/seen.json"]
    edge("S1->S2", isinstance(before.get("version"), int) and read_state and read_state[-1]["sha256"] == sha(f"{R}/state_before.json"),
         f"state_before.json version {before.get('version')}; its sha256 equals the trace line that read state/seen.json")
    edge("S2->S3", s["exit"] in ("FINISHED", "INCOMPLETE") and all(sha(f"{R}/{p}") == h for p, h in shas.items()),
         f"exit {s['exit']}; {len(shas)} manifest files match their sha256")
    edge("S2->S4", all(u["board"] not in ok_boards for u in d["unknown"]), f"{len(d['unknown'])} unknown entries, none from an OK board")
    n_lines = sum(1 for _ in open(ds, encoding="utf-8"))
    n_ok = sum(x["count"] for x in s["boards"] if x["status"] == "OK")
    edge("S3->S4", n_lines == n_ok, f"wc -l {ds} = {n_lines}; sum of OK counts = {n_ok}")
    edge("S1->S4", d["state_version"] == before["version"],
         f"HANDOFF-ONLY (state/seen.json is now v{J('state/seen.json')['version']}); PROXY: diff.json state_version {d['state_version']} = state_before version {before['version']}",
         "PROXY")
    caps_ok = (lv["lookups_sent"] <= b["max_requests"] - s["requests_used"] and lv["lookups_sent_greenhouse"] <= j4b["max_liveness_lookups_greenhouse"]
               and lv["lookups_sent_lever"] <= j4b["max_liveness_lookups_lever"])
    unv_ok = all(r["label"] != "unverified (budget)" or r.get("requests") == 0 for r in lv["results"])
    edge("S2->S5", isinstance(s["requests_used"], int) and s["requests_used"] <= b["max_requests"] and caps_ok and unv_ok,
         f"requests_used {s['requests_used']}; lookups {lv['lookups_sent']} <= {b['max_requests'] - s['requests_used']}; "
         f"greenhouse {lv['lookups_sent_greenhouse']} <= {j4b['max_liveness_lookups_greenhouse']}; lever {lv['lookups_sent_lever']} <= {j4b['max_liveness_lookups_lever']}")
    edge("S4->S5", all(g["board"] in ok_boards for g in d["gone_candidates"]), f"{len(d['gone_candidates'])} gone candidates, all on OK boards")
    meta = J(f"data/postings-{rid}.meta.json")
    edge("S3->S6", meta["run_id"] == rid and n_lines == meta["postings"],
         f"HANDOFF-ONLY (no dataset sha256 was recorded at S4); PROXY: meta run_id {meta['run_id']}, postings {meta['postings']} = {n_lines} lines", "PROXY")
    edge("S4->S6", d["state_version"] == before["version"], f"diff state_version {d['state_version']} = K {before['version']}")
    lk = [r for r in lv["results"] if r.get("requests") == 1]
    edge("S5->S6", all(r["url"] in fetch4 and fetch4[r["url"]]["http_status"] == r["http_status"] and fetch4[r["url"]]["sha256"] == r["sha256"] for r in lk)
         and len(lv["results"]) == len(d["gone_candidates"]),
         f"{len(lk)} lookups each match a js4 trace fetch line; {len(lv['results'])} results = {len(d['gone_candidates'])} candidates")
    quote_ok = all(c.get("producer") for c in cl) and all(
        c.get("field") and shas.get(c["raw_file"].split(f"{R}/", 1)[1]) for c in cl if c.get("quote"))
    gone_ok = sum(1 for c in cl if c["claim"] == "gone") == len(d["gone_candidates"])
    edge("S6->S7", quote_ok and gone_ok, f"{len(cl)} claims with a producer; quote claims name field and a manifest raw_file; one gone claim per candidate")
    edge("S2->S7", all(sha(f"{R}/{p}") == h for p, h in shas.items()), "raw bodies match manifest.json")
    edge("S7->S8", ck["recount"]["ok"] is True, f"recount.ok {ck['recount']['ok']} ({len(ck['recount']['items'])} items)")
    edge("S1->S8", sw["expected_version"] == before["version"] and sw["result"] == "accepted" and sw["version_before"] == before["version"],
         f"HANDOFF-ONLY for 'still k under the lock'; PROXY: state_write.json expected {sw['expected_version']}, version_before {sw['version_before']}, result {sw['result']}", "PROXY")
    v1, v2 = J("evidence/memory/seen-v1.json"), J("evidence/memory/seen-v2.json")
    removed = sum(len(set(v1["boards"][k]["seen_ids"]) - set(v2["boards"].get(k, {}).get("seen_ids", []))) for k in v1["boards"])
    grew = {k for k in v2["boards"] if set(v2["boards"][k]["seen_ids"]) != set(v1["boards"].get(k, {}).get("seen_ids", []))}
    edge("S4->S8", removed == 0 and grew <= ok_boards, f"no id removed from v1 to v2; boards whose seen_ids changed {sorted(grew)} are all OK boards")
    notes = J("notes/notes.json")
    text_ok = all(all(set(v) == {"data"} for v in (e.get("text") or {}).values()) and (not e.get("quote") or "data" in e["quote"]) for e in notes["entries"])
    edge("S7->S9", ck["recount"]["ok"] is True and text_ok, f"recount ok; all {len(notes['entries'])} note entries keep posting text under 'data'")
    edge("S8->S9", sw["result"] == "accepted", f"state_write.json result {sw['result']}")
    edge("S4->S10", rep["new"] == len(d["new"]) == sum(1 for c in cl if c["claim"] == "new" and c["value"] is True),
         f"report new {rep['new']} = diff new {len(d['new'])} = new claims")
    edge("S5->S10", rep["lookups_s5_from_trace"] == lv["lookups_sent"] and rep["unverified"] == sum(1 for r in lv["results"] if r["label"].startswith("unverified")),
         f"report lookups {rep['lookups_s5_from_trace']} = {lv['lookups_sent']}; unverified {rep['unverified']}")
    edge("S6->S10", rep["claims_total"] == len(cl), f"report claims_total {rep['claims_total']} = {len(cl)} lines")
    edge("S8->S10", sw["result"] in ("accepted", "rejected_stale", "not_attempted", "pending"), f"state_write.json result {sw['result']}")
    edge("S9->S10", notes["version"] == wk["initial_version"] + wk["accepted_writes"],
         f"notes version {notes['version']} = initial {wk['initial_version']} + accepted {wk['accepted_writes']} (live file, unchanged since S9)")
    ends = [x for x in t4 if x.get("outcome") == "checks_end"]
    last_any = ends[-1] if ends else {}
    last_checks = [x for x in ends if x.get("file") == "checks.json"]
    literal = last_any.get("file") == "checks.json" and last_any.get("checks_sha256") == sha(f"{R}/js4/checks.json")
    corrected = bool(last_checks) and last_checks[-1]["checks_sha256"] == sha(f"{R}/js4/checks.json")
    edge("S7->S10", corrected,
         f"the last checks_end line for checks.json carries its sha256 ({corrected}); read literally, 'S7's last line' is the later "
         f"recount of {last_any.get('file')} ({'matches' if literal else 'does not name checks.json'}): PLAN.md section 8 entry 9")
    for name, verdict, kind, how in results:
        print(f"{name:8} {kind:5} {how}")
    fails = [r for r in results if r[1] == "FAIL"]
    print(f"edges: {len(results)}; PASS {len(results) - len(fails) - sum(1 for r in results if r[2] == 'PROXY')}; "
          f"PROXY (hand-off-only, checked on recorded evidence) {sum(1 for r in results if r[2] == 'PROXY')}; FAIL {len(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
