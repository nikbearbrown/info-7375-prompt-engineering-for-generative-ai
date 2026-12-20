"""Sponsor-tool evaluation: the held-out rows H1-H5 (real 80 Days columns CSV) and the deliberate failure cases D1-D5
(SYNTHETIC fixture). Python 3 standard library, offline. Run from final-project/:

    python3 eval/run_sponsor_eval.py [--tag NAME]

Written by Claude Code 2026-12-19. It reads Arundhati's labels straight from eval/HOLDOUT.md (frozen at f7e979c2) and
her D-case expected results from eval/reference-sheet.csv; it holds no labels of its own.

Two numbers, reported apart (Professor Bear, 12-03):
  entity precision  = automatic 'record found' results whose legal entity equals my label / all automatic results
  dataset coverage  = rows given an automatic 'record found' / all rows
'needs a person' is neither right nor wrong automatically: it is counted on its own, with whether my label is among
the candidates the person would see.
"""
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from finalagent import sponsor_tool  # noqa: E402

norm = sponsor_tool.matcher.norm_name
D_FIXTURE = HERE / "eval" / "fixtures" / "d-cases-synthetic.csv"
REFERENCE = HERE / "eval" / "reference-sheet.csv"


def holdout_rows(path=HERE / "eval" / "HOLDOUT.md"):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| H\d+ \|", line):
            c = [x.strip() for x in line.strip("|").split("|")]
            rows.append({"id": c[0], "name": c[1], "kind": c[2], "label": re.sub(r"\s*\(CIK.*\)$", "", c[3]),
                         "label_raw": c[3]})
    return rows


def score_holdout(tool):
    out = []
    for r in holdout_rows():
        res = tool.check(r["name"])
        cands = [c["company_name"] for c in res["candidates"]]
        if res["result"] == "record found":
            verdict = "correct" if norm(res["legal_entity"]) == norm(r["label"]) else "WRONG automatic match"
        elif res["result"] == "needs a person":
            verdict = "to a person (" + ("label among candidates" if any(norm(c) == norm(r["label"]) for c in cands)
                                         else "label NOT among candidates") + ")"
        else:
            verdict = "unknown"
        out.append(dict(r, result=res["result"], legal_entity=res["legal_entity"], csv_line=res["csv_line"],
                        candidates=[f"{c['company_name']} (line {c['csv_line']}, {c['found_by']})" for c in res["candidates"]],
                        verdict=verdict))
    auto = [x for x in out if x["result"] == "record found"]
    correct = [x for x in auto if x["verdict"] == "correct"]
    summary = {"rows": len(out), "automatic": len(auto), "automatic_correct": len(correct),
               "entity_precision": f"{len(correct)}/{len(auto)}" if auto else "n/a (no automatic results)",
               "dataset_coverage": f"{len(auto)}/{len(out)}",
               "to_a_person": sum(1 for x in out if x["result"] == "needs a person"),
               "unknown": sum(1 for x in out if x["result"] == "unknown"),
               "wrong_automatic": len(auto) - len(correct)}
    return out, summary


def reference():
    with REFERENCE.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def score_d(tool):
    ref = reference()
    filled = all(r["expected_result"].strip() for r in ref)
    out = []
    for r in ref:
        res = tool.check(r["input"])
        row = {"input": r["input"], "result": res["result"], "legal_entity": res["legal_entity"],
               "csv_line": res["csv_line"], "candidates": [c["company_name"] for c in res["candidates"]]}
        if filled:
            want = {w.strip() for w in r["expected_result"].split("|")}  # "unknown|needs a person" = either
            ok = res["result"] in want
            if ok and res["result"] == "record found" and r["expected_legal_entity"].strip():
                ok = norm(res["legal_entity"]) == norm(r["expected_legal_entity"])
            row.update(expected=r["expected_result"], expected_legal_entity=r["expected_legal_entity"],
                       verdict="pass" if ok else "FAIL")
        out.append(row)
    return out, filled


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    h_rows, h_sum = score_holdout(sponsor_tool.SponsorTool())
    d_rows, filled = score_d(sponsor_tool.SponsorTool(csv_path=D_FIXTURE, alias_path=None))
    res = {"ran_at": at, "holdout": {"label": "REAL dataset (80 Days columns CSV); labels from eval/HOLDOUT.md",
                                     "summary": h_sum, "rows": h_rows},
           "d_cases": {"label": "SYNTHETIC fixture eval/fixtures/d-cases-synthetic.csv; expected from eval/reference-sheet.csv",
                       "scored": filled, "rows": d_rows}}
    name = f"sponsor-eval-{at[:10]}" + (f"-{a.tag}" if a.tag else "")
    d = HERE / "evidence" / "eval"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    s = h_sum
    L = [f"# Sponsor evaluation {at} (offline)", "",
         "## Held-out H1–H5 — real dataset, my labels", "",
         f"entity precision **{s['entity_precision']}** · dataset coverage **{s['dataset_coverage']}** · "
         f"to a person {s['to_a_person']} · unknown {s['unknown']} · wrong automatic matches **{s['wrong_automatic']}**", "",
         "| row | listing name | kind | my label | result | legal entity · line | candidates | verdict |",
         "|---|---|---|---|---|---|---|---|"]
    for x in h_rows:
        L.append(f"| {x['id']} | {x['name']} | {x['kind']} | {x['label_raw']} | {x['result']} | "
                 f"{x['legal_entity'] or '—'} · {x['csv_line'] or '—'} | {'; '.join(x['candidates']) or '—'} | **{x['verdict']}** |")
    L += ["", "## Deliberate failure cases D1–D5 — SYNTHETIC fixture", ""]
    if not filled:
        L.append("**Not scored:** eval/reference-sheet.csv has empty expected results. Results shown, nothing judged.")
    L += ["", "| input | result | legal entity · line | candidates | expected | verdict |", "|---|---|---|---|---|---|"]
    for x in d_rows:
        L.append(f"| {x['input']} | {x['result']} | {x['legal_entity'] or '—'} · {x['csv_line'] or '—'} | "
                 f"{'; '.join(x['candidates']) or '—'} | {x.get('expected', '—').replace('|', ' or ')} {x.get('expected_legal_entity', '')} | "
                 f"**{x.get('verdict', 'not scored')}** |")
    (d / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote evidence/eval/{name}.md and .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
