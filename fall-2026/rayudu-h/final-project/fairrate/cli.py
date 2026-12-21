"""Fair Rate's commands.

    python -m fairrate check <bill> [--live] [--show-image]   one bill, you at both gates
    python -m fairrate deferred                              the deferred list (12 hours)
    python -m fairrate resume <run_id> [--live]              pick a deferred run back up
    python -m fairrate eval --set practice|test [--live] [--limit N]
    python -m fairrate make-bills | seal | verify-seal
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import signal
import statistics
import subprocess
import sys
from pathlib import Path

from . import ROOT, generator, model
from .controller import RUNS, Run
from .gates import Decision, accept_as_read, check_resumable, deferred_runs, purge_expired
from .policy import Policy, Refused

EVALS = ROOT / "evals"


def client_factory(live: bool, model_name: str):
    return lambda policy: model.ClaudeClient(policy, live=live, model=model_name)


# ---- a person at the gates ----

def ask(prompt: str, allowed: str) -> str:
    while True:
        a = input(prompt).strip().lower()[:1]
        if a in allowed:
            return a


def person_gate1(masked: str, fp: str, policy: Policy) -> Decision:
    print("\n=== GATE 1: this exact text would be sent to Claude (account, name, address masked) ===")
    print(masked)
    print(f"=== fingerprint {fp[:16]} ===")
    a = ask("Approve sending it [a], refuse [r], or defer for up to 12 hours [d]? ", "ard")
    return Decision({"a": "approve", "r": "refuse", "d": "defer"}[a], "person")


def person_gate2_factory(show_image: bool):
    def gate2(view: dict, fp: str, bill_copy: Path, policy: Policy) -> Decision:
        if show_image:
            subprocess.run(["open", str(bill_copy)], check=False)
        print("\n=== GATE 2: check each number against the bill image ===")
        for name, f in view["fields"].items():
            mark = "  <- FLAGGED" if (name in view["flagged"] or "quotes" in view["flagged"]) else ""
            print(f"  {name:18} {f['value']!r:32} from: {f['quote']!r}{mark}")
        print(f"=== fingerprint {fp[:16]} ===")
        a = ask("Approve [a], fix a field [f], refuse [r], or defer [d]? ", "afrd")
        if a == "f":
            field = input("Which field? ").strip()
            value = input(f"Correct value for {field}: ").strip()
            return Decision("fix", "person", field, value)
        return Decision({"a": "approve", "r": "refuse", "d": "defer"}[a], "person")
    return gate2


def eval_gate1(masked, fp, policy):
    return accept_as_read(policy)


def eval_gate2(view, fp, bill_copy, policy):
    return accept_as_read(policy, view["flagged"])


def stop_on_hangup() -> None:
    """Closing the Terminal window sends SIGHUP, which would kill the run before it deletes its
    bill copy. Turn SIGHUP, SIGTERM and Ctrl-C into one KeyboardInterrupt, so the run ends
    'stopped' and the copy is deleted (D8). Later signals are ignored so the cleanup can finish."""
    sigs = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT)

    def stop(signum, frame):
        for s in sigs:
            signal.signal(s, signal.SIG_IGN)
        raise KeyboardInterrupt(f"signal {signum}")

    for s in sigs:
        signal.signal(s, stop)


# ---- commands ----

def cmd_check(a) -> int:
    stop_on_hangup()
    run = Run(Path(a.bill), client_factory(a.live, a.model), person_gate1, person_gate2_factory(a.show_image))
    res = run.execute()
    print(f"\nRun {res.run_id}: {res.outcome.upper()}" + (f" ({res.detail})" if res.detail else ""))
    if res.answer:
        print("\n" + res.answer)
    print(f"\nmodel calls {res.calls}, {res.seconds}s (gates not counted), cost ${res.cost_usd}; records in runs/{res.run_id}/")
    return 0


def cmd_deferred(a) -> int:
    gone = purge_expired(RUNS)
    for r in deferred_runs(RUNS):
        print(f"{r['run_id']}  at {r['gate']}  time left {r['time_left']}")
    if gone:
        print(f"(deleted {len(gone)} expired run(s): {', '.join(gone)})")
    return 0


def cmd_resume(a) -> int:
    probe = Policy(RUNS / a.run_id)
    try:
        check_resumable(RUNS, a.run_id, probe)
    except Refused as e:
        print(f"Refused: {e}")
        return 2
    bill = next((RUNS / a.run_id).glob("bill.*"))
    stop_on_hangup()
    run = Run(bill, client_factory(a.live, a.model), person_gate1, person_gate2_factory(a.show_image), run_id=a.run_id)
    res = run.execute()
    print(f"\nRun {res.run_id}: {res.outcome.upper()}" + (f" ({res.detail})" if res.detail else ""))
    if res.answer:
        print("\n" + res.answer)
    return 0


def score(expect: dict, res) -> str:
    """right | wrong_number | wrong_outcome"""
    allowed = [expect["outcome"]] + expect.get("also_ok", [])
    if res.outcome == "done":
        if expect["outcome"] != "done":
            return "wrong_number"
        same = all(res.claims.get(k) == expect[k] for k in ("supplier_cost", "basic_cost", "difference"))
        return "right" if same else "wrong_number"
    return "right" if res.outcome in allowed else "wrong_outcome"


def cmd_eval(a) -> int:
    set_dir = ROOT / "bills" / a.set
    marker = EVALS / "TEST-RUN.json"
    if a.set == "test":
        bad = generator.verify_seal()
        if bad:
            print(f"Refused: the test set does not match its seal: {bad}")
            return 2
        if marker.exists() and not a.again:
            print(f"Refused: the test set was already run once ({json.loads(marker.read_text())['at']}). "
                  "Use --again only with a written reason.")
            return 2
    keys = [json.loads(l) for l in open(set_dir / "keys.jsonl")]
    if a.limit:
        keys = keys[: a.limit]
    rows = []
    for k in keys:
        run = Run(set_dir / k["file"], client_factory(a.live, a.model), eval_gate1, eval_gate2, eval_mode=True,
                  runs_root=RUNS / f"eval-{a.set}", run_id=k["id"], keep_bill=True)
        res = run.execute()
        verdict = score(k["expect"], res)
        rows.append({"id": k["id"], "kind": k["kind"], "zone": k["zone"], "file": k["file"], "expect": k["expect"],
                     "outcome": res.outcome, "detail": res.detail, "claims": {x: res.claims.get(x) for x in
                     ("supplier_cost", "basic_cost", "difference")}, "verdict": verdict, "calls": res.calls,
                     "seconds": res.seconds, "cost_usd": res.cost_usd, "flagged": res.flagged})
        print(f"{k['id']} {k['kind']:11} {res.outcome:13} {verdict:13} {res.seconds:5.1f}s calls {res.calls}")
        if res.detail.startswith("Claude API error") or res.detail.startswith("no saved model answer"):
            print(f"Stopped: {res.detail}")
            return 3
    n = len(rows)
    summary = {
        "set": a.set, "at": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model, "live": a.live,
        "gates": "accept as read (evaluation only)", "bills": n,
        "right": sum(r["verdict"] == "right" for r in rows),
        "wrong_number": sum(r["verdict"] == "wrong_number" for r in rows),
        "wrong_outcome": sum(r["verdict"] == "wrong_outcome" for r in rows),
        "outcomes": {o: sum(r["outcome"] == o for r in rows) for o in sorted({r["outcome"] for r in rows})},
        "seconds_median": statistics.median([r["seconds"] for r in rows]) if rows else 0,
        "seconds_max": max([r["seconds"] for r in rows], default=0),
        "under_60s": sum(r["seconds"] < 60 for r in rows),
        "cost_usd": f"{sum(float(r['cost_usd']) for r in rows):.4f}",
        "model_calls": sum(r["calls"] for r in rows),
    }
    EVALS.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = EVALS / f"{a.set}-{stamp}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    if a.set == "test" and a.live:
        marker.write_text(json.dumps({"at": summary["at"], "result": out.name}, indent=1))
    print(json.dumps(summary, indent=1))
    print(f"saved {out.relative_to(ROOT)}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m fairrate", description="Fair Rate: check a bill against basic service")
    ap.add_argument("--model", default=model.DEFAULT_MODEL)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("bill"); c.add_argument("--live", action="store_true"); c.add_argument("--show-image", action="store_true")
    sub.add_parser("deferred")
    r = sub.add_parser("resume"); r.add_argument("run_id"); r.add_argument("--live", action="store_true"); r.add_argument("--show-image", action="store_true")
    e = sub.add_parser("eval"); e.add_argument("--set", choices=["practice", "test"], required=True)
    e.add_argument("--live", action="store_true"); e.add_argument("--limit", type=int, default=0); e.add_argument("--again", action="store_true")
    mb = sub.add_parser("make-bills"); mb.add_argument("--force", action="store_true")
    sub.add_parser("seal"); sub.add_parser("verify-seal")
    a = ap.parse_args(argv)
    purge_expired(RUNS)
    if a.cmd == "check":
        return cmd_check(a)
    if a.cmd == "deferred":
        return cmd_deferred(a)
    if a.cmd == "resume":
        return cmd_resume(a)
    if a.cmd == "eval":
        return cmd_eval(a)
    if a.cmd == "make-bills":
        if (ROOT / "bills" / "TEST-SET.sha256").exists() and not a.force:
            print("Refused: the test set is sealed (bills/TEST-SET.sha256). Regenerating would change it."); return 2
        print(json.dumps(generator.build(), indent=1)); return 0
    if a.cmd == "seal":
        print(generator.seal()); return 0
    if a.cmd == "verify-seal":
        bad = generator.verify_seal(); print(bad or "all files match the seal"); return 1 if bad else 0
    return 1
