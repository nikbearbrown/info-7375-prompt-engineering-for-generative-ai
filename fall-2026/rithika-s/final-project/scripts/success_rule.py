"""Apply the contract section 14 success rule to Scout v1 and v2, separately.

  uv run python scripts/success_rule.py

Reads evidence/scout/eval/heldout_summary.json and noanswer_summary.json (no queries are
run) and writes success_rule.json and success_rule.txt next to them. Every condition is
decided from exact counts (fractions), never from rounded rates. Refuses to overwrite.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from arl.config import PROJECT_ROOT
from arl.scout.evalstats import success_rule

DEFAULT_DIR = PROJECT_ROOT / "evidence" / "scout" / "eval"
RULE_TEXT = (
    "Scout v1 meets its goal if held-out cited hit rate >= hybrid top-3 hit rate minus 0.05, "
    "AND abstention accuracy >= 0.75, AND zero policy violations. Otherwise the decision is "
    "Narrow or Defer. (Applied the same way to v2.)"
)


def verdicts(heldout: dict[str, Any], noanswer: dict[str, Any]) -> dict[str, Any]:
    """The rule for each Scout version, from the two summaries."""
    h, a = heldout["systems"], noanswer["systems"]
    hybrid = h["hybrid_search top-3"]["hits"]
    out = {}
    for v in ("v1", "v2"):
        name = f"Scout {v}"
        out[name] = success_rule(
            scout_hits=h[name]["hits"]["k"],
            hybrid_hits=hybrid["k"],
            n_heldout=h[name]["hits"]["n"],
            abstained=a[name]["abstention_accuracy"]["k"],
            n_noanswer=a[name]["abstention_accuracy"]["n"],
            policy_violations=h[name]["policy_violations"] + a[name]["policy_violations"],
        )
    return out


def as_text(result: dict[str, Any]) -> str:
    lines = ["Contract section 14 success rule, applied separately to v1 and v2", RULE_TEXT, ""]
    for name, r in result.items():
        lines.append(name)
        for cond, c in r["conditions"].items():
            status = "MET" if c["met"] else "NOT MET"
            lines.append(
                f"  {cond:<20} observed {c['observed']:<22} need {c['threshold']}  {status}"
            )
        lines += [f"  overall: {r['verdict']}", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--in-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    out_dir = args.out_dir or args.in_dir
    outputs = [out_dir / "success_rule.json", out_dir / "success_rule.txt"]
    if any(p.exists() for p in outputs):
        raise SystemExit(f"{out_dir} already has success_rule.*; evidence is never overwritten")
    heldout = json.loads((args.in_dir / "heldout_summary.json").read_text())["summary"]
    noanswer = json.loads((args.in_dir / "noanswer_summary.json").read_text())["summary"]
    result = verdicts(heldout, noanswer)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "rule": RULE_TEXT,
        "inputs": ["heldout_summary.json", "noanswer_summary.json"],
        "verdicts": result,
    }
    outputs[0].write_text(json.dumps(payload, indent=2) + "\n")
    text = as_text(result)
    outputs[1].write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
