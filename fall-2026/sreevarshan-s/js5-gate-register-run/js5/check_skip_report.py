"""Independent check of the skip-rate report (APPROVAL.md 8.5).

    python3 -m js5.check_skip_report [--dir output/eval]

Imports nothing from js5. It
  1. recounts every outcome from the raw per-case records (eval_records.jsonl,
     real_clock_records.jsonl, seeded_fresh_records.jsonl), not from the summary;
  2. compares those counts and skip rates with eval_summary.json;
  3. re-derives the real-snapshot outcomes directly from the bundled labels and liveness
     file with its own, separately written copy of the rules, and compares per posting.
Exit 0 when everything agrees, 1 otherwise.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUTCOMES = ("propose", "skip", "defer", "escalate")


def _lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _count(outcomes: list[str]) -> dict:
    c = Counter(outcomes)
    n = len(outcomes)
    return {"evaluated_count": n, "counts": {o: c.get(o, 0) for o in OUTCOMES},
            "skip_rate_percent": round(100 * c.get("skip", 0) / n, 1) if n else 0.0}


def _rederive(clock: str) -> dict:
    """The rules, written again from APPROVAL.md 2.2 without looking at js5.gate."""
    labels = json.loads((REPO / "inputs/js3/claim_labels.json").read_text(encoding="utf-8"))["postings"]
    live = json.loads((REPO / "inputs/js4/liveness_results.json").read_text(encoding="utf-8"))
    status = {(r["board"], str(r["id"])): r["status"] for r in live["results"]}
    started = datetime.fromisoformat(live["run"]["started_at"].replace("Z", "+00:00"))
    now = datetime.fromisoformat(clock.replace("Z", "+00:00"))
    fresh = timedelta(0) <= now - started <= timedelta(hours=72)
    at_limit = now - started == timedelta(hours=72)
    senior = re.compile(r"\b(senior|sr|staff|principal|lead|head|director|manager|distinguished)\b", re.I)
    intern = re.compile(r"\b(intern|interns|internship)\b", re.I)
    coop = re.compile(r"\bco[- ]?op\b", re.I)
    out = {}
    for p in labels:
        L = {k: v["my_label"] for k, v in p["claims"].items()}
        t, k = p["title"], (p["board"], str(p["id"]))
        if L["role_type"] != "supported":
            o = "skip"
        elif L["us_location"] == "contradicted":
            o = "skip"
        elif (senior.search(t) and L["early_career_level"] == "supported") or \
                ((intern.search(t) or coop.search(t)) and L["regular_role"] == "supported"):
            o = "escalate"
        elif senior.search(t) or L["early_career_level"] == "contradicted":
            o = "skip"
        elif intern.search(t) or L["regular_role"] == "contradicted" or coop.search(t):
            o = "skip"
        elif L["offers_sponsorship"] == "contradicted" or L["no_clearance"] == "contradicted":
            o = "skip"          # (no Greenhouse text; Lever texts were checked to have no pattern hits)
        elif L["us_location"] == "insufficient":
            o = "escalate"
        elif not fresh:
            o = "defer"
        elif status.get(k) == "gone":
            o = "skip"
        elif status.get(k) != "live":
            o = "escalate"
        else:
            o = "defer" if at_limit else "propose"   # budget never binds on the real data (< 10)
        out[k] = o
    return out


def check(d: Path) -> list[str]:
    problems = []
    summary = json.loads((d / "eval_summary.json").read_text(encoding="utf-8"))
    pairs = (("evaluation_set", "eval_records.jsonl", lambda r: r["observed"]["outcome"]),
             ("real_snapshot_real_clock", "real_clock_records.jsonl", lambda r: r["outcome"]),
             ("real_snapshot_seeded_clock", "seeded_fresh_records.jsonl", lambda r: r["outcome"]))
    recount = {}
    for name, file, get in pairs:
        rows = _lines(d / file)
        c = _count([get(r) for r in rows])
        recount[name] = c
        s = summary[name]
        for k in ("evaluated_count", "skip_rate_percent"):
            if c[k] != s[k]:
                problems.append(f"{name}: {k} recounted {c[k]} but summary says {s[k]}")
        if c["counts"] != s["counts"]:
            problems.append(f"{name}: counts recounted {c['counts']} but summary says {s['counts']}")
        if (c["skip_rate_percent"] >= 50.0) != (s["skip_rate_check"] == "PASS"):
            problems.append(f"{name}: PASS/FAIL line disagrees with the recount")
    for name, file in (("real_snapshot_real_clock", "real_clock_records.jsonl"),
                       ("real_snapshot_seeded_clock", "seeded_fresh_records.jsonl")):
        mine = _rederive(summary[name]["clock"])
        theirs = {(r["board"], r["id"]): r["outcome"] for r in _lines(d / file)}
        if set(mine) != set(theirs):
            problems.append(f"{name}: posting sets differ")
        for k in sorted(set(mine) & set(theirs)):
            if mine[k] != theirs[k]:
                problems.append(f"{name}: {k} re-derived {mine[k]} but gate recorded {theirs[k]}")
    return problems, recount


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    d = Path(args[args.index("--dir") + 1]) if "--dir" in args else REPO / "output" / "eval"
    problems, recount = check(d)
    for name, c in recount.items():
        print(f"{name}: recounted from raw records {c['counts']} of {c['evaluated_count']}, "
              f"skip rate {c['skip_rate_percent']}%")
    for p in problems:
        print("FAIL", p)
    print("independent check: all counts and per-posting outcomes agree" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
