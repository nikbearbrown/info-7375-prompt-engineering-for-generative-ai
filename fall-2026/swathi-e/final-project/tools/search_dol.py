"""Search the slim FY2026 LCA file by employer name, for hand labelling.

Rules:

1. Read ~/INFO7375/data/final-project/slim/lca_fy2026_slim.csv (built by
   build_slim.py). Read-only: this script writes nothing.
2. A row matches when the search term, ignoring case, is a substring of
   EMPLOYER_NAME or TRADE_NAME_DBA. A blank term is refused.
3. For each distinct EMPLOYER_NAME that matched, print its TRADE_NAME_DBA
   values, its EMPLOYER_CITY/EMPLOYER_STATE pairs, and the number of
   filings per CASE_STATUS.
4. Case numbers are printed only when --cases is passed.

Standard library only; no network access.
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

SLIM_FILE = (
    Path.home() / "INFO7375" / "data" / "final-project" / "slim" / "lca_fy2026_slim.csv"
)


def search(path, term):
    """Return {employer name: summary dict} for rows matching term."""
    needle = term.casefold()
    found = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            name = row["EMPLOYER_NAME"]
            dba = row["TRADE_NAME_DBA"]
            if needle not in name.casefold() and needle not in dba.casefold():
                continue
            entry = found.setdefault(
                name,
                {"dba": set(), "places": set(), "status": Counter(), "cases": []},
            )
            if dba.strip():
                entry["dba"].add(dba)
            entry["places"].add((row["EMPLOYER_CITY"], row["EMPLOYER_STATE"]))
            entry["status"][row["CASE_STATUS"]] += 1
            entry["cases"].append((row["CASE_NUMBER"], row["CASE_STATUS"]))
    return found


def report(found, show_cases):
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
    print(f"{len(found)} employer names matched")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("term", help="text to find in EMPLOYER_NAME or TRADE_NAME_DBA")
    parser.add_argument("--cases", action="store_true", help="also print case numbers")
    parser.add_argument("--slim", default=str(SLIM_FILE), help="slim CSV path")
    args = parser.parse_args(argv)

    if not args.term.strip():
        parser.error("search term must not be blank")
    report(search(Path(args.slim), args.term.strip()), args.cases)
    return 0


if __name__ == "__main__":
    sys.exit(main())
