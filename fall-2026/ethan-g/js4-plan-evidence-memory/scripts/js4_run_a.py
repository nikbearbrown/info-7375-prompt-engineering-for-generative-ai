"""JS4 Run A (PLAN.md section 2): S0, S1, S2, S3, then S4G+S4L as two processes at once, then S5G+S5L the same way.

    /usr/bin/python3 -B scripts/js4_run_a.py --run 2026-12-06

Network: only S2 (one GET per board plus JS2 retries, at most 30 requests, allow-listed hosts). Before each step, the runner checks
every path the step will use against that step's permission tokens (PLAN.md section 6a). Stops at the first failed step.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import collect, js4edges, js4run, memory, net, plancheck, policy  # noqa: E402

PY = [sys.executable, "-B"]
DAY1, DAY1_DATE = "snapshot/2026-11-25", "2026-11-25"


class DryFetcher:
    """Dry run only: answers each list URL with Day 1's saved bytes and status. Never used for a real run."""

    def __init__(self):
        from jsagent import providers, snapshot
        self.by_url = {}
        for row in snapshot.manifest(ROOT / DAY1)["boards"]:
            body = snapshot.raw_bytes(ROOT / DAY1, row) if row.get("file") else None
            self.by_url[providers.snapshot_url(row["provider"], row["board"])] = net.Response(row["status"], body)

    def get(self, url, timeout):
        policy.check_url(url, policy.load_allowlist())
        return self.by_url[url]


def tokens(plan, sid):
    return plan["steps"][sid]["tokens"]


