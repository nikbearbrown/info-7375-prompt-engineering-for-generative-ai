"""Offline: re-label Day 1's saved work_auth claims with the CURRENT (v1.2) rule, and compare with what Day 1 said
(v1.1). Reads saved bodies only; changes no memory, notes or report. C-QUOTE is re-run on each new quote.

    python3 tools/recheck_sponsorship.py --run runs/runs/<run_id>
"""
import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import checks, claims as C  # noqa: E402
from js4.text import plain_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    run_dir = Path(ap.parse_args().run)
    old = [json.loads(l) for l in gzip.open(run_dir / "claims.jsonl.gz")]
    old = [c for c in old if c["claim"] == "work_auth"]
    raws = {}
    changes, moves, quote_checks = [], Counter(), Counter()
    for c in old:
        system = c["board"].split(":")[0]
        if c["source"]["raw"] not in raws:
            raws[c["source"]["raw"]] = checks.raw_index((ROOT.parent / c["source"]["raw"]).read_bytes())
        job = raws[c["source"]["raw"]][c["id"]]
        label, q = C.sponsorship(checks.raw_text(job, system))
        if label != c["value"]:
            moves[(c["board"], c["value"], label)] += 1
            v = checks.c_quote(dict(c, value=label, quote=q), raws[c["source"]["raw"]], system)
            quote_checks[v["verdict"]] += 1
            changes.append({"board": c["board"], "id": c["id"], "title": c["title"], "v1.1": c["value"],
                            "v1.2": label, "quote": q, "C-QUOTE": v["verdict"]})
    out = {"run_id": run_dir.name, "note": "offline recheck under PLAN v1.2 A2; Day 1 itself ran under v1.1",
           "work_auth_claims": len(old), "changed": len(changes),
           "moves": [{"board": b, "from": f, "to": t, "n": n} for (b, f, t), n in sorted(moves.items())],
           "C-QUOTE_on_new_quotes": dict(quote_checks), "examples": changes[:12]}
    (run_dir / "RECHECK-v1.2-sponsorship.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({k: out[k] for k in ("work_auth_claims", "changed", "moves", "C-QUOTE_on_new_quotes")}, indent=1))


if __name__ == "__main__":
    main()
