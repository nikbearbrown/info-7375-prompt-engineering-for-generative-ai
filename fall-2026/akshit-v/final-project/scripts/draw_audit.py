"""CONTRACT §9, unresolved audit sample: what does SponsorScout miss?

    python -B scripts/draw_audit.py --run live-3

Pool:   the development companies (of the 123) still without an approved board after the run's G1, including after
        the alias step.
Sample: 20 at random with seed 7375 over the pool sorted by name, or all of them if fewer than 20 remain.
Writes out/inputs/audit_companies.json (with its SHA-256 printed; I copy it into eval/ and commit it BEFORE I start
checking) and out/labeling/audit.csv, where I record for each company whether I found a Greenhouse, Lever or Ashby
board SponsorScout missed, with the URL as evidence.
"""
import argparse
import csv
import io
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import gates, util  # noqa: E402
from sponsorscout.run import Run  # noqa: E402

SEED, SIZE = 7375, 20


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    out = ROOT / "out"
    run = Run(out / "runs" / a.run, out, util.Clock())
    proposals = run.read_json("proposals.json")["proposals"]
    decisions = gates.valid_decisions(run, proposals)
    dev = [c for c in run.read_json("companies.json")["companies"] if c.get("set") != "heldout"]
    approved = {p["company"] for p in proposals if decisions[gates.board_key(p)]["decision"] == "approve"}
    pool = sorted((c for c in dev if c["company_name"] not in approved), key=lambda c: c["company_name"])
    sample = pool if len(pool) <= SIZE else random.Random(SEED).sample(pool, SIZE)
    doc = {"about": "CONTRACT §9 unresolved audit sample", "run_id": a.run, "seed": SEED, "pool_size": len(pool),
           "sample_size": len(sample), "companies": [c["company_name"] for c in sample]}
    util.write_json(out / "inputs" / "audit_companies.json", doc, out)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["company", "website", "board_missed", "board_url", "notes"], lineterminator="\n")
    w.writeheader()
    for c in sample:
        w.writerow({"company": c["company_name"], "website": c.get("website", ""), "board_missed": "", "board_url": "",
                    "notes": ""})
    util.write_bytes(out / "labeling" / "audit.csv", ("\ufeff" + buf.getvalue()).encode("utf-8"), out)
    print(f"pool {len(pool)} unresolved development companies; sample {len(sample)} (seed {SEED})")
    for n in doc["companies"]:
        print(f"  {n}")
    print(f"audit_companies.json SHA-256 {util.sha256_file(out / 'inputs' / 'audit_companies.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
