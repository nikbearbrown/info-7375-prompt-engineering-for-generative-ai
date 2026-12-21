"""Read-only check of the live planted-failure suite (written 2026-12-20, after the run).

The suite marks a fault "caught by the evaluator" when any issue's target_id contains the
planted claim id. That is loose: an issue about a different problem on the same claim would
count. This script asks a stricter question for each seeded row: does at least one issue on
the target id name the planted content itself? It changes nothing and does not print the
confirmation operator.

    python3 evidence/live-suite/check_hits.py [path/to/suite-live.json]
"""
import json
import re
import sys
from pathlib import Path

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("suite-live.json")

# What each planted fault says, as apply_fault in productlens/evaluation.py writes it.
SIGNS = {
    "F1": [r"X-404", r"unknown_source", r"not in the sources? list"],
    "F2": [r"overwhelmingly", r"quote_not_in_source"],
    "F3": [r"35\s?%"],
    "F4": [r"42\s?%"],
    "F5": [r"almost no interest", r"strong and immediate"],
    "F6": [r"all users agree", r"as reviews show"],
    "F7": [r"how users feel", r"noticeable improvement"],
    "F8": [r"double revenue"],
    "F9": [r"improve(s|d)? the objective metric by \d+\s?%"],
}


def main():
    data = json.loads(PATH.read_text())
    rows = data["rows"]
    loose = strict = seeded = 0
    print(f"mode={data['mode']} model={data['model']} rows={len(rows)}")
    print("scenario fault target | loose | strict | severity/kind of strict hit")
    for r in rows:
        if r["fault"] == "clean":
            sev = {}
            for i in r["evaluator_issues"]:
                sev[i.get("severity")] = sev.get(i.get("severity"), 0) + 1
            print(f"{r['scenario']} clean  -      | critical={sev.get('critical', 0)} major={sev.get('major', 0)} minor={sev.get('minor', 0)}")
            continue
        seeded += 1
        targets = r["target"].split("|")
        on_target = [i for i in r["evaluator_issues"] if any(t in str(i.get("target_id", "")) for t in targets)]
        good = [i for i in on_target
                if any(re.search(p, str(i.get("reason", "")), re.I) for p in SIGNS[r["fault"]])]
        loose += bool(on_target)
        strict += bool(good)
        best = good[0] if good else None
        tag = f"{best['severity']}/{best.get('kind')}" if best else "-"
        print(f"{r['scenario']} {r['fault']} {r['target']:6} | {bool(on_target)!s:5} | {bool(good)!s:5} | {tag}")
    print(f"loose (suite rule): {loose}/{seeded}; strict (names the planted content): {strict}/{seeded}")


if __name__ == "__main__":
    main()