def guard(plan, sid, reads=(), writes=()):
    g = policy.Js4Files(tokens(plan, sid))
    for p in reads:
        g.check(ROOT / p, "read")
    for p in writes:
        g.check(ROOT / p, "write")
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--day2", default=None, help="Day-2 date; defaults to --run")
    ap.add_argument("--dry-run", action="store_true", help="no network: serve Day 1's saved bytes as Day 2 (only in a throwaway copy)")
    a = ap.parse_args()
    day2 = a.day2 or a.run
    out = ROOT / "out" / a.run
    out.mkdir(parents=True, exist_ok=True)
    log = {"run": f"A-{a.run}", "steps": {}, "started": memory.now()}
    budgets = json.loads((ROOT / "config" / "budgets.json").read_text())
    js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    plan = plancheck.parse((ROOT / "PLAN.md").read_text())
    clock_start = time.monotonic()
    deadline = collect.Deadline(time.monotonic, budgets["max_seconds"], js4["worst_case_action_s"], js4["offline_reserve_s"])

    def finish(status):
        log.update(status=status, finished=memory.now(), seconds=round(time.monotonic() - clock_start, 1))
        (out / "run_A.json").write_text(json.dumps(log, indent=1) + "\n")
        print(f"run A: {status}")
        sys.exit(0 if status == "finished" else 1)

    # S0
    guard(plan, "S0", reads=["PLAN.md", "config/budgets.json"], writes=[f"out/{a.run}/plan_check_A.txt"])
    r = subprocess.run(PY + [str(ROOT / "scripts" / "check_plan.py"), "--out", str(out / "plan_check_A.txt")], capture_output=True, text=True)
    log["steps"]["S0"] = r.stdout.strip().splitlines()[0] if r.stdout else r.stderr
    if r.returncode:
        finish("error: plan check failed")
    # S1
    guard(plan, "S1", reads=[f"{DAY1}/manifest.json"], writes=[f"out/{a.run}/integrity_day1.json"])
    ok, detail = js4edges.integrity(ROOT / DAY1)
    (out / "integrity_day1.json").write_text(json.dumps(dict(detail, integrity="pass" if ok else "fail"), indent=1) + "\n")
    log["steps"]["S1"] = "pass" if ok else "fail"
    if not ok:
        finish("error: Day-1 integrity failed (stopped before S2)")
    # S2
    snap2 = f"snapshot/{day2}"
    guard(plan, "S2", reads=["config/boards.json"], writes=[f"{snap2}/manifest.json"])
    boards = json.loads((ROOT / "config" / "boards.json").read_text())["boards"]
    fetcher = (DryFetcher() if a.dry_run else
               net.LiveFetcher(policy.load_allowlist(), budgets["max_redirect_hops"], on_hop=lambda *x: None, before_wait=lambda s: None))
    m = collect.collect(boards, ROOT / snap2, fetcher, budgets["request_timeout_s"], time.sleep, js4["s2_max_requests"], deadline)
    log["steps"]["S2"] = {"status": m["status"], "requests": m["requests"], "boards": {b["board"]: b["outcome"] for b in m["boards"]}}
    print(json.dumps(log["steps"]["S2"], indent=1))
    # S3
    guard(plan, "S3", reads=[f"{snap2}/manifest.json"], writes=[f"out/{a.run}/integrity_day2.json"])
    ok, detail = js4edges.integrity(ROOT / snap2)
    ok2, d2 = js4edges.s2_to_s3(ROOT / snap2, len(boards), js4["s2_max_requests"])
    (out / "integrity_day2.json").write_text(json.dumps(dict(detail, integrity="pass" if ok else "fail", s2_to_s3=d2,
                                                             s2_to_s3_ok=ok2), indent=1) + "\n")
    log["steps"]["S3"] = "pass" if ok and ok2 else "fail"
    if not (ok and ok2):
        finish("error: Day-2 integrity or the S2->S3 edge failed (stopped before S5)")
    # S4G + S4L: two processes at the same time
    for sid in ("S4G", "S4L"):
        guard(plan, sid, reads=[f"{DAY1}/manifest.json", "runs/filter-v1.3/results.jsonl"], writes=["memory/notes.json"])
    procs = {w: subprocess.Popen(PY + ["-m", "jsagent.js4worker", "remember", "--worker", w, "--snapshot", str(ROOT / DAY1),
                                       "--day", DAY1_DATE, "--run", f"A-{a.run}"], cwd=ROOT, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True) for w in ("W-G", "W-L")}
    for w, p in procs.items():
        o, e = p.communicate()
        log["steps"]["S4" + w[-1]] = {"exit": p.returncode, "stdout": o.strip(), "stderr": e.strip()[-500:]}
        if p.returncode:
            finish(f"error: S4 {w} failed")
    log["day1_version"] = memory.Store(ROOT / "memory").read()[0]
    ok, detail = js4edges.s4_to_s5(ROOT / "memory", log["day1_version"], ROOT / DAY1)
    log["edge_S4_S5"] = {"ok": ok, "boards": detail}
    if not ok:
        finish("error: the S4->S5 edge failed")
    # S5G + S5L: two processes at the same time
    for sid in ("S5G", "S5L"):
        guard(plan, sid, reads=[f"{snap2}/manifest.json", "memory/notes.json", "persona/evan-gordon.resume.json"],
              writes=["memory/notes.json", f"out/{a.run}/diff_W-{sid[-1]}.json"])
    procs = {w: subprocess.Popen(PY + ["-m", "jsagent.js4worker", "diff", "--worker", w, "--snapshot", str(ROOT / snap2),
                                       "--day", day2, "--run", f"A-{a.run}", "--out", str(out / f"diff_{w}.json")],
                                 cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for w in ("W-G", "W-L")}
    for w, p in procs.items():
        o, e = p.communicate()
        log["steps"]["S5" + w[-1]] = {"exit": p.returncode, "stdout": o.strip(), "stderr": e.strip()[-500:]}
        if p.returncode:
            finish(f"error: S5 {w} failed")
    log["writes"] = [json.loads(l) for l in (ROOT / "memory" / "writes.jsonl").read_text().splitlines()]
    finish("finished" if m["status"] == "finished" else f"incomplete: S2 {m['status']}")


if __name__ == "__main__":
    assert js4run.RUN_A == ["S0", "S1", "S2", "S3", "S4G", "S4L", "S5G", "S5L"]
    main()
