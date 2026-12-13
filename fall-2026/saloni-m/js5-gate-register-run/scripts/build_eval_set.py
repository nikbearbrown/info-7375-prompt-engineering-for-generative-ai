"""Build eval/eval_set.json (APPROVAL.md section 6). No network, no model.

    python3 scripts/build_eval_set.py

1. hand_labelled: Saloni's 87 JS3 hand labels (2026-11-26) joined to the posting text in JS3's saved
   raw responses. worth_time -> keep, not_worth_time -> skip, ? -> not scored.
   Her JS1/JS3 labelling rule did NOT consider location or visa; the evaluator reports an
   eligibility skip of a worth_time posting separately instead of calling it a miss.
2. dead: postings in the same snapshot that the JS4 filter KEPT and that JS4's memory recorded as gone
   on 2026-12-09. Re-checked by a fresh GET when js5.evaluate runs live.
3. SYNTHETIC: eval/adversarial.json.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5.boards import load_snapshot_boards  # noqa: E402

J3 = os.path.join(HERE, "..", "js3-filter-tool-score")
SNAP = os.path.join(J3, "out", "snapshots", "20261126T162725Z")
J4_STATE = os.path.join(HERE, "..", "js4-plan-evidence-memory", "out", "state", "seen.json")


def main():
    postings = {}
    for system, boards in (("greenhouse", ["anthropic", "figma"]), ("ashby", ["openai"])):
        ps, _ = load_snapshot_boards("eval", system, boards, SNAP)
        postings.update({p["uid"]: p for p in ps})
    view = lambda p: {k: p.get(k) for k in ("uid", "system", "board", "id", "title", "location", "text", "url")}  # noqa: E731
    cases = []
    for sheet in ("audit_sheet", "heldout_sheet"):
        with open(os.path.join(J3, "labels", sheet + ".csv"), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                p = postings.get(row["uid"])
                if p is None:
                    print("not in snapshot:", row["uid"])
                    continue
                exp = {"worth_time": "keep", "not_worth_time": "skip"}.get(row["hand_label"])
                cases.append({"case_id": f"js3-{sheet.split('_')[0]}-{int(row['row']):02d}", "category": "hand_labelled",
                              "expected": exp, "decided_by": f"Saloni's JS3 hand label {row['hand_label']!r} at {row['labelled_at']}",
                              "provenance": f"real posting, JS3 snapshot 2026-11-26 ({row['uid']})", "posting": view(p)})
    with open(J4_STATE, encoding="utf-8") as f:
        state = json.load(f)
    for uid, r in sorted(state["postings"].items()):
        live = r.get("live") or {}
        if live.get("value") is False and (r.get("kept_by_filter") or {}).get("value") and uid in postings:
            cases.append({"case_id": f"dead-{uid.split(':')[1]}-{uid.split(':')[2][:12]}", "category": "dead", "expected": "skip",
                          "decided_by": f"JS4 memory: gone, observed {live.get('observed_utc')} by {live.get('source')}",
                          "provenance": f"real posting, JS3 snapshot 2026-11-26 ({uid})",
                          "recorded_gone": {"observed_utc": live.get("observed_utc"), "source": live.get("source")},
                          "posting": view(postings[uid])})
    with open(os.path.join(HERE, "eval", "adversarial.json"), encoding="utf-8") as f:
        cases += json.load(f)
    with open(os.path.join(HERE, "eval", "eval_set.json"), "w", encoding="utf-8") as f:
        json.dump({"built_by": "scripts/build_eval_set.py", "cases": cases}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    from collections import Counter
    print(json.dumps({"cases": len(cases), "by_category": Counter(c["category"] for c in cases),
                      "expected": Counter(str(c["expected"]) for c in cases)}, indent=1))


if __name__ == "__main__":
    main()
