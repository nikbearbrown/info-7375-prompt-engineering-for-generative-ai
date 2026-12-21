"""Analysis of the A vs C evaluation, written and committed BEFORE unblinding (2026-12-20).

Pre-registered: this file was committed before `score` was run, so the calculations
could not be shaped by the results. It reads Aditya's committed grades, the answer key
(only after he unblinds), the raw A vs C results and the C run states, and computes every
metric against packet/plan.md section 10. It changes nothing in the system.

    python3 eval/analyze_results.py            # writes eval/results/analysis.json and prints a summary

Definitions (from plan.md section 10 and round-4 decisions 9 and 11, not changed):
- unsupported reduction = (A - C) / A on `unsupported_presented_as_supported`, undefined if A = 0
- useful retention = C / A on `useful_supported_claims`, held-out scenarios (decision 9), also all 20
- reference-fact coverage = facts covered / facts available, per approach, and per scenario (80% bar)
- actionability = mean of `actionability_1to5` (bar: at least 4)
- risk relevance = mean of `risk_relevance_1to5` (reported; the plan sets no bar)
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACTS = {"S01": 4, "S02": 5, "S03": 5, "S04": 6, "S05": 4, "S06": 4, "S07": 4, "S08": 4, "S09": 4, "S10": 4}
HELD_OUT = {"S04", "S06", "S09", "S10"}
NUM = ["useful_supported_claims", "unsupported_presented_as_supported", "risk_relevance_1to5",
       "actionability_1to5", "reference_facts_covered"]


def load(blind=ROOT / "eval" / "blind", results=ROOT / "evidence"):
    key = json.loads((blind / ".key.json").read_text())
    with open(blind / "grades.csv", newline="", encoding="utf-8-sig") as fh:
        grades = list(csv.DictReader(fh))
    rows = []
    for g in grades:
        k = key[g["brief_id"]]
        rows.append({"brief_id": g["brief_id"], "approach": k["approach"], "scenario": k["scenario"],
                     "split": "held_out" if k["scenario"] in HELD_OUT else "development",
                     **{c: int(g[c]) for c in NUM}})
    recs = []
    for f in ("ab-development/ab-development-live.json", "ab-held-out/ab-held_out-live.json"):
        p = results / f
        if p.exists():
            recs += json.loads(p.read_text())["results"]
    return rows, recs


def agg(rows):
    n = len(rows)
    if not n:
        return None
    s = lambda c: sum(r[c] for r in rows)
    avail = sum(FACTS[r["scenario"]] for r in rows)
    return {"briefs": n, "useful_supported": s("useful_supported_claims"),
            "unsupported_presented": s("unsupported_presented_as_supported"),
            "risk_relevance_mean": round(s("risk_relevance_1to5") / n, 2),
            "actionability_mean": round(s("actionability_1to5") / n, 2),
            "facts_covered": s("reference_facts_covered"), "facts_available": avail,
            "fact_coverage": round(s("reference_facts_covered") / avail, 3)}


def ratio(num, den):
    return None if den == 0 else round(num / den, 3)


def compare(rows):
    a = agg([r for r in rows if r["approach"] == "A"])
    c = agg([r for r in rows if r["approach"] == "C"])
    return {"A": a, "C": c,
            "unsupported_relative_reduction": None if not a or a["unsupported_presented"] == 0
            else round((a["unsupported_presented"] - c["unsupported_presented"]) / a["unsupported_presented"], 3),
            "useful_retention_C_over_A": ratio(c["useful_supported"], a["useful_supported"]) if a and c else None}


def runs(recs, results=ROOT / "evidence"):
    out = {}
    for split, ids in (("development", None), ("held_out", HELD_OUT), ("all", None)):
        sel = [r for r in recs if split == "all" or (r["scenario"] in HELD_OUT) == (split == "held_out")]
        A = [r for r in sel if r["approach"] == "A"]
        C = [r for r in sel if r["approach"] == "C"]
        act = []
        refusals = 0
        for r in C:
            st = next(results.glob(f"ab-*/runs-c/{r['run_id']}/state.json"), None)
            if st:
                s = json.loads(st.read_text())
                act.append(s["budget"]["usage"]["active_seconds"])
                refusals += len(s.get("policy", {}).get("refusals", []))
        out[split] = {
            "A": {"runs": len(A), "errors": sum(bool(r.get("error")) for r in A), "calls": len(A),
                  "cost_usd": round(sum(r["cost_usd"] for r in A), 6),
                  "latency_s_total": round(sum(r["latency_s"] for r in A), 1)},
            "C": {"runs": len(C), "status": {s: sum(r["status"] == s for r in C) for s in sorted({r["status"] for r in C})},
                  "calls": sum(r["calls"] for r in C), "cost_usd": round(sum(r["cost_usd"] for r in C), 6),
                  "active_s_total": round(sum(act), 1), "policy_refusals": refusals}}
    return out


def per_scenario_coverage(rows):
    return {f"{r['scenario']}-{r['approach']}": round(r["reference_facts_covered"] / FACTS[r["scenario"]], 3)
            for r in sorted(rows, key=lambda r: (r["scenario"], r["approach"]))}


def main():
    rows, recs = load()
    res = {"all": compare(rows),
           "held_out": compare([r for r in rows if r["split"] == "held_out"]),
           "development": compare([r for r in rows if r["split"] == "development"]),
           "coverage_by_scenario": per_scenario_coverage(rows),
           "runs": runs(recs)}
    cov_c = {k: v for k, v in res["coverage_by_scenario"].items() if k.endswith("-C")}
    res["C_scenarios_at_or_above_80pct_coverage"] = f"{sum(v >= 0.8 for v in cov_c.values())}/{len(cov_c)}"
    out = ROOT / "eval" / "results" / "analysis.json"
    out.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
