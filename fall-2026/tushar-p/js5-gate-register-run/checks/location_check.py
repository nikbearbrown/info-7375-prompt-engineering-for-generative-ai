"""Compare G3's location verdict with structured location fields (PLAN.md v0.2 section 7, row 5).

    .venv/bin/python checks/location_check.py --listing RAW --provider greenhouse|ashby \
        --board greenhouse/stripe --g3 results.jsonl

--g3 is the filter's results.jsonl (G3 reads location text: Stripe `location.name`, Ashby
`location` + `secondaryLocations`). This checker does NOT reuse G3's text matcher; it reads
separately supplied structured fields from the same saved posting:

Stripe: does `offices[].name` contain exactly "US"?
  G3 pass + US office -> agree;  G3 fail + US office -> DISAGREE;
  no US office -> unresolved (absence of "US" does not prove non-US; "US" does not mean remote).
Ashby: `address.postalAddress.addressCountry` (exact string "United States" counts as US).
  US + G3 pass -> agree;  US + G3 fail -> DISAGREE;
  non-US + G3 fail -> agree;  non-US + G3 pass -> disagreement kept as UNRESOLVED-CONFLICT
  (a secondary location may be in the US);  missing country -> unresolved.
  `isRemote` is reported but never establishes US eligibility.
G3 unknown is never counted as agreement or disagreement.

Imports nothing from agent/. Exit 0 if no DISAGREE row, 1 if any, 2 unreadable.
Limit: same provider, not independent provider truth.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

US_COUNTRY = "United States"


def stripe_row(job: dict, g3: str) -> tuple[str, str]:
    offices = job.get("offices")
    if not isinstance(offices, list):
        return "unresolved", "offices missing"
    names = [o.get("name") for o in offices if isinstance(o, dict)]
    if "US" in names:
        if g3 == "pass":
            return "agree", "office US"
        if g3 == "fail":
            return "DISAGREE", f"office US but G3 fail; offices {names}"
        return "g3-unknown", "office US; G3 unknown"
    return "unresolved", f"no office named US ({names}); absence does not prove non-US"


def ashby_row(job: dict, g3: str) -> tuple[str, str]:
    address = job.get("address")
    postal = address.get("postalAddress") if isinstance(address, dict) else None
    country = postal.get("addressCountry") if isinstance(postal, dict) else None
    remote = f"isRemote={job.get('isRemote')!r}"
    if not isinstance(country, str) or not country:
        return "unresolved", f"addressCountry missing; {remote}"
    if g3 == "unknown":
        return "g3-unknown", f"addressCountry {country!r}; {remote}"
    if country == US_COUNTRY:
        return ("agree", f"addressCountry US; {remote}") if g3 == "pass" else \
            ("DISAGREE", f"addressCountry US but G3 fail; {remote}")
    if g3 == "fail":
        return "agree", f"addressCountry {country!r}; {remote}"
    return "UNRESOLVED-CONFLICT", f"G3 pass but addressCountry {country!r}; {remote}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--listing", type=Path, required=True)
    ap.add_argument("--provider", choices=("greenhouse", "ashby"), required=True)
    ap.add_argument("--board", required=True)
    ap.add_argument("--g3", type=Path, required=True)
    ap.add_argument("--show", type=int, default=15, help="detail rows to print per outcome")
    args = ap.parse_args(argv)
    try:
        jobs = {j["id"]: j for j in json.loads(args.listing.read_bytes())["jobs"]}
        g3 = {}
        for line in args.g3.read_text().splitlines():
            r = json.loads(line)
            if r["board"] == args.board:
                g3[r["id"]] = r["gates"]["G3"]["result"]
    except (OSError, ValueError, KeyError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    rows = []
    for pid, job in jobs.items():
        verdict = g3.get(pid)
        if verdict is None:
            rows.append((pid, None, "no-g3", "no G3 result for this posting"))
            continue
        outcome, why = (stripe_row if args.provider == "greenhouse" else ashby_row)(job, verdict)
        rows.append((pid, verdict, outcome, why))
    counts = Counter(r[2] for r in rows)
    print(f"board {args.board}: {len(rows)} postings; G3 results {dict(Counter(r[1] for r in rows))}")
    print(f"outcomes: {dict(sorted(counts.items()))}")
    covered = sum(counts[k] for k in ("agree", "DISAGREE", "UNRESOLVED-CONFLICT"))
    print(f"coverage: structured field decided agreement/disagreement for {covered} of {len(rows)}")
    for outcome in ("DISAGREE", "UNRESOLVED-CONFLICT", "g3-unknown", "unresolved", "no-g3"):
        shown = [r for r in rows if r[2] == outcome][:args.show]
        for pid, verdict, _, why in shown:
            print(f"  {outcome:<20} {pid}  G3={verdict}  {why}")
    print("RESULT:", "DISAGREEMENTS FOUND" if counts["DISAGREE"] else "no direct disagreement")
    return 1 if counts["DISAGREE"] else 0


if __name__ == "__main__":
    sys.exit(main())
