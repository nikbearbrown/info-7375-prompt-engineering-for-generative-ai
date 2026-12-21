"""Turn my filled-in labeling worksheet into heldout_labels.json and its SHA-256 (CONTRACT §8-§9).

    python -B scripts/build_labels.py --run live-3

Reads out/labeling/postings.csv and companies.csv, refuses to build unless every row is filled in correctly, and
writes out/labeling/heldout_labels.json and heldout_labels.sha256. I then copy both into eval/ and commit them
BEFORE stage 3 runs; stage 3 on the held-out set stops with labels-missing otherwise.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import util  # noqa: E402

VERDICTS = {"APPLY-TAILOR", "SKIP", "NETWORK", "MANUAL-CHECK"}


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    out = ROOT / "out"
    d = out / "labeling"
    posts, comps = read(d / "postings.csv"), read(d / "companies.csv")
    problems, labels = [], {}
    for i, r in enumerate(posts, 2):
        p1, p2 = r["pass1"].lower(), r["pass2"].lower()
        if p1 not in ("no", "check"):
            problems.append(f"postings.csv line {i}: pass1 must be no or check ({r['title']})")
        elif p1 == "check" and p2 not in ("yes", "no"):
            problems.append(f"postings.csv line {i}: a check row needs pass2 yes or no ({r['title']})")
        elif p1 == "check" and p2 == "no" and not r["reason"]:
            problems.append(f"postings.csv line {i}: a pass2 no needs a reason ({r['title']})")
        else:
            labels[r["posting_id"]] = {"company": r["company"], "title": r["title"], "qualifies": p2 == "yes",
                                       "pass1": p1, "pass2": p2 or None, "reason": r["reason"] or None}
    company_labels = {}
    for i, r in enumerate(comps, 2):
        v = r["verdict"].upper()
        if v not in VERDICTS:
            problems.append(f"companies.csv line {i}: verdict must be one of {sorted(VERDICTS)} ({r['company']})")
        else:
            company_labels[r["company"]] = {"verdict": v, "reason": r["reason"] or None}
    if problems:
        print(f"{len(problems)} row(s) to fix:")
        for p in problems[:40]:
            print("  " + p)
        return 1
    doc = {"run_id": a.run, "labeled_by": "Akshit Verma", "built_at": util.iso(util.Clock().now()),
           "worksheet_sha256": {"postings.csv": util.sha256_file(d / "postings.csv"),
                                "companies.csv": util.sha256_file(d / "companies.csv")},
           "postings": labels, "companies": company_labels}
    util.write_json(d / "heldout_labels.json", doc, out)
    sha = util.sha256_file(d / "heldout_labels.json")
    util.write_bytes(d / "heldout_labels.sha256", (sha + "\n").encode(), out)
    yes = sum(v["qualifies"] for v in labels.values())
    print(f"{len(labels)} postings labeled ({yes} qualify), {len(company_labels)} company verdicts")
    print(f"heldout_labels.json SHA-256 {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
