"""Controlled failure C: the model returns broken answers on purpose.

Runs the real agent loop (citeline.loop.run_loop, unchanged) on dev-02 with a scripted stand-in for Claude,
one case at a time. Only the model's raw text is faked; parsing, the retry, the checker and the gate's
review rule are the real code.

  1 garbage-twice      invalid JSON, then invalid JSON again    -> retried once, contract broken, sent to the gate
  2 retry-recovers     invalid JSON, then a correct answer      -> retried once, recovered, passes the checker
  3 invented-line      valid JSON citing a line not in the log  -> contract OK, checker FAILS it, sent to the gate

No real model calls, so it costs nothing and needs no network. Writes only under
results/controlled-failure-contract-<time>/.

  .venv/bin/python scripts/controlled_failure_contract.py
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from citeline.data import load_incidents   # noqa: E402
from citeline.loop import run_loop         # noqa: E402

INCIDENT = "dev-02"
BROKEN_CONTRACT = "an answer broke the contract after its retry"
CHECKER_FAILED = "the checker failed a run"


class CountingBudget:
    """Never runs out. The budget is not what this test is about (controlled failure B covered it)."""
    def __init__(self):
        self.calls = 0

    def exhausted(self):
        return None

    def spend(self):
        self.calls += 1


def scripted_model(outputs: list):
    queue = list(outputs)

    def model_fn(prompt: str) -> str:
        raw = queue.pop(0)
        print(f"    fake model returned: {raw}")
        return raw
    return model_fn


def run_case(name: str, inc: dict, outputs: list, base: Path) -> dict:
    out_dir = base / name
    out_dir.mkdir(parents=True, exist_ok=False)
    budget = CountingBudget()
    print("\n" + "#" * 72 + f"\n# CASE {name}\n" + "#" * 72)
    summary = run_loop([inc], scripted_model(outputs), budget, out_dir, runs_per_incident=1, max_retries=1)
    run = summary["incidents"][inc["id"]][0]
    reasons = summary["review"].get(inc["id"], [])
    print(f"    calls: {summary['calls']}   retries: {run['retries']}   contract_broken: {run['contract_broken']}")
    print(f"    error: {run['error']}")
    print(f"    checker: {json.dumps(run['check'])}")
    print(f"    sent to human gate: {'yes, ' + '; '.join(reasons) if reasons else 'no'}")
    return {"summary": summary, "run": run, "reasons": reasons}


def main() -> int:
    inc = next(iter(load_incidents(ROOT / "incidents", ids=[INCIDENT])))
    if not inc.get("key"):
        inc["key"] = json.loads((ROOT / "incidents" / INCIDENT / "answer.json").read_text())
    key = inc["key"]
    n_lines = len(inc["log_text"].splitlines())
    decisive = key["decisive_lines"][0]
    invented = n_lines + 500

    good = json.dumps({"cause": key["cause"], "cited_lines": [decisive],
                       "reason": "scripted correct answer citing a decisive line"})
    fake = json.dumps({"cause": key["cause"], "cited_lines": [decisive, invented],
                       "reason": "scripted answer that also cites a line the log does not have"})

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = ROOT / "results" / f"controlled-failure-contract-{stamp}"
    print(f"incident: {INCIDENT} ({n_lines} lines, key={key['cause']}, decisive line {decisive})   "
          f"output: {base.relative_to(ROOT)}")

    c1 = run_case("1-garbage-twice", inc, ["I think it's the database.", "Root cause: db_slow, line 13"], base)
    c2 = run_case("2-retry-recovers", inc, ["Sure! Here is my analysis...", good], base)
    c3 = run_case("3-invented-line", inc, [fake], base)

    checks = [
        ("1 garbage-twice: 2 calls, 1 retry, contract broken, sent to gate",
         c1["summary"]["calls"] == 2 and c1["run"]["retries"] == 1 and c1["run"]["contract_broken"]
         and BROKEN_CONTRACT in c1["reasons"]),
        ("2 retry-recovers: 2 calls, 1 retry, answer kept, passes checker, not sent to gate",
         c2["summary"]["calls"] == 2 and c2["run"]["retries"] == 1 and not c2["run"]["contract_broken"]
         and bool(c2["run"]["check"]) and c2["run"]["check"]["passed"] and not c2["reasons"]),
        ("3 invented-line: 1 call, contract OK, checker FAILS, sent to gate",
         c3["summary"]["calls"] == 1 and not c3["run"]["contract_broken"]
         and bool(c3["run"]["check"]) and not c3["run"]["check"]["passed"] and CHECKER_FAILED in c3["reasons"]),
    ]
    print("\n" + "=" * 72 + "\nRESULT")
    for label, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    all_ok = all(ok for _, ok in checks)
    print("  CONTROLLED FAILURE C: " + ("PASS, broken answers were retried once, then caught and sent to a person"
                                         if all_ok else "FAIL, investigate before going further"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
