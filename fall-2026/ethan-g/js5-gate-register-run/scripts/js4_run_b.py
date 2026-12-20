"""JS4 Run B (PLAN.md section 2): S0 (and Run A's edge conditions), S6, S6G, S6L, S7, S8, S9.

    /usr/bin/python3 -B scripts/js4_run_b.py --run 2026-12-06

Network: only S6G and S6L (at most 40 lookups + 20 retries in total, one after the other). S9 writes report.md only if every
claim matches its recount; otherwise the run ends incomplete and shows the mismatches.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import collect, js4claims, js4edges, js4run, js4worker, memory, net, plancheck, policy  # noqa: E402

DAY1 = "snapshot/2026-11-25"


class DryFetcher:
    """Dry run only: alternates 200 and 404. Never used for a real run."""

    def __init__(self):
        self.n = 0

    def get(self, url, timeout):
        policy.check_url(url, policy.load_allowlist())
        self.n += 1
        return net.Response(200 if self.n % 2 else 404, b"{}")


def guard(plan, sid, reads=(), writes=()):
    g = policy.Js4Files(plan["steps"][sid]["tokens"])
    for p in reads:
        g.check(ROOT / p, "read")
    for p in writes:
        g.check(ROOT / p, "write")


def write_new(path, text):
    with open(path, "x") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--day2", default=None)
    ap.add_argument("--dry-run", action="store_true", help="no network: every other lookup answers 404 (only in a throwaway copy)")
    a = ap.parse_args()
    day2 = a.day2 or a.run
    snap2 = f"snapshot/{day2}"
    out = ROOT / "out" / a.run
    log = {"run": f"B-{a.run}", "steps": {}, "edges": {}, "started": memory.now()}
    budgets = json.loads((ROOT / "config" / "budgets.json").read_text())
    js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    plan = plancheck.parse((ROOT / "PLAN.md").read_text())
    t0 = time.monotonic()
    deadline = collect.Deadline(time.monotonic, budgets["max_seconds"], js4["worst_case_action_s"], js4["offline_reserve_s"])

    def finish(status):
        log.update(status=status, finished=memory.now(), seconds=round(time.monotonic() - t0, 1))
        (out / "run_B.json").write_text(json.dumps(log, indent=1) + "\n")
        print(f"run B: {status}")
        sys.exit(0 if status == "finished" else 1)

    # S0: the plan, then Run A's outputs and edge conditions
    import subprocess
    guard(plan, "S0", reads=["PLAN.md"], writes=[f"out/{a.run}/plan_check_B.txt"])
    r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "check_plan.py"), "--out", str(out / "plan_check_B.txt")],
                       capture_output=True, text=True)
    log["steps"]["S0"] = r.stdout.strip().splitlines()[0] if r.stdout else r.stderr
    if r.returncode:
        finish("error: plan check failed")
    run_a = json.loads((out / "run_A.json").read_text())
    diffs = {w: json.loads((out / f"diff_{w}.json").read_text()) for w in ("W-G", "W-L")}
    day1_version = run_a["day1_version"]
    for name, (ok, d) in {"S1->S4": js4edges.integrity(ROOT / DAY1), "S3->S5": js4edges.integrity(ROOT / snap2),
                          "S2->S3": js4edges.s2_to_s3(ROOT / snap2, 10, js4["s2_max_requests"]),
                          "S4->S5": js4edges.s4_to_s5(ROOT / "memory", day1_version, ROOT / DAY1),
                          "S5->S6": js4edges.s5_to_s6(diffs, ROOT / DAY1, ROOT / snap2, js4["mass_change_fraction"])}.items():
        log["edges"][name] = {"ok": ok, "detail": d}
        if not ok:
            finish(f"error: edge {name} failed")

    # S6: choose the lookups
    guard(plan, "S6", reads=["memory/notes.json", "labels/labels.csv", f"out/{a.run}/diff_W-G.json"], writes=[f"out/{a.run}/lookups.json"])
    store = memory.Store(ROOT / "memory", lock_wait_s=js4["lock_wait_s"])
    doc = store.read()[1]
    sl = json.loads((ROOT / "runs" / "filter-v1.3" / "shortlist.json").read_text())

    def find(board, pid):
        return next((k for k in (f"greenhouse:{board}:{pid}", f"lever:{board}:{pid}") if k in doc["postings"]), None)
    shortlist_keys = [k for k in (find(x["board"], x["id"]) for x in sl["kept"] + sl["cannot_tell"]) if k]
    with open(ROOT / "labels" / "labels.csv") as f:
        rows = list(csv.DictReader(f))
    labeled = {k for k in (find(r["board"], r["posting_id"]) for r in rows) if k}
    labels = {find(r["board"], r["posting_id"]): r["human_label"] for r in rows if find(r["board"], r["posting_id"])}
    chosen = js4worker.select_lookups(doc, diffs, shortlist_keys, labeled, js4)
    write_new(out / "lookups.json", json.dumps({"chosen": chosen, "groups": {g: sum(1 for c in chosen if c["group"] == g)
                                                                             for g in js4worker.GROUPS}}, indent=1) + "\n")
    log["steps"]["S6"] = {"chosen": len(chosen), "by_group": {g: sum(1 for c in chosen if c["group"] == g) for g in js4worker.GROUPS}}

    # S6G then S6L: one shared request budget, one retry budget, one deadline
    fetcher = (DryFetcher() if a.dry_run else
               net.LiveFetcher(policy.load_allowlist(), budgets["max_redirect_hops"], on_hop=lambda *x: None, before_wait=lambda s: None))
    counter, retries = collect.Counter(js4["s6_max_requests"]), {"left": js4["s6_max_retries_total"]}
    all_lines = []
    for w, sid in (("W-G", "S6G"), ("W-L", "S6L")):
        guard(plan, sid, reads=[f"out/{a.run}/lookups.json"], writes=["memory/notes.json", f"out/{a.run}/liveness_{w}.jsonl"])
        lines = js4worker.lookups(store, w, chosen, fetcher, counter, retries, deadline, time.sleep, f"B-{a.run}",
                                  budgets["request_timeout_s"])
        write_new(out / f"liveness_{w}.jsonl", "".join(json.dumps(l, sort_keys=True) + "\n" for l in lines))
        all_lines += lines
        log["steps"][sid] = {o: sum(1 for l in lines if l["outcome"] == o) for o in sorted({l["outcome"] for l in lines})}
    log["requests_S6"], log["retries_left"] = counter.used, retries["left"]
    ok, d = js4edges.s6_to_s7(chosen, all_lines)
    log["edges"]["S6->S7"] = {"ok": ok, "detail": d}
    if not ok:
        finish("error: edge S6->S7 failed")

    # S7: the claims
    guard(plan, "S7", reads=["memory/notes.json", f"out/{a.run}/liveness_W-G.jsonl"], writes=[f"out/{a.run}/claims.json"])
    doc = store.read()[1]
    day1_doc = js4edges.version_doc(ROOT / "memory", day1_version)
    claims = js4claims.write_claims(doc, diffs, all_lines, f"B-{a.run}", day1_doc)
    write_new(out / "claims.json", json.dumps(claims, indent=1, sort_keys=True) + "\n")
    ok, d = js4edges.s7_to_s8(claims)
    log["edges"]["S7->S8"] = {"ok": ok, "detail": d}
    log["steps"]["S7"] = {"claims": len(claims["claims"])}
    # S8: the checks
    guard(plan, "S8", reads=[f"out/{a.run}/claims.json", f"{DAY1}/manifest.json", f"{snap2}/manifest.json"],
          writes=[f"out/{a.run}/checks.json"])
    checks = js4claims.check(claims, ROOT / DAY1, ROOT / snap2, all_lines, day1_doc, doc, js4["mass_change_fraction"], labels)
    write_new(out / "checks.json", json.dumps(checks, indent=1, sort_keys=True) + "\n")
    st = checks["status"]
    log["steps"]["S8"] = {"gate_ok": checks["gate_ok"], "statuses": {s: sum(1 for v in st.values() if v == s) for s in set(st.values())}}
    # S9: the report, only from matched claims
    guard(plan, "S9", reads=[f"out/{a.run}/checks.json"], writes=[f"out/{a.run}/report.md"])
    ok_u, du = js4edges.unsourced(ROOT / "memory")
    log["memory_unsourced"] = du
    try:
        header = (f"Day 1: `{DAY1}` · Day 2: `{snap2}` (eleven days apart) · memory version {store.read()[0]} "
                  f"(Day-1 version {day1_version}) · every remembered fact has a source: {'yes' if ok_u else 'NO'}")
        write_new(out / "report.md", js4claims.report(claims, checks, header))
        log["steps"]["S9"] = "report written"
    except js4claims.ReportRefused as e:
        log["steps"]["S9"] = f"refused: {e}"
        finish("incomplete: report refused")
    finish("finished")


if __name__ == "__main__":
    assert js4run.RUN_B == ["S0", "S6", "S6G", "S6L", "S7", "S8", "S9"]
    main()
