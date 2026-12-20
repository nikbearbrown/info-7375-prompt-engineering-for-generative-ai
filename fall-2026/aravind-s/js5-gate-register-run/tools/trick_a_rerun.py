"""Trick A, as frozen and with the US address a real San Francisco Ashby posting carries (AFTER-REVEAL.md).

Usage, from the repo root:  python3 tools/trick_a_rerun.py

Runs FILTER.md on the kit's Trick A twice through the same judge the scorer uses (tools/score_eval.py): once exactly as
frozen in js5/eval/2026-12-07T044944Z/tricks.json, once with only an `address` added (United States, California,
San Francisco). Prints both results and the cutoff. Writes nothing. Run after the reveal; the frozen RESULTS.md is
unchanged by it.
"""

import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from job_agent import filter as flt  # noqa: E402

TRICKS = REPO / "js5" / "eval" / "2026-12-07T044944Z" / "tricks.json"
ADDRESS = {"postalAddress": {"addressCountry": "United States", "addressRegion": "California",
                             "addressLocality": "San Francisco"}}


def describe(record: dict) -> str:
    if record["fate"] == "rejected":
        return f"rejected by {record['deciding_rule']}"
    if record["fate"] == "cannot_tell":
        return f"cannot tell: {record['cannot_tell']}"
    return f"kept, score {record['score']}"


def main() -> int:
    rules, profile = flt.load_rules(flt.FILTER_MD), flt.load_profile(flt.JANE)
    frozen = next(t for t in json.loads(TRICKS.read_text()) if t["id"] == "seeded-trick-a")
    with_address = copy.deepcopy(frozen)
    with_address["address"] = ADDRESS
    print(f"FILTER.md {rules['version']}; cutoff (shortlist_min) {rules['ranking']['shortlist_min']}")
    for name, posting in (("as frozen", frozen), ("with the US address", with_address)):
        print(f"Trick A {name}: {describe(flt.judge(posting, profile, rules, board='seeded'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
