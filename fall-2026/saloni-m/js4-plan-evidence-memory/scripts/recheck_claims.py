"""Re-run S7 on a run's SAVED Claude replies after a check changed (PLAN.md section 9, C9-C11).

    python3 scripts/recheck_claims.py out/runs/<run>

No network and no Claude call: it re-parses the saved raw replies (leniently, C11), re-reads each
posting from the run's saved raw board response, and re-verifies. The original verified.jsonl is
left as it was; the result goes to <Wx>/verified-recheck.jsonl with the old label beside the new.
Memory is not changed by this script.
"""
import collections
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js4 import checks, claude  # noqa: E402
from js4.boards import _parse  # noqa: E402


def main(run_dir):
    summary = {}
    for w in ("W1", "W2"):
        wd = os.path.join(run_dir, w)
        boards = json.load(open(os.path.join(wd, "boards.json"), encoding="utf-8"))
        posts = {}
        for b in boards:
            if b.get("raw_file"):
                system, board = b["key"].split(":")
                with gzip.open(os.path.join(HERE, b["raw_file"]), "rb") as f:
                    for p in _parse(system, board, f.read())[0]:
                        posts[p["uid"]] = p
        old = {}
        for line in open(os.path.join(wd, "verified.jsonl"), encoding="utf-8"):
            v = json.loads(line)
            old[v["uid"]] = {c["kind"]: c["label"] for c in v["claims"]}
        out, moves = [], collections.Counter()
        for line in open(os.path.join(wd, "claims.jsonl"), encoding="utf-8"):
            c = json.loads(line)
            reparsed = False
            if c.get("unverified"):
                try:
                    parsed = claude.parse_json_reply(c["raw"], lenient=True)
                    c["claims"], reparsed = parsed.get("claims", []), parsed["_trailing_chars_ignored"]
                except ValueError:
                    pass
            rows = []
            for r in checks.verify(c, posts[c["uid"]]):
                before = old.get(c["uid"], {}).get(r["kind"], "unverified (reply did not parse)")
                rows.append(dict(r, label_before=before))
                moves[f"{before} -> {r['label']}"] += 1
            out.append({"uid": c["uid"], "started_utc": c["started_utc"], "reparsed_trailing_chars": reparsed,
                        "claims": rows})
        with open(os.path.join(wd, "verified-recheck.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
        summary[w] = dict(moves)
    print(json.dumps(summary, indent=1))
    with open(os.path.join(run_dir, "recheck_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
