"""CONSTRUCTED planted-error check (EVIDENCE.md "Report numbers").

    python scripts/planted_report_error.py out/js4/<run> [--field <count key>]

Copies <run>/report.json to <run>/report_PLANTED_CONSTRUCTED.json with ONE count changed to 99,
then runs the S9 checker (check_report against numbers recomputed from saved files) on both
the real report and the planted copy. The real report is never modified: its sha256 is
recorded before and after.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from _evidence import ROOT, save_evidence

from agent.policy import check_read, write_atomic
from agent.run_js4 import s9_check

PLANTED = "report_PLANTED_CONSTRUCTED.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pick_field(counts):
    for k, v in counts.items():
        if k.startswith("diff.") and k.endswith(".new") and v != 99:
            return k
    return next(k for k, v in counts.items() if v != 99)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run_dir", help="out/js4/<run>")
    ap.add_argument("--field", default=None, help="count key to plant 99 into (default: first diff.*.new)")
    args = ap.parse_args(argv)

    run_dir = check_read(ROOT / args.run_dir, ROOT)
    real = run_dir / "report.json"
    before = sha(real)
    report = json.loads(real.read_text(encoding="utf-8"))
    field = args.field or pick_field(report["counts"])
    if field not in report["counts"]:
        print(f"unknown field {field!r}; choices: {', '.join(report['counts'])}")
        return 2

    planted = json.loads(json.dumps(report))
    original_value = planted["counts"][field]
    planted["counts"][field] = 99
    planted["CONSTRUCTED"] = (f"PLANTED ERROR for the S9 demo: counts[{field!r}] changed from "
                              f"{original_value} to 99. Not a real report.")
    write_atomic(run_dir / PLANTED, json.dumps(planted, indent=2, ensure_ascii=False) + "\n", ROOT)

    real_check = s9_check(run_dir, ROOT, "report.json")
    planted_check = s9_check(run_dir, ROOT, PLANTED)
    after = sha(real)

    out = {
        "CONSTRUCTED": True,
        "run_dir": str(run_dir.relative_to(ROOT.resolve())),
        "planted_file": PLANTED,
        "field": field, "real_value": original_value, "planted_value": 99,
        "real_report_mismatches": real_check["mismatches"],
        "planted_report_mismatches": planted_check["mismatches"],
        "caught": planted_check["mismatches"] == [{"field": field, "reported": 99, "recomputed": original_value}],
        "real_report_sha256_before": before, "real_report_sha256_after": after,
        "real_report_unchanged": before == after,
    }
    p = save_evidence(f"planted_report_error_{run_dir.name}.json", out)
    print(json.dumps(out, indent=2))
    print(f"saved: {p}")
    return 0 if out["caught"] and out["real_report_unchanged"] else 1


if __name__ == "__main__":
    sys.exit(main())
