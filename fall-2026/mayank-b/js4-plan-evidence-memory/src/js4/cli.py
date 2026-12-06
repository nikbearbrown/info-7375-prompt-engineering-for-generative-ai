"""js4.py commands. Every command that runs the agent passes S0 (gate) and S1 (plan-check) first."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import claims, edges, gate, memory, notes, plan, policy, summary
from .store import Store, utc_now

ROOT = Path(__file__).resolve().parents[2]


def load_cfg(root=ROOT) -> dict:
    r = lambda p: json.loads(policy.read_bytes(root, p).decode("utf-8"))
    b = r("config/boards.json")
    return {"boards": b, "budgets": r("config/budgets.json"), "filter": r("config/filter.json"),
            "claim_rules": r("config/claim-rules.json"), "seeds": b["seeds"], "replay": b["replay"],
            "claims_sample": b["claims_sample"]}


def out(obj):
    print(json.dumps(obj, indent=1, ensure_ascii=False))


def cmd_init_state(a):
    Store(ROOT, "memory").init(memory.empty())
    Store(ROOT, "notes").init(notes.empty())
    out({"memory": "v0", "notes": "v0", "at": utc_now()})


def cmd_plan_check(a):
    p = plan.load(ROOT)
    res = {"order": plan.order(p["steps"])}
    probe = {"ok": True, "why": "probe skipped (--no-probe)"} if a.no_probe else claims.probe()
    res["claude_probe"] = probe
    res["failures"] = plan.runnable(p, plan.observe(ROOT, p, probe["ok"], load_cfg()["budgets"]))
    out(res)
    return res


def cmd_approve(a):
    rec = {"approved_by": a.name, "date": a.date, "how": a.how, "recorded_at": utc_now(),
           "sha256": gate.hashes(ROOT), "note": "S0 refuses to run if any of these four files changes. A change needs a dated line in PLAN §10 and a new approval."}
    Path(ROOT, "config/plan-approval.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    out(rec)


def cmd_watcher(a):
    from jsa import net
    from .watcher import Watcher
    cfg = load_cfg()
    call = None if a.no_claude else (lambda text: claims.call_cli(text))
    w = Watcher(ROOT, a.run, a.name, cfg, mode=a.mode, fetch=net.fetch, call_claude=call,
                hold_writes=a.hold, check_version=not a.last_writer_wins, replay_dir=cfg["replay"]["dir"])
    rep = w.run()
    out({k: rep[k] for k in ("watcher", "run", "requests", "detail_requests", "claude_calls", "seconds")} | {"memory": rep["memory_write"].get("result"), "version": rep["memory_write"].get("version")})


def cmd_day(a):
    run_id = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ") + f"-{a.label}"
    rd = ROOT / "runs" / run_id
    g = gate.check(ROOT)
    g["hashes_at_run"] = gate.hashes(ROOT)
    policy.write_text(ROOT, f"runs/{run_id}/gate.json", json.dumps(g, indent=1), run_id=run_id)
    if not g["ok"]:
        out({"run": run_id, "exit": "refused", "gate": g})
        return 2
    p = plan.load(ROOT)
    probe = {"ok": False, "why": "--no-claude"} if a.no_claude else claims.probe()
    pc = {"order": plan.order(p["steps"]), "claude_probe": probe,
          "failures": plan.runnable(p, plan.observe(ROOT, p, probe["ok"], load_cfg()["budgets"]))}
    policy.write_text(ROOT, f"runs/{run_id}/plan-check.json", json.dumps(pc, indent=1), run_id=run_id)
    hard = [f for f in pc["failures"] if "claude CLI probe" not in f]
    if hard:
        out({"run": run_id, "exit": "refused", "plan_check": pc})
        return 2
    no_claude = a.no_claude or not probe["ok"]
    mem_start = Store(ROOT, "memory").read()[0]["version"]
    procs = {}
    for w in ("W-GH", "W-AS"):
        cmd = [sys.executable, "-I", str(ROOT / "js4.py"), "watcher", "--run", run_id, "--name", w, "--mode", a.mode]
        if no_claude:
            cmd.append("--no-claude")
        if a.hold == w:
            cmd.append("--hold")
        if a.last_writer_wins:
            cmd.append("--last-writer-wins")
        procs[w] = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    results = {}
    for w, pr in procs.items():
        so, se = pr.communicate()
        results[w] = {"exit": pr.returncode, "stdout_tail": so[-1500:], "stderr_tail": se[-3000:]}
        policy.write_text(ROOT, f"runs/{run_id}/{w}.process.json", json.dumps(results[w], indent=1), run_id=run_id)
    if any(r["exit"] for r in results.values()):
        out({"run": run_id, "exit": "error", "watchers": results})
        return 1
    # S10
    facts = summary.facts_from_reports(rd)
    mem_end = Store(ROOT, "memory").read()[0]["version"]
    text = summary.render(run_id, facts, a.mode) + f"\nMemory: v{mem_start} at the start of the day, v{mem_end} at the end.\n"
    policy.write_text(ROOT, f"runs/{run_id}/facts.json", json.dumps(facts, indent=1), run_id=run_id)
    policy.write_text(ROOT, f"runs/{run_id}/summary.md", text, run_id=run_id)
    narr_text = None
    if not no_claude:
        called = utc_now()
        resp = claims.call_cli_text(summary.narration_prompt(facts))
        policy.write_text(ROOT, f"runs/{run_id}/narration.json", json.dumps({"called_at": called, "model_requested": claims.MODEL,
                          "model_used": claims.model_used(resp), "response": resp}, indent=1, ensure_ascii=False), run_id=run_id)
        narr_text = resp.get("result") if resp.get("subtype") == "success" and not resp.get("is_error") else None
    # S11
    sc = summary.check(ROOT, rd, text, narr_text)
    policy.write_text(ROOT, f"runs/{run_id}/summary-check.json", json.dumps(sc, indent=1, ensure_ascii=False), run_id=run_id)
    if not sc["pass"]:
        policy.write_text(ROOT, f"runs/{run_id}/summary.md", "# FAILED: the summary check did not pass (summary-check.json)\n\n" + text, run_id=run_id)
    ev = edges.verify(ROOT, rd)
    policy.write_text(ROOT, f"runs/{run_id}/edge-checks.json", json.dumps(ev, indent=1), run_id=run_id)
    out({"run": run_id, "exit": "finished", "memory": f"v{mem_start} -> v{mem_end}", "summary_check": sc["pass"], "edges": ev["pass"],
         "watchers": {w: r["stdout_tail"][-400:] for w, r in results.items()}})
    return 0


def cmd_summary_check(a):
    rd = ROOT / "runs" / a.run
    text = Path(a.summary).read_text(encoding="utf-8")
    narr = None
    if a.narration:
        narr = Path(a.narration).read_text(encoding="utf-8")
    res = summary.check(ROOT, rd, text, narr)
    out({"summary": a.summary, "pass": res["pass"], "failed": [r for r in res["summary_rows"] + res["narration_numbers"] if not r["pass"]]})
    return 0 if res["pass"] else 1


def cmd_verify_run(a):
    res = edges.verify(ROOT, ROOT / "runs" / a.run)
    out(res)
    return 0 if res["pass"] else 1


def cmd_memory_diff(a):
    va = json.loads((ROOT / f"state/versions/memory.v{a.a:04d}.json").read_text())
    vb = json.loads((ROOT / f"state/versions/memory.v{a.b:04d}.json").read_text())
    res = {"from": a.a, "to": a.b, "boards": {}}
    for b in sorted(set(p["board"] for p in vb["postings"].values()) | set(p["board"] for p in va["postings"].values())):
        pa = {k: p for k, p in va["postings"].items() if p["board"] == b}
        pb = {k: p for k, p in vb["postings"].items() if p["board"] == b}
        st = lambda p: p["facts"].get("status", {}).get("value")
        res["boards"][b] = {
            "added": sorted(set(pb) - set(pa)),
            "status_changed": sorted([{"key": k, "from": st(pa[k]), "to": st(pb[k]), "source": pb[k]["facts"]["status"]["source"]["kind"]}
                                      for k in set(pa) & set(pb) if st(pa[k]) != st(pb[k])], key=lambda x: x["key"]),
            "counts_from": memory.stats({"postings": pa}).get(b), "counts_to": memory.stats({"postings": pb}).get(b)}
    out(res)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js4.py")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init-state")
    p = sp.add_parser("plan-check"); p.add_argument("--no-probe", action="store_true")
    p = sp.add_parser("approve"); p.add_argument("--name", required=True); p.add_argument("--date", required=True); p.add_argument("--how", required=True)
    p = sp.add_parser("watcher"); p.add_argument("--run", required=True); p.add_argument("--name", choices=["W-GH", "W-AS"], required=True)
    p.add_argument("--mode", choices=["live", "replay"], required=True); p.add_argument("--no-claude", action="store_true")
    p.add_argument("--hold", action="store_true"); p.add_argument("--last-writer-wins", action="store_true")
    p = sp.add_parser("day"); p.add_argument("--label", required=True); p.add_argument("--mode", choices=["live", "replay"], required=True)
    p.add_argument("--no-claude", action="store_true"); p.add_argument("--hold", choices=["W-GH", "W-AS"])
    p.add_argument("--last-writer-wins", action="store_true")
    p = sp.add_parser("summary-check"); p.add_argument("--run", required=True); p.add_argument("--summary", required=True); p.add_argument("--narration")
    p = sp.add_parser("verify-run"); p.add_argument("--run", required=True)
    p = sp.add_parser("memory-diff"); p.add_argument("a", type=int); p.add_argument("b", type=int)
    a = ap.parse_args(argv)
    fn = {"init-state": cmd_init_state, "plan-check": cmd_plan_check, "approve": cmd_approve, "watcher": cmd_watcher,
          "day": cmd_day, "summary-check": cmd_summary_check, "verify-run": cmd_verify_run, "memory-diff": cmd_memory_diff}[a.cmd]
    rc = fn(a)
    return rc if isinstance(rc, int) else 0
