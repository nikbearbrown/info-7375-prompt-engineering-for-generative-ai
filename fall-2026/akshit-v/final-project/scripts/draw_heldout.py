"""Draw the held-out set (CONTRACT §9), before the live run and before any rule is tuned. Writes only under out/inputs/.

    python -B scripts/draw_heldout.py [--csv <80 Days CSV>]

Pool:   every company in the 80 Days CSV, minus the 123 development companies (also minus any whose cleaned legal
        name equals a development company's, so the same employer can't be in both sets).
Filter: top_job_titles_sponsored passes the §3.1 title rule; website isn't empty; the company has at least one H-1B
        filing, Certified or Certified - Withdrawn, in the FY2026 Q4 file (decided 2026-07-01 to 2026-09-30).
Dedupe: one row per employer (rows whose cleaned legal names are equal), keeping the first by company_name.
Draw:   30 companies, random.Random(7375).sample over the filtered pool sorted by company_name.

Writes out/inputs/heldout_companies.json (the list, with the counts at each step and the SHA-256 of every source)
and out/inputs/run_companies.json (held-out first, then the 123, so stage 1 reaches the held-out set first:
premortem row 12). Prints the list's SHA-256. I copy the list into eval/ and commit it before the live run.
"""
import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import lca, names, rules, util  # noqa: E402
from scripts.build_inputs import CSV, load_csv, source  # noqa: E402

SEED, SIZE = 7375, 30
FY2026_Q4 = ("2026-07-01", "2026-09-30")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=CSV)
    a = ap.parse_args(argv)
    out = ROOT / "out"
    extract = out / "extract" / "lca_extract.csv"
    dev_path = out / "inputs" / "dev_companies.json"
    if not extract.exists() or not dev_path.exists():
        print("run `python -m sponsorscout extract-lca` and `python -B scripts/build_inputs.py` first")
        return 2

    rows = load_csv(a.csv)
    dev = util.read_json(dev_path)["companies"]
    dev_names = {c["company_name"] for c in dev}
    dev_keys = {names.norm_name(n) for n in dev_names}
    idx = lca.index_by_name(lca.load_rows(extract))

    def q4_filing(name):
        return any(r["VISA_CLASS"] == lca.R_VISA and r["CASE_STATUS"] in lca.R_STATUSES
                   and FY2026_Q4[0] <= r["DECISION_DATE"] <= FY2026_Q4[1] for r in lca.rows_for(name, idx))

    counts = {"csv_rows": len(rows)}
    pool = [r for n, r in rows.items() if n not in dev_names and names.norm_name(n) not in dev_keys]
    counts["pool_minus_dev"] = len(pool)
    pool = [r for r in pool if rules.h_entry(r["top_job_titles_sponsored"])]
    counts["title_rule_passes"] = len(pool)
    pool = [r for r in pool if r["website"]]
    counts["website_not_empty"] = len(pool)
    pool = sorted((r for r in pool if q4_filing(r["company_name"])), key=lambda r: r["company_name"])
    counts["fy2026_q4_h1b_filing"] = len(pool)
    # One employer, one entry: rows whose cleaned legal names are equal match the same filings and the same boards
    # (first draw, 2026-12-19: PELOTON INTERACTIVE INC and PELOTON INTERACTIVE LLC). Keep the first by name.
    seen, unique, dropped = set(), [], []
    for r in pool:
        k = names.norm_name(r["company_name"])
        (dropped if k in seen else unique).append(r)
        seen.add(k)
    pool = unique
    counts["one_row_per_employer"] = len(pool)
    if len(pool) < SIZE:
        print(f"only {len(pool)} companies pass the filter; need {SIZE}")
        return 1
    drawn = [dict(r, set="heldout") for r in random.Random(SEED).sample(pool, SIZE)]

    doc = {"about": "CONTRACT §9 held-out set, drawn before the live run and before any rule is tuned.",
           "seed": SEED, "size": SIZE, "counts": counts,
           "dropped_as_same_employer": [r["company_name"] for r in dropped],
           "sources": [source(a.csv), {"file": "lca_extract.csv", "sha256": util.sha256_file(extract)},
                       {"file": "dev_companies.json", "sha256": util.sha256_file(dev_path)}],
           "companies": drawn}
    util.write_json(out / "inputs" / "heldout_companies.json", doc, out)
    util.write_json(out / "inputs" / "run_companies.json",
                    {"about": "Held-out first, then the development set (premortem row 12).",
                     "companies": drawn + dev}, out)
    sha = util.sha256_file(out / "inputs" / "heldout_companies.json")
    for k, v in counts.items():
        print(f"{k:24} {v}")
    for c in drawn:
        print(f"  {c['company_name']}")
    print(f"heldout_companies.json SHA-256 {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
