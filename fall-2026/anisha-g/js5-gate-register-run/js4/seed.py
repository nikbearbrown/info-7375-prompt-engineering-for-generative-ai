"""Day 1: seed memory version 1 from my JS3 saved collection (2026-11-25 14:11 ET, a real earlier response, not re-fetched).
Every posting is labelled source.kind = 'seeded-from-js3-collection'.   Run:  python3 -m js4.seed"""
import gzip, json, sys
from pathlib import Path
from js4.memory import Store
from js4.merge import merge
from js4.policy import Policy

ROOT = Path(__file__).resolve().parent.parent
J3 = ROOT.parent / "js3-filter-tool-score"


def main():
    summ = json.loads((J3 / "data/collection_summary.json").read_text())
    at = summ["collected_at"][:-2] + ":" + summ["collected_at"][-2:]          # -0500 -> -05:00
    obs = []
    with gzip.open(J3 / "data/corpus.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line); board = ":".join(p["id"].split(":")[:2]); b = summ["boards"][board]
            obs.append({"id": p["id"], "status": "live", "at": at, "title": p["title"], "board": board,
                        "source": {"kind": "seeded-from-js3-collection", "at": at, "file": "../js3-filter-tool-score/data/corpus.jsonl.gz",
                                   "board_list_url": b["url"], "response_sha256": b["sha256"]}})
    st = Store(Policy(ROOT).check_write(ROOT / "state/seen.json"))
    snap = st.read()
    if snap.version != 0: print(f"memory already at version {snap.version}; not re-seeding"); return 1
    v = st.write(merge({}, obs), expected_version=0, writer="seed (JS3 collection 2026-11-25)")
    print(f"seeded state/seen.json version {v}: {len(obs)} postings from {len(summ['boards'])} boards, collected {at}")
    return 0


if __name__ == "__main__": sys.exit(main())
