"""Search the slim FY2026 LCA file by employer name, for hand labelling.

Rules:

1. Read ~/INFO7375/data/final-project/slim/lca_fy2026_slim.csv (built by
   build_slim.py). Read-only: this script writes nothing.
2. A row matches when the search term, ignoring case, is a substring of
   EMPLOYER_NAME or TRADE_NAME_DBA. A blank term is refused.
3. For each distinct EMPLOYER_NAME that matched, print its TRADE_NAME_DBA
   values, its EMPLOYER_CITY/EMPLOYER_STATE pairs, and the number of
   filings per CASE_STATUS.
4. Case numbers are printed only when --cases or --details is passed.
5. --employer "EXACT NAME" keeps only rows whose EMPLOYER_NAME equals that
   name after trimming, ignoring case. It can replace the search term or be
   combined with it.
6. --details prints, under each employer, its filings newest first by
   DECISION_DATE (blank dates last, ties by CASE_NUMBER): CASE_NUMBER,
   CASE_STATUS, DECISION_DATE, VISA_CLASS, JOB_TITLE, SOC_CODE, SOC_TITLE.
   --limit N (default 20) caps the filings shown per employer and prints
   how many were not shown.

Standard library only; no network access.
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

DETAIL_FIELDS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "DECISION_DATE",
    "VISA_CLASS",
    "JOB_TITLE",
    "SOC_CODE",
    "SOC_TITLE",
]
SLIM_FILE = (
    Path.home() / "INFO7375" / "data" / "final-project" / "slim" / "lca_fy2026_slim.csv"
)


def search(path, term, employer=None):
    """Return {employer name: summary dict} for rows matching term/employer."""
    needle = term.casefold() if term else None
    exact = employer.strip().casefold() if employer else None
    found = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            name = row["EMPLOYER_NAME"]
            dba = row["TRADE_NAME_DBA"]
            if exact is not None and name.strip().casefold() != exact:
                continue
            if (
                needle is not None
                and needle not in name.casefold()
                and needle not in dba.casefold()
            ):
                continue
            entry = found.setdefault(
                name,
                {
                    "dba": set(),
                    "places": set(),
                    "status": Counter(),
                    "cases": [],
                    "filings": [],
                },
            )
            if dba.strip():
                entry["dba"].add(dba)
            entry["places"].add((row["EMPLOYER_CITY"], row["EMPLOYER_STATE"]))
            entry["status"][row["CASE_STATUS"]] += 1
            entry["cases"].append((row["CASE_NUMBER"], row["CASE_STATUS"]))
            entry["filings"].append({field: row[field] for field in DETAIL_FIELDS})
    return found


def newest_first(filings):
    """Sort by DECISION_DATE descending, blank dates last, then CASE_NUMBER."""
    dated = [f for f in filings if f["DECISION_DATE"]]
    undated = [f for f in filings if not f["DECISION_DATE"]]
    dated.sort(key=lambda f: f["CASE_NUMBER"])
    dated.sort(key=lambda f: f["DECISION_DATE"], reverse=True)
    undated.sort(key=lambda f: f["CASE_NUMBER"])
    return dated + undated


def report(found, show_cases, details=False, limit=20):
    for name in sorted(found, key=str.casefold):
        entry = found[name]
        print(name)
        print(f"  TRADE_NAME_DBA: {'; '.join(sorted(entry['dba'])) or '(none)'}")
        places = sorted(f"{city}, {state}" for city, state in entry["places"])
        print(f"  EMPLOYER_CITY/STATE: {'; '.join(places)}")
        for status, count in sorted(entry["status"].items()):
            print(f"  {status}: {count}")
        if show_cases:
            for case, status in sorted(entry["cases"]):
                print(f"    {case} {status}")
        if details:
            filings = newest_first(entry["filings"])
            for filing in filings[:limit]:
                print("    " + " | ".join(filing[field] for field in DETAIL_FIELDS))
            hidden = len(filings) - min(limit, len(filings))
            print(f"    {hidden} filings not shown")
    print(f"{len(found)} employer names matched")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "term", nargs="?", help="text to find in EMPLOYER_NAME or TRADE_NAME_DBA"
    )
    parser.add_argument("--cases", action="store_true", help="also print case numbers")
    parser.add_argument("--employer", help="exact EMPLOYER_NAME (trimmed, any case)")
    parser.add_argument(
        "--details", action="store_true", help="print each filing, newest first"
    )
    parser.add_argument(
        "--limit", type=int, default=20, help="filings shown per employer with --details"
    )
    parser.add_argument("--slim", default=str(SLIM_FILE), help="slim CSV path")
    args = parser.parse_args(argv)

    term = args.term.strip() if args.term is not None else None
    employer = args.employer.strip() if args.employer is not None else None
    if args.term is not None and not term:
        parser.error("search term must not be blank")
    if args.employer is not None and not employer:
        parser.error("--employer must not be blank")
    if term is None and employer is None:
        parser.error("give a search term, --employer, or both")
    if args.limit < 0:
        parser.error("--limit must be 0 or more")
    found = search(Path(args.slim), term, employer)
    report(found, args.cases, args.details, args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
