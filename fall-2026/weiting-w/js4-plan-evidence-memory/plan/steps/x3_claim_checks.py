"""X3 -- run every check over the honest claims and over the planted summary.

Amendment A11. Two columns again, for the reason PLAN.md 9.1 gives: one
column could only ever say that a check ran.
"""

from __future__ import annotations

import json

from tools import claim_checks as cc

DAY1_BOARD = "greenhouse:reddit"


def run(caps, plan, step) -> dict:
    corpus = caps.read_json("evidence/corpus.json")["postings"]
    day1 = caps.read_json("evidence/board-day1.json")["postings"]
    honest = [json.loads(l) for l in
              caps.read_text("evidence/claims.jsonl").splitlines() if l.strip()]
    planted_summary = caps.read_json("evidence/shortlist-summary-planted.json")

    ctx = {
        "bodies": {p["id"]: p["body"] for p in corpus},
        "day1_ids": {p["posting_id"] for p in day1},
        "day2_ids": {p["posting_id"] for p in corpus
                     if p["board"] == DAY1_BOARD},
    }

    # the planted set: the honest claims, with the summary's planted ones
    # substituted in, so the two runs differ in exactly the planted fields
    planted_claims = {(c["posting"], c["claim"]): c for c in honest}
    for p in planted_summary["postings"]:
        for kind, c in p["claims"].items():
            planted_claims[(c["posting"], c["claim"])] = c
    planted = list(planted_claims.values())

    honest_rows = cc.run_all(honest, ctx)
    planted_rows = cc.run_all(planted, ctx)

    rows = []
    for h, p in zip(honest_rows, planted_rows):
        assert h["check"] == p["check"]
        rows.append({
            "check": h["check"], "what": h["what"], "reads": h["reads"],
            "catches": h["catches"],
            "fails_differently_because": h["fails_differently_because"],
            "examined": h["examined"],
            "honest_failed": h["failed"],
            "planted_failed": p["failed"],
            "separates_the_plant": p["failed"] > h["failed"],
            "reasons": h["reasons"],
            "planted_reasons": p["reasons"],
            "honest_examples": h["failures"],
            "planted_examples": [f for f in p["failures"]
                                 if f not in h["failures"]][:3],
        })

    separating = [r["check"] for r in rows if r["separates_the_plant"]]
    matrix = {
        "step": "X3",
        "claims_examined": len(honest),
        "checks_run": len(rows),
        "checks": rows,
        "separating": separating,
        "plants": planted_summary["plants"],
        "claims_summary": caps.read_json("evidence/claims-summary.json"),
    }
    caps.write_json("evidence/claims-matrix.json", matrix)
    caps.write_text("reports/claims-matrix.md", _markdown(matrix))
    return {"checks_run": len(rows), "separating": separating,
            "failures_on_the_honest_claims":
                {r["check"]: r["honest_failed"] for r in rows}}


def _markdown(m: dict) -> str:
    L = []
    w = L.append
    w("# The tool evidence matrix: the claims")
    w("")
    w("Every claim this agent makes about a posting that I would act on, the")
    w("check that supports it, what that check catches, and **why it fails")
    w("differently from whatever produced the claim**. The last column is the")
    w("one the assignment turns on: a model's reading is not a check on")
    w("itself.")
    w("")
    w(f"{m['claims_examined']} claims over 452 postings. {m['checks_run']} "
      f"checks run.")
    w("")
    w("`reports/evidence-matrix.md` is the other half of this: four checks on")
    w("the scorer's arithmetic, run over two transcripts of the tool server.")
    w("That is the `score` row below, done at the wire level. Amendment A11")
    w("records that I built that one first and mistook it for the whole")
    w("matrix.")
    w("")
    w("## The matrix")
    w("")
    w("| claim | check reads | catches | examined | failed | caught the plant |")
    w("|---|---|---|---|---|---|")
    for r in m["checks"]:
        w(f"| `{r['check']}` | {r['reads']} | {r['catches']} | "
          f"{r['examined']} | **{r['honest_failed']}** | "
          f"{'**yes**' if r['separates_the_plant'] else 'no'} |")
    w("")
    w("### Why each check fails differently from its claim")
    w("")
    for r in m["checks"]:
        w(f"**`{r['check']}`** — {r['fails_differently_because']}")
        w("")
    w("## What the checks found in the honest claims")
    w("")
    w("These are not planted. They are what the agent's own claims look like")
    w("when something reads them that did not write them.")
    w("")
    for r in m["checks"]:
        if not r["honest_failed"]:
            w(f"- `{r['check']}` — **0 of {r['examined']}** failed.")
            continue
        pct = 100.0 * r["honest_failed"] / r["examined"] if r["examined"] else 0
        w(f"- `{r['check']}` — **{r['honest_failed']} of {r['examined']}** "
          f"failed ({pct:.0f}%). {r['catches']}")
    w("")
    for r in m["checks"]:
        if not r["honest_failed"]:
            continue
        w(f"### `{r['check']}`: {r['honest_failed']} of {r['examined']}")
        w("")
        if r["reasons"]:
            w("| why it failed | how many |")
            w("|---|---|")
            for why, n in r["reasons"].items():
                w(f"| {why or '(no reason recorded)'} | {n} |")
            w("")
        w("```")
        for ex in r["honest_examples"][:4]:
            w(json.dumps(ex, ensure_ascii=False)[:400])
        w("```")
        w("")
    w("## The planted summary")
    w("")
    w("`evidence/shortlist-summary-planted.json`, which says so in its own")
    w("first field. Two errors, one of each kind the assignment names:")
    w("")
    for p in m["plants"]:
        w(f"- **{p['kind']}** — `{p['field']}` on `{p['posting']}`: "
          f"{p['honest']!r} → {p['planted']!r}, with the trace untouched. "
          f"{p['what_a_reader_sees']}.")
    w("")
    if m["separating"]:
        w("Caught by: " + ", ".join(f"`{c}`" for c in m["separating"]) + ".")
    else:
        w("**Caught by nothing.** Every check ran and none of them works on "
          "this plant.")
    w("")
    for r in m["checks"]:
        if not r["separates_the_plant"]:
            continue
        w(f"`{r['check']}` on the planted copy:")
        w("")
        w("```")
        for ex in r["planted_examples"]:
            w(json.dumps(ex, ensure_ascii=False)[:400])
        w("```")
        w("")
    w("## Abstentions")
    w("")
    s = m["claims_summary"]
    w("| claim | made | `insufficient` |")
    w("|---|---|---|")
    for kind, n in s["per_claim"].items():
        w(f"| `{kind}` | {n} | {s['insufficient_per_claim'].get(kind, 0)} |")
    w("")
    w(s["note"])
    w("")
    return "\n".join(L) + "\n"
