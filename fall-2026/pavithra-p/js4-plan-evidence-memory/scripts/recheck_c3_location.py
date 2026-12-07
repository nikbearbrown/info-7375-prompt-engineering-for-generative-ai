"""Re-run C3-loc, as fixed on 2026-12-06, on the location claims saved by the Day 1 and Day 2 runs.

    python3 scripts/recheck_c3_location.py

Offline: reads runs/<id>/claims-*.json (Claude's saved answers) and checks-*.json (the source location each run read).
Writes evidence/c3-loc-recheck.txt. It does not change the saved run results.
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent4 import checks, common  # noqa: E402

RUNS = ["20261205T231819Z", "20261207T015823Z"]


def main():
    lines = ["C3-loc re-checked with the fixed rule (every place word must be in the source location).",
             "Old result = what the run saved; new result = the fixed rule on the same claim and location.", ""]
    changed = 0
    for run in RUNS:
        for w in "AB":
            saved = json.loads((common.RUNS / run / f"claims-{w}.json").read_text())
            for item in json.loads((common.RUNS / run / f"checks-{w}.json").read_text()):
                old = item["checks"].get("location")
                if not old:
                    continue
                key = item.get("posting") or item.get("key")
                location = ast.literal_eval(old["reason"].split("source location ", 1)[1])
                claim = saved[key]["fields"]["location"]
                new = checks.c3_location(claim, location)
                changed += new["result"] != old["result"]
                lines.append(f"{run}  {key}  claim {claim['value']!r}  source {location!r}  old {old['result']}  new {new['result']}")
    lines += ["", f"Results changed: {changed}"]
    common.policy().write_text(ROOT / "evidence" / "c3-loc-recheck.txt", "\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
