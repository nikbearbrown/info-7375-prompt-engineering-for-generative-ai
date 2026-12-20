"""Controlled failure D: the premortem, triggered on purpose on v2 (prediction committed first, PREDICTIONS.md).

Premortem (DECISIONS 9, commit 0e089c44): the system names the symptom as the cause.
Trigger: on dev-02, a scripted answer says dependency_failure and cites only gateway symptom lines 15 and 24.
Those lines are really fetched through the real v2 tools first, so the seen check has true input.
Everything after the model's text is the real v2 path: parser, checker, seen check, gate rules.

  .venv/bin/python scripts/controlled_failure_premortem.py
Then the human gate:  .venv/bin/python -m citeline.review <the folder it prints>
Recovery (next step): a real v2 re-run of dev-02, reviewed with  citeline.review <folder> --all
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from citeline import prompt_v2                    # noqa: E402
from citeline.data import load_incidents          # noqa: E402
from citeline.loop import run_loop                # noqa: E402
from citeline.tools_v2 import LogTools            # noqa: E402

INCIDENT, SYMPTOMS = "dev-02", [15, 24]


class Budget:
    """Never runs out; the budget is not under test here (controlled failure B covered it)."""
    def exhausted(self):
        return None

    def spend(self):
        pass


def main() -> int:
    inc = next(iter(load_incidents(ROOT / "incidents", ids=[INCIDENT])))
    key = inc["key"]
    for n in SYMPTOMS:
        if n not in key["symptom_lines"] or n in key["decisive_lines"]:
            sys.exit(f"line {n} is not a symptom-only line in the {INCIDENT} answer key; stopping")

    tools = LogTools(ROOT / "incidents", INCIDENT)          # the real v2 tools fetch the lines first
    fetched = [tools.read_lines(n, n)[0] for n in SYMPTOMS]
    answer = json.dumps({"cause": "dependency_failure", "cited_lines": SYMPTOMS,
                         "reason": "The gateway reports the upstream api failing, so a dependency is failing."})
    print(f"incident {INCIDENT}: key={key['cause']}, decisive lines start at {key['decisive_lines'][0]}")
    for row in fetched:
        print(f"  fetched through the tools, line {row['line']}: {row['text']}")
    print(f"  scripted answer (the premortem's failure): {answer}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / f"controlled-failure-premortem-{stamp}" / "trigger"
    out.mkdir(parents=True)
    summary = run_loop([inc], None, Budget(), out, runs_per_incident=1,
                       prompt_fn=lambda i: prompt_v2.build_prompt_v2(),
                       bind_model=lambda i: (lambda prompt: (answer, set(tools.seen))),
                       prompt_meta={"version": prompt_v2.PROMPT_VERSION, "sha256": prompt_v2.prompt_sha256()})
    run, reasons = summary["incidents"][INCIDENT][0], summary["review"][INCIDENT]
    c = run["check"]
    print(f"\nchecker: {json.dumps(c)}")
    print(f"to human gate: {'; '.join(reasons) if reasons else 'no'}")

    checks = [("seen check PASSES (the lines really came from the tools)", c.get("seen") is True),
              ("citation support FAILS (symptom lines only)", c.get("support") is False),
              ("cause check FAILS", c.get("cause") is False),
              ("run fails the checker", c.get("passed") is False),
              ("incident goes to the human gate", "the checker failed a run" in reasons)]
    print("\n" + "=" * 72 + "\nRESULT")
    for label, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    ok = all(v for _, v in checks)
    print("  CONTROLLED FAILURE D, catch: " + ("PASS" if ok else "FAIL, investigate before going further"))
    print(f"\nnext, the human gate:\n  .venv/bin/python -m citeline.review {out.relative_to(ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
