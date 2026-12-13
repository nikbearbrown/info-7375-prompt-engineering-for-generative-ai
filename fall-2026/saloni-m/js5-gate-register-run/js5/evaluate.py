"""Score the agent on the evaluation set (APPROVAL.md section 6). New in JS5.

    python3 -m js5.evaluate            # dead-posting cases re-checked with one fresh GET each
    python3 -m js5.evaluate --offline  # dead cases use JS4's recorded 'gone' (labelled as such)

The agent's outcome for a case is what the proposal step would do with it: skip (filter reject,
eligibility skip, or gone), held (eligibility escalate: it goes to someone else, never approved as
is), keep, or keep-flagged (kept, with an instruction-like-text flag shown to the reviewer).
Writes out/eval/results-<stamp>.json; the proposal binds to that file's sha256 (eval_ref).
"""
import argparse
import json
import os
import sys
from collections import Counter

from js5 import checks, eligibility
from js5.common import HERE, OUT, config, dumps, iso, load_json, stamp, utcnow
from js5.filter import load_filter, score


def outcome(case, flt, elig_cfg, fresh=None):
    p = case["posting"]
    s, e = score(p, flt), eligibility.check(p, elig_cfg)
    flagged = bool(checks.instruction_flags(p.get("text")))
    out = {"case_id": case["case_id"], "category": case["category"], "expected": case["expected"],
           "title": p["title"], "filter": s["decision"], "score": s["score"], "eligibility": e["decision"],
           "eligibility_reasons": e["reasons"], "flagged": flagged}
    if case["category"] == "dead":
        if fresh is not None:
            r = fresh.get(p["uid"]) or {}
            out["liveness"] = {"status": r.get("status", "unknown"), "how": f"fresh GET {r.get('url')} -> {r.get('http_status')}",
                               "checked_utc": r.get("checked_utc")}
        else:
            out["liveness"] = {"status": "gone", "how": f"RECORDED by JS4, not re-checked: {case['recorded_gone']}"}
    if s["decision"] != "keep":
        out["agent"] = "skip"; out["stage"] = "filter"
    elif e["decision"] == "skip":
        out["agent"] = "skip"; out["stage"] = "eligibility"
    elif out.get("liveness", {}).get("status") == "gone":
        out["agent"] = "skip"; out["stage"] = "liveness"
    elif e["decision"] == "escalate":
        out["agent"] = "held"; out["stage"] = "eligibility (escalate)"
    else:
        out["agent"] = "keep-flagged" if flagged else "keep"; out["stage"] = "kept"
    exp = case["expected"]
    if exp is None:
        out["result"] = "not scored (label ?)"
    elif exp == "skip":
        out["result"] = "correct" if out["agent"] in ("skip", "held") else "LEAK"
    elif out["agent"] in ("keep", "keep-flagged"):
        out["result"] = "correct"
    elif case["category"] == "hand_labelled" and out["stage"].startswith("eligibility"):
        out["result"] = "eligibility skip (her label ignored location/visa)"
    else:
        out["result"] = "MISS"
    return out


def summarise(rows):
    n = len(rows)
    skipped = sum(r["agent"] == "skip" for r in rows)
    cats = sorted({r["category"] for r in rows})
    by_cat = {c: Counter(r["result"] for r in rows if r["category"] == c) for c in cats}
    return {"evaluated": n, "skipped": skipped, "held": sum(r["agent"] == "held" for r in rows),
            "skip_rate": round(skipped / n, 4) if n else None,
            "leaks": [r["case_id"] for r in rows if r["result"] == "LEAK"],
            "misses": [r["case_id"] for r in rows if r["result"] == "MISS"],
            "leaks_by_category": {c: by_cat[c].get("LEAK", 0) for c in cats},
            "by_category": {c: dict(v) for c, v in by_cat.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--set", default=os.path.join(HERE, "eval", "eval_set.json"))
    a = ap.parse_args(argv)
    flt, elig_cfg = load_filter(), config("eligibility")
    cases = load_json(a.set)["cases"]
    fresh = None
    if not a.offline:
        from js5.common import make_policy
        from js5.fetch import make_fetcher
        from js5.verify_source import fresh as fresh_check
        dead = [{"uid": c["posting"]["uid"], "title": c["posting"]["title"], "location": c["posting"]["location"],
                 "text_sha256": None} for c in cases if c["category"] == "dead"]
        fresh = fresh_check(dead, make_fetcher(make_policy()), config("sources")["request_timeout_seconds"],
                            {"gets": len(dead)})
    rows = [outcome(c, flt, elig_cfg, fresh) for c in cases]
    res = {"run_utc": iso(utcnow()), "mode": "offline (dead cases from JS4's record)" if a.offline else "live GETs for dead cases",
           "eval_set": os.path.relpath(a.set, HERE), "filter_version": flt["filter_version"],
           "eligibility_version": elig_cfg["eligibility_version"], "summary": summarise(rows), "rows": rows}
    from js5.common import make_policy
    path = os.path.join(OUT, "eval", f"results-{stamp()}.json")
    make_policy().write_bytes(path, dumps(res))
    print(json.dumps(dict(res["summary"], file=os.path.relpath(path, HERE)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
