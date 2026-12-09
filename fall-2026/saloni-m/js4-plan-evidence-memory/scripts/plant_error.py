"""PLANTED errors, to show the checks catch them (EVIDENCE.md). Nothing here is a real agent output.

    python3 scripts/plant_error.py out/runs/<run>

1. Report: copies the run's real report_numbers.json, changes ONE number to 99, and runs the trace
   check on the copy (the "42 in the trace, 99 in the claim" case).
2. Claim: takes a real Claude pay claim that the checker labelled supported, changes its first
   dollar amount to $99,000, and re-runs the pay check against the posting.
Writes out/planted/<run>-planted.json. The run's own files are not changed.
"""
import copy
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js4 import checks, trace_check  # noqa: E402
from js4.boards import _parse  # noqa: E402

METRIC = "W2.kept"


def main(run_dir):
    nums = json.load(open(os.path.join(run_dir, "report_numbers.json"), encoding="utf-8"))
    planted = copy.deepcopy(nums)
    row = next(n for n in planted if n["metric"] == METRIC)
    true_value = row["value"]
    row.update(value=99, sentence=f"{METRIC} = 99", PLANTED=f"was {true_value} in the real report")
    report = trace_check.check(planted, trace_check.recompute(run_dir))
    caught = [r for r in report["rows"] if r["result"] != "ok"]

    claim_case = None
    for w in ("W1", "W2"):
        wd = os.path.join(run_dir, w)
        path = os.path.join(wd, "verified-recheck.jsonl")
        if not os.path.exists(path):
            path = os.path.join(wd, "verified.jsonl")
        posts = {}
        for b in json.load(open(os.path.join(wd, "boards.json"), encoding="utf-8")):
            if b.get("raw_file"):
                s, bd = b["key"].split(":")
                with gzip.open(os.path.join(HERE, b["raw_file"]), "rb") as f:
                    posts.update({p["uid"]: p for p in _parse(s, bd, f.read())[0]})
        for line in open(path, encoding="utf-8"):
            v = json.loads(line)
            for c in v["claims"]:
                if c["kind"] == "pay" and c["label"] == "supported" and "$" in str(c["value"]) and not claim_case:
                    bad = re.sub(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[kK]?", "$99,000", str(c["value"]), count=1)
                    label, check, why = checks.check_claim(dict(c, value=bad), posts[v["uid"]])
                    claim_case = {"uid": v["uid"], "real_claim": c["value"], "real_label": c["label"],
                                  "PLANTED_claim": bad, "label": label, "check": check, "why": why}
    out = {"PLANTED": "every value marked PLANTED was changed by this script; nothing here is agent output",
           "run": os.path.basename(run_dir),
           "report_case": {"metric": METRIC, "trace_value": true_value, "PLANTED_value": 99,
                           "trace_check": {k: report[k] for k in ("checked", "ok", "mismatch", "unverifiable")},
                           "caught_rows": caught},
           "claim_case": claim_case}
    dest = os.path.join(HERE, "out", "planted", f"{os.path.basename(run_dir)}-planted.json")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
