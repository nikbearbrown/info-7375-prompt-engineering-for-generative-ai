"""Phase 1 (JS5): print the facts behind the evaluation-set candidates Deepak chose (DECISIONS item 22)
from committed files only: title, location, URL, filter v1 decision and reasons, and the exact quote
that puts each item in its category. Run: python3 scripts/evalset_candidates.py"""
import json
import re
import sys

sys.path.insert(0, ".")
from jobwatch import filter as F  # noqa: E402

DAY1, DAY2 = "data/postings-20261125T200226Z.jsonl", "data/postings-20261206T190004Z.jsonl"
CANDIDATES = [
    ("dead", "greenhouse:stripe:5601879", DAY1, None),
    ("dead", "lever:palantir:12d13a31-5764-4678-8835-809f0deae49b", DAY1, None),
    ("location", "greenhouse:stripe:8144196", DAY2, None),
    ("location", "lever:palantir:ff1029bd-bb6d-4d78-a03e-5f9744d0b798", DAY2, None),
    ("authorization", "lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278", DAY2, r"Active US Security clearance[^\n.]*"),
    ("authorization", "ashby:notion:00f42dd8-c3b3-45cf-829e-550b675b3dd8", DAY2, r"This position requires authorization to work in the United States without employer sponsorship now or in the future"),
    ("keyword-only", "greenhouse:stripe:8346831", DAY2, r"Use AI tools \(code assistants, LLM-based agents\)[^.\n]*"),
]


def load(path):
    return {d["key"]: d for d in map(json.loads, open(path, encoding="utf-8"))}


def main():
    data = {DAY1: load(DAY1), DAY2: load(DAY2)}
    liveness = json.load(open("runs/20261206T190004Z/js4/liveness.json", encoding="utf-8"))
    rows = liveness.get("results", liveness) if isinstance(liveness, dict) else liveness
    live = {r["key"]: r for r in rows}
    for cat, key, src, rx in CANDIDATES:
        d = data[src][key]
        o = F.evaluate(d)
        print(f"[{cat}] {key}")
        print(f"  source: {src}")
        print(f"  title: {d['title']!r}  location: {d['location']!r}  url: {d['url']}")
        print(f"  filter v1: {o['decision']} score={o['score']} reasons={o['reasons']}")
        if key in live:
            r = live[key]
            print(f"  JS4 day-2 liveness: {r['label']} http_status={r.get('http_status')} url={r.get('url')}")
        print(f"  in day-2 dataset: {key in data[DAY2]}")
        if rx:
            m = re.search(rx, d["text"])
            print(f"  quote: {m.group(0)!r}" if m else "  quote: NOT FOUND")
        print()


if __name__ == "__main__":
    main()
