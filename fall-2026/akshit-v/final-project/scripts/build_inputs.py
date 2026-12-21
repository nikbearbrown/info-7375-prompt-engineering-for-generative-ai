"""Build the development inputs (step 3-4 of the plan). Writes only under out/inputs/ (CONTRACT §6).

    python -B scripts/build_inputs.py [--csv <80 Days CSV>] [--candidates <film run-2-candidates.json>]
                                      [--boards <film boards.resolved.json>]

out/inputs/dev_companies.json   the 123 companies from Assignment 1 (as listed in the film's run-2-candidates.json),
                                with company_name, website and top_job_titles_sponsored from the 80 Days CSV, nothing
                                else (no phone, officers or directors).
out/inputs/known_slugs.json     boards found in earlier work (the film's boards.resolved.json). They are only tried
                                FIRST in stage 1 to save requests. No earlier decision carries over: every board is
                                decided again at G1 (CONTRACT §5).
Each file records the SHA-256 of every source it was built from.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import util  # noqa: E402

HOME = Path.home() / "PromptEngr"
CSV = HOME / "Assignment_1" / "the-reallocation-engine" / "data" / "80-days-to-stay" / "80-days-csv" / "mapped_student_employment_targets_v3.csv"
FILM = HOME / "Assignment_Final Project Film v2" / "board-resolver"
KEEP = ("company_name", "website", "top_job_titles_sponsored")


def load_csv(path) -> dict:
    csv.field_size_limit(10 ** 7)
    with open(path, encoding="utf-8", newline="") as f:
        return {r["company_name"]: {k: (r.get(k) or "").strip() for k in KEEP} for r in csv.DictReader(f)}


def source(path) -> dict:
    return {"file": Path(path).name, "sha256": util.sha256_file(path)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=CSV)
    ap.add_argument("--candidates", type=Path, default=FILM / "inputs" / "run-2-candidates.json")
    ap.add_argument("--boards", type=Path, default=FILM / "runs" / "live-2026-11-23" / "boards.resolved.json")
    a = ap.parse_args(argv)
    out = ROOT / "out"

    rows = load_csv(a.csv)
    names = [c["company_name"]["value"] for c in util.read_json(a.candidates)["candidates"]]
    missing = [n for n in names if n not in rows]
    if missing:
        print(f"not in the 80 Days CSV: {missing}")
        return 1
    dev = [dict(rows[n], set="dev") for n in names]
    util.write_json(out / "inputs" / "dev_companies.json",
                    {"about": "The 123 development companies (Assignment 1, as listed by the film's run-2-candidates.json). "
                              "Only company_name, website and top_job_titles_sponsored are kept from the 80 Days CSV.",
                     "sources": [source(a.csv), source(a.candidates)], "companies": dev}, out)

    known = {}
    for b in util.read_json(a.boards)["boards"]:
        if b.get("company_name") in rows:
            known.setdefault(b["company_name"], []).append({"ats": b["ats"], "slug": b["slug"], "source": "film boards.resolved.json"})
    util.write_json(out / "inputs" / "known_slugs.json",
                    {"about": "Boards found in earlier work, tried first in stage 1 to save requests. No earlier decision "
                              "carries over: every board is decided again at G1 (CONTRACT §5).",
                     "sources": [source(a.boards)], "known": known}, out)
    in_dev = sum(1 for n in names if n in known)
    print(f"dev_companies.json: {len(dev)} companies; known_slugs.json: {sum(map(len, known.values()))} boards "
          f"for {len(known)} companies ({in_dev} of them in the dev set)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
