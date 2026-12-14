"""The INDEPENDENT check (APPROVAL.md §8). Shares no code with js5/, js3/ or js4/: no parser, no fingerprint.

For each reviewed item in a proposal, it opens the RAW board body saved when the proposal was made and the RAW body
seen later, finds the job by id with plain json, and compares the raw text fields directly. It reports which postings
changed and the words added or removed. If the gate and this script disagree, one of them is wrong.

    python3 tools/rehash.py --proposal runs/<run>/proposal.json --before runs/<run>/raw --after <later raw dir>
"""

import argparse
import difflib
import gzip
import json
import re
import sys
from pathlib import Path

FIELDS = {"greenhouse": ("title", "content", "location"), "ashby": ("title", "descriptionHtml", "location",
                                                                   "secondaryLocations", "employmentType")}


def body(folder, system, board):
    folder = Path(folder)
    gz = folder / f"{system}-{board}.json.gz"
    return json.loads(gzip.open(gz).read() if gz.exists() else (folder / f"{system}-{board}.json").read_bytes())


def words(v):
    return re.sub(r"<[^>]+>", " ", json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v).split()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    a = ap.parse_args(argv)
    prop = json.loads(Path(a.proposal).read_text())
    report, changed = [], 0
    for it in prop["items"]:
        system, board = it["board"].split(":")
        pick = lambda folder: next((j for j in body(folder, system, board)["jobs"] if str(j.get("id")) == str(it["id"])), None)  # noqa
        b, n = pick(a.before), pick(a.after)
        row = {"board": it["board"], "id": it["id"], "title": it["title"]}
        if n is None:
            row["result"] = "NOT IN LIST NOW"
            changed += 1
        else:
            diffs = {}
            for f in FIELDS[system]:
                if b.get(f) != n.get(f):
                    d = [x for x in difflib.ndiff(words(b.get(f)), words(n.get(f))) if x[:1] in "+-"]
                    diffs[f] = {"added": " ".join(x[2:] for x in d if x[0] == "+")[:300],
                                "removed": " ".join(x[2:] for x in d if x[0] == "-")[:300]}
            row["result"] = "CHANGED" if diffs else "same"
            if diffs:
                row["diffs"] = diffs
                changed += 1
        report.append(row)
    for r in report:
        print(f"{r['result']:<15} {r['board']}|{r['id']}  {r['title']}")
        for f, d in r.get("diffs", {}).items():
            print(f"    {f}: added: {d['added']!r}  removed: {d['removed']!r}")
    print(f"\n{changed} of {len(report)} reviewed postings differ between --before and --after")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
