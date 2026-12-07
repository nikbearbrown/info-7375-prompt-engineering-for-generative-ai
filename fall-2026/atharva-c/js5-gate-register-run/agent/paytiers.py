"""PLAN v1.3 before/after on a saved run: first-range pay claims vs every-tier pay claims.

    python3 -m agent.paytiers out/run-20261130-044309Z

Reads only saved files; makes no network request and writes nothing to state/ or notes/.
  before (v1.2): the pay claims committed in <run>/claims.json, checked with check_pay_tiers
  after  (v1.3): pay claims rebuilt by claims.pay_claim from <run>/postings.jsonl (the
                 generator's input), checked with check_pay_tiers against the RAW files
Writes <run>/v1.3-pay-tiers/{claims.json, verify.json, report.md}, labeled as rebuilt
after the run.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agent import claims as C
from agent import verify as V


def compare(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    old = [c for c in json.loads((run_dir / "claims.json").read_text()) if c["kind"] == "pay"]
    postings = {json.loads(l)["uid"]: json.loads(l) for l in (run_dir / "postings.jsonl").read_text().splitlines()}
    raw = V.raw_boards(run_dir)
    rows = []
    for c in old:
        board, pid = c["uid"].split(":", 1)
        src = V.raw_text(board, raw[board]["ats"], raw[board]["jobs"][pid])
        new = C.pay_claim(c["uid"], postings[c["uid"]]["text"], c["evidence"])
        before, after = V.check_pay_tiers(c, src), V.check_pay_tiers(new, src)
        rows.append({"uid": c["uid"], "v1_2_claim": c["value"], "v1_2": before,
                     "v1_3_claim": new["value"], "v1_3": after})
    return {"run": str(run_dir), "shortlisted": len(rows),
            "v1_2_fail": sum(r["v1_2"]["result"] == "fail" for r in rows),
            "v1_3_fail": sum(r["v1_3"]["result"] == "fail" for r in rows), "rows": rows}


def money(lo, hi):
    return f"${lo:,}–${hi:,}"


def main(argv=None) -> int:
    run_dir = Path((argv or sys.argv[1:])[0])
    res = compare(run_dir)
    out = run_dir / "v1.3-pay-tiers"
    out.mkdir(exist_ok=True)
    label = "REBUILT AFTER THE RUN (PLAN v1.3) from this run's saved files; not part of the original run"
    (out / "claims.json").write_text(json.dumps({"label": label, "claims": [
        {"uid": r["uid"], "value": r["v1_3_claim"]} for r in res["rows"]]}, indent=2, ensure_ascii=False) + "\n")
    (out / "verify.json").write_text(json.dumps({"label": label, **res}, indent=2, ensure_ascii=False) + "\n")
    L = [f"# Pay tiers: v1.2 vs v1.3 on {run_dir.name}", "", f"*{label}.*", "",
         f"- Shortlisted postings with a pay claim: **{res['shortlisted']}**",
         f"- v1.2 claims (first range only) failing the tier check: **{res['v1_2_fail']}**",
         f"- v1.3 claims (every tier, labeled) failing the tier check: **{res['v1_3_fail']}**", "",
         "| Posting | v1.2 claimed | Ranges in source | v1.3 claims |", "| :--- | :--- | ---: | :--- |"]
    for r in res["rows"]:
        v2 = r["v1_2_claim"]
        v3 = r["v1_3_claim"]
        old_s = money(v2["min"], v2["max"]) if v2 else "none"
        new_s = "<br>".join(f"{money(t['min'], t['max'])} — {t['label']}" for t in v3["tiers"]) if v3 else "none"
        L.append(f"| `{r['uid']}` | {old_s} | {r['v1_3']['rederived']['ranges_in_source']} | {new_s} |")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{run_dir}: {res['shortlisted']} pay claims; v1.2 fails tier check: {res['v1_2_fail']}; "
          f"v1.3 fails: {res['v1_3_fail']} -> {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
