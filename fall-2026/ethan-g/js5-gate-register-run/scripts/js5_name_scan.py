"""JS5 (REGISTER.md section 4): find postings whose text names a person as the one the role reports to. Stores posting IDs and counts
only, never the names (REGISTER.md: the register does not copy third parties' names). Two phrasings: "report(s/ing) (directly) to
<First Last>" and "report(s/ing) into <First Last>". Other phrasings are not searched, so the counts are a lower bound.

    /usr/bin/python3 -B scripts/js5_name_scan.py
    /usr/bin/python3 -B scripts/js5_name_scan.py --day 2026-12-12      # one later snapshot, into out/<day>/named_person_scan.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import js4claims  # noqa: E402

PATTERN = re.compile(r"\breport(s|ing)?\s+(directly\s+)?(in)?to\s+[A-Z][a-z]+ [A-Z][a-z]+\b")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", help="scan only this snapshot (default: the three used in REGISTER.md, written to out/2026-12-10/)")
    a = ap.parse_args()
    days = (a.day,) if a.day else ("2026-11-25", "2026-12-06", "2026-12-10")
    out = ROOT / "out" / (a.day or "2026-12-10") / "named_person_scan.json"
    if out.exists():
        sys.exit(f"refused: {out} exists")
    res = {"what": __doc__.strip().splitlines()[0], "pattern": PATTERN.pattern,
           "note": "posting IDs only; names are never stored; a lower bound (other phrasings are not searched)", "snapshots": {}}
    for day in days:
        ids = []
        for board, info in js4claims._raw_boards(ROOT / "snapshot" / day).items():
            for pid, j in info["jobs"].items():
                if PATTERN.search(js4claims.filter_text(info["provider"], j)):
                    ids.append(f"{info['provider']}:{board}:{pid}")
        res["snapshots"][day] = {"count": len(ids), "postings": sorted(ids)}
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({d: v["count"] for d, v in res["snapshots"].items()}),
          len({p for v in res["snapshots"].values() for p in v["postings"]}), "distinct postings")


if __name__ == "__main__":
    main()
