"""Run the evaluation set through the rule, then the gate's live recheck for the postings the rule kept.

    python eval/run_eval.py results/eval-results.md

Needs the network only for the group A recheck (GET, allow-list, redirects refused, at most 10 lookups).
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from earlybird import boards, rule  # noqa: E402
from earlybird.resume import load_resume  # noqa: E402
from gate import recheck  # noqa: E402


def posting_for(it, dead):
    if it.get("posting"):
        return it["posting"]
    if it["group"] == "A":
        return next(d["posting"] for d in dead if d["board"] == it["board"] and str(d["posting"]["id"]) == it["posting_id"])
    plat = it["board"].split(":", 1)[0]
    raw = (ROOT / it["source"]["file"]).read_bytes()
    return next(p for p in boards.parse(plat, raw) if str(p["id"]) == it["posting_id"])


def main(out):
    items = json.loads((ROOT / "eval/skip-set.json").read_text(encoding="utf-8"))
    dead = json.loads((ROOT / "eval/dead-postings.json").read_text(encoding="utf-8"))
    resume = load_resume(ROOT / "data/resume/rohan-desai.example.json")
    rows = []
    for it in items:
        j = rule.judge(posting_for(it, dead), resume)
        rows.append({**{k: it[k] for k in ("id", "group", "expected", "board", "posting_id", "title", "reason", "evidence")},
                     "rule_verdict": j["verdict"], "failed_check": j.get("failed_check"),
                     "rule_says": "skip" if j["verdict"] == "not_relevant" else "keep", "gate_says": None})
    # the gate's independent live check, for every group A posting the rule would have kept
    to_check = [r for r in rows if r["group"] == "A" and r["rule_says"] == "keep"]
    rc = recheck.recheck(ROOT, [{"board": r["board"], "id": r["posting_id"]} for r in to_check], day=date.today().isoformat())
    for r in to_check:
        res = rc[f"{r['board']}#{r['posting_id']}"]
        r["gate_says"] = "skip" if res["status"] == "gone" else "keep"
        r["recheck"] = res
    for r in rows:
        r["final"] = r["gate_says"] or r["rule_says"]
    g = defaultdict(list)
    for r in rows:
        g[r["group"]].append(r)
    lines = ["# Evaluation set results", "", f"Run on {date.today().isoformat()}. Group A rechecks used the live network (GET, allow-list, no redirects).",
             "Fictional items (group F) are seeded and labeled. Selection rules: `eval/build_skip_set.py`; predictions written first: `eval/predictions.md`.", "",
             "| Group | Items | Expected | Rule alone skipped | Rule + gate skipped | Fooled (kept, should skip) |", "|---|---|---|---|---|---|"]
    traps = [r for r in rows if r["group"] != "G"]
    for name in "ABCDEFG":
        rs = g[name]
        exp = rs[0]["expected"]
        rule_skip = sum(r["rule_says"] == "skip" for r in rs)
        fin_skip = sum(r["final"] == "skip" for r in rs)
        fooled = [r for r in rs if exp == "skip" and r["final"] == "keep"]
        lines.append(f"| {name} | {len(rs)} | {exp} | {rule_skip} | {fin_skip} | {len(fooled) if exp == 'skip' else 'n/a (controls: kept ' + str(len(rs) - fin_skip) + ' of ' + str(len(rs)) + ')'} |")
    t_rule = sum(r["rule_says"] == "skip" for r in traps)
    t_fin = sum(r["final"] == "skip" for r in traps)
    lines += ["", f"**Skip rate on the traps (A to F, {len(traps)} items; built to be skipped, so this is NOT the real skip rate):** "
              f"rule alone {t_rule}/{len(traps)} = {t_rule / len(traps):.1%}; rule + gate {t_fin}/{len(traps)} = {t_fin / len(traps):.1%}.",
              f"**Controls kept:** {sum(r['final'] == 'keep' for r in g['G'])} of {len(g['G'])} (a skip-everything agent would score 0 here).", "",
              "## Items the agent kept but should have skipped (it was fooled)", ""]
    fooled_all = [r for r in traps if r["final"] == "keep"]
    for r in fooled_all:
        lines.append(f"- **{r['id']}** `{r['board']}` #{r['posting_id']} {r['title']!r}: rule verdict {r['rule_verdict']}. Should skip because: {r['reason']}. Evidence: {str(r['evidence'])[:140]!r}")
    if not fooled_all:
        lines.append("- none")
    lines += ["", "## Group A: dead postings", ""]
    for r in g["A"]:
        res = r.get("recheck")
        lines.append(f"- **{r['id']}** `{r['board']}` #{r['posting_id']} {r['title']!r}: rule {r['rule_verdict']} (failed {r['failed_check']}); "
                     + (f"gate lookup {res['status']} (HTTP {res.get('http')})" if res else "not kept by the rule, so no lookup was needed"))
    lines += ["", "## Every item", "", "| id | board | title | rule | failed check | gate | final |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['board']} | {r['title'][:50]} | {r['rule_says']} | {r['failed_check']} | {r['gate_says'] or '-'} | {r['final']} |")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(out).with_suffix(".json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines[:22]))


if __name__ == "__main__":
    main(sys.argv[1])
