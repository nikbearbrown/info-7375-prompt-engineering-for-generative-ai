"""Turn a finished run into a proposal for a person to review.

    python -m sf.propose out/<run>       # writes out/<run>/proposal.json and proposal.md (no network, no model)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sf import gate as G
from sf import spec as SP
from sf.loop import utc
from sf.policy import Policy, guarded_write


def render(prop: dict) -> str:
    L = [f"# Proposal {prop['run_id']}", "",
         f"- fingerprint `{prop['fingerprint']}`",
         f"- proposer `{prop['proposer']}`; loop exit `{prop['loop_exit']}` ({prop['loop_reason']})",
         f"- dev faults caught {len(prop['dev_caught'])}/{len(prop['dev_caught']) + len(prop['dev_uncaught'])}"
         + (f"; **not caught: {', '.join(prop['dev_uncaught'])}**" if prop["dev_uncaught"] else ""),
         f"- dev data sha256 `{prop['data_sha'][:16]}…`; dev catalogue sha256 `{prop['catalogue_dev_sha'][:16]}…`", "",
         "Counts are failing rows: on the clean dev slice, then on each dev-faulted copy. "
         "A test fails when the count is above its `error_if`.", ""]
    faults = sorted({k for row in prop["scorecard"].values() for k in row if k != "clean"})
    L += ["| test | type | error_if | clean | " + " | ".join(faults) + " |",
          "| :--- | :--- | ---: | ---: | " + " | ".join("---:" for _ in faults) + " |"]
    for t in prop["suite"]:
        row = prop["scorecard"][t["id"]]
        cells = [(f"**{row[f]}**" if row[f] > t["error_if"] else str(row[f])) for f in faults]
        L.append(f"| `{t['id']}` | {t['type']} | {t['error_if']} | {row['clean']} | " + " | ".join(cells) + " |")
    L += ["", "## Each test as SQL", ""]
    for t in prop["suite"]:
        L += [f"**{t['id']}**: {t.get('rationale', '')}", "", "```sql", SP.compile_sql(t, "trips", sandbox=False), "```", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    run = Path(argv[0])
    root = Path.cwd()
    pol = Policy(root, "loop")
    report = json.loads((run / "report.json").read_text())
    try:
        prop = G.build_proposal(report, utc())
    except ValueError as e:
        print(f"no proposal: {e}")
        return 3
    guarded_write(pol, run / "proposal.json", json.dumps(prop, indent=2, ensure_ascii=False) + "\n")
    guarded_write(pol, run / "proposal.md", render(prop))
    print(f"proposal {prop['fingerprint'][:12]}: {len(prop['suite'])} tests -> {run}/proposal.md")
    print(f"  next (a person): python -m sf.approve {run} --approver <you>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
