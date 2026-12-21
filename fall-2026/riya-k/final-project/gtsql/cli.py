"""Command line. Run from the final-project folder:

  python3 -m gtsql.cli probe                                  # live: prove claude -p has no tools
  python3 -m gtsql.cli run --set dev --attempts 3 --run-id X  # live Claude (needs Claude Code login)
  python3 -m gtsql.cli run --set dev --offline-gold --run-id X  # offline: a scripted model that returns gold SQL
  python3 -m gtsql.cli ask "How many tracks are longer than five minutes?"   # one question, live, prints the loop
  python3 -m gtsql.cli summary --run X
  python3 -m gtsql.cli review --run X                         # writes runs/X/review.html
  python3 -m gtsql.cli publish --run X --decision path.json   # the gate: writes published/X/REPORT.md or refuses
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import gate, harness, model

ROOT = harness.ROOT


def offline_gold_model(set_name):
    """Scripted model replying with each question's gold SQL, in order. Labeled 'scripted (not Claude)'.
    Used to run the whole pipeline from a fresh clone without a Claude login."""
    d = json.loads((ROOT / "eval" / ("heldout.json" if set_name == "heldout" else "dev.json")).read_text())
    qs = d.get(set_name) or d.get("dev")
    replies = [f"```sql\n{q['gold_sql']}\n```" for q in qs]
    m = model.ScriptedModel(replies)
    m.name = "scripted gold replay (not Claude)"
    return m


def summary(run_id):
    card = json.loads((ROOT / "runs" / run_id / "card.json").read_text())
    print(f"run {card['run_id']}  set={card['set']}  model={card['model']}  attempts={card['attempts']}")
    print(json.dumps(card["summary"], indent=1))
    for q in card["questions"]:
        print(f"  {q['id']:4} {q['stop']:17} {q['grade']:4} att={q['attempts']} {q.get('cause') or ''}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gtsql")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe")
    k = sub.add_parser("ask")
    k.add_argument("question")
    r = sub.add_parser("run")
    r.add_argument("--set", required=True, choices=["dev", "heldout", "failures"])
    r.add_argument("--attempts", type=int, default=3, choices=[1, 2, 3])
    r.add_argument("--run-id", required=True)
    r.add_argument("--offline-gold", action="store_true")
    for name in ("summary", "review"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True)
    p = sub.add_parser("publish")
    p.add_argument("--run", required=True)
    p.add_argument("--decision", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "probe":
        rec = model.claude_cli_probe()
        print(json.dumps(rec, indent=1))
        return 0 if rec["passed"] else 1
    if a.cmd == "run":
        if a.offline_gold:
            if a.set == "failures":
                sys.exit("--offline-gold has no gold SQL for the failure cases")
            mdl = offline_gold_model(a.set)
        else:
            probe = model.claude_cli_probe()
            if not probe["passed"]:
                sys.exit(f"no-tools probe FAILED, refusing to run: {probe}")
            mdl = model.ClaudeCLI()
        path = harness.run(a.set, mdl, a.attempts, a.run_id)
        print(f"wrote {path.relative_to(ROOT)}")
        summary(a.run_id)
        return 0
    if a.cmd == "ask":
        from . import agent, policy
        def show(e):
            ev = e["event"]
            if ev == "observe":
                print(f"OBSERVE  question: {e['question']}  (budget: {e['max_attempts']} attempts)")
            elif ev == "decide":
                print(f"DECIDE   attempt {e['attempt']}, model {e['model']} replied:\n" +
                      "\n".join("         " + l for l in e["reply"].strip().splitlines()))
            elif ev == "act":
                print(f"ACT      run_sql -> {e['kind']}, {e['n_rows']} row(s){'  ' + e['error'] if e['error'] else ''}")
            elif ev == "check":
                print(f"CHECK    own check {'passed' if e['passed'] else 'FAILED'}: {e['why']}")
            elif ev == "stop":
                print(f"STOP     {e['stop']}" + (f"  ({e.get('why')})" if e.get("why") else ""))
        if not model.claude_cli_probe()["passed"]:
            sys.exit("no-tools probe FAILED, refusing to run")
        print("no-tools probe passed")
        con = policy.connect(harness.DB)
        out = agent.answer(a.question, con, model.ClaudeCLI(), model.CallBudget(), policy.schema(harness.DB), log=show)
        for r in out["rows"][:10]:
            print("         ", r)
        return 0
    if a.cmd == "summary":
        summary(a.run)
        return 0
    if a.cmd == "review":
        from . import review
        out = review.write(a.run)
        print(f"wrote {out.relative_to(ROOT)}  (open it in a browser)")
        return 0
    if a.cmd == "publish":
        d = ROOT / "runs" / a.run
        decision = json.loads(Path(a.decision).read_text())
        res = gate.publish(d / "card.json", d / "log.jsonl", decision, datetime.now(timezone.utc),
                           ROOT / "published" / a.run)
        if "written" in res:
            res["written"] = str(Path(res["written"]).relative_to(ROOT))
        line = {"run": a.run, **res, "decision_id": decision.get("decision_id")}
        with open(ROOT / "published" / "gate-log.jsonl", "a") as f:
            f.write(json.dumps(line) + "\n")
        print(json.dumps(line, indent=1))
        return 0 if res["outcome"] == "approve" else 2


if __name__ == "__main__":
    sys.exit(main())
