"""X2 -- the shortlist summary, written honestly, and a planted copy.

Amendment A11. The assignment's planted error is "a claim in the agent's
summary whose number or fact differs from the trace", so the plant belongs
here, in a summary, and not only in the tool server's wire format.

Two plants, one of each kind the assignment names:

  NUMBER  one posting's score claim is reported as 99 while the trace printed
          beside it is untouched and sums to its real total. The assignment's
          example is 42 in the trace and 99 in the claim; this scorer's range
          is -6 to 8, so the 99 is literal and the 42 is not available --
          `evidence/fixtures/handwritten-42-99.json` carries the literal pair.
  FACT    one posting's remote_status claim is reported as "remote" while its
          own trace has no isRemote field at all.

Both copies are written. `X3` runs every check over both and records which
check separated them, so "six checks ran" cannot do the work of "six checks
work".
"""

from __future__ import annotations

import copy
import json

from claims.claims import INSUFFICIENT

PLANT_SCORE = 99


def _claims_for(rows, posting):
    return {r["claim"]: r for r in rows if r["posting"] == posting}


def run(caps, plan, step) -> dict:
    rows = [json.loads(l) for l in
            caps.read_text("evidence/claims.jsonl").splitlines() if l.strip()]
    decisions = caps.read_json("evidence/decisions.json")["decisions"]
    shortlisted = [d for d in decisions if d["bucket"] == "shortlisted"]

    honest = []
    for d in sorted(shortlisted, key=lambda d: -d["score"]["total"]):
        c = _claims_for(rows, d["identity"])
        honest.append({
            "posting": d["identity"],
            "board": d["board"],
            "title": d["title"],
            "url": d["url"],
            "claims": {k: c[k] for k in
                       ("score", "remote_status", "location", "pay",
                        "work_authorization", "still_live", "is_new")},
        })

    planted = copy.deepcopy(honest)
    plants = []
    if planted:
        # NUMBER: the claim says 99, the trace beside it is untouched
        target = planted[0]
        real = target["claims"]["score"]["value"]
        target["claims"]["score"]["value"] = PLANT_SCORE
        plants.append({"kind": "number", "posting": target["posting"],
                       "field": "claims.score.value",
                       "honest": real, "planted": PLANT_SCORE,
                       "trace_untouched": True,
                       "what_a_reader_sees": f"a summary claiming {PLANT_SCORE} "
                       f"over a trace that sums to {real}"})
    if len(planted) > 1:
        # FACT: the claim says remote, its own trace has no isRemote at all
        target = planted[-1]
        rs = target["claims"]["remote_status"]
        plants.append({"kind": "fact", "posting": target["posting"],
                       "field": "claims.remote_status.value",
                       "honest": rs["value"], "planted": "remote",
                       "trace_untouched": True,
                       "what_a_reader_sees": "a summary calling a posting "
                       "remote when the board sent no remote field for it"})
        rs["value"] = "remote"

    caps.write_json("evidence/shortlist-summary.json",
                    {"step": "X2", "label": "HONEST", "postings": honest})
    caps.write_json("evidence/shortlist-summary-planted.json",
                    {"step": "X2",
                     "label": "PLANTED ON PURPOSE -- do not read as a result",
                     "plants": plants, "postings": planted})
    caps.write_text("reports/shortlist-summary.md", _markdown(honest, plants))
    return {"shortlisted": len(honest), "plants": [p["kind"] for p in plants]}


def _markdown(honest, plants) -> str:
    L = []
    w = L.append
    w("# The shortlist, and the trace behind every claim in it")
    w("")
    w("Four postings out of 452. Every claim is printed with the basis it came")
    w("from, because a summary that prints only its conclusions cannot be")
    w("checked against anything.")
    w("")
    w("**Read `Not claiming` in README.md before acting on this.** JS3 measured")
    w("the filter behind it: on held-out labels it agrees 21 of 21, and")
    w("rejecting every posting unread agrees 20 of 21.")
    w("")
    for p in honest:
        w(f"## {p['title']}")
        w("")
        w(f"`{p['posting']}` · {p['board']} · {p['url']}")
        w("")
        w("| claim | value | basis |")
        w("|---|---|---|")
        for kind, c in p["claims"].items():
            v = str(c["value"]).replace("|", "-")[:90]
            w(f"| `{kind}` | {v} | `{c['basis']}` |")
        w("")
        s = p["claims"]["score"]
        w(f"<details><summary>the score's trace, which sums to "
          f"{sum(h['points'] for h in s['trace']['evidence'])}</summary>")
        w("")
        for h in s["trace"]["evidence"]:
            w(f"- `{h['signal']}` **{h['points']:+d}** for *{h['word']}* — "
              f"{h['sentence'][:110]}")
        w("")
        w("</details>")
        w("")
        for kind in ("pay", "work_authorization"):
            c = p["claims"][kind]
            if c["value"] != "insufficient":
                w(f"**{kind}** span: *{(c['span'] or '')[:200]}*")
                w("")
            else:
                w(f"**{kind}**: `insufficient` — {c['note']}")
                w("")
    w("## The planted copy")
    w("")
    w("`evidence/shortlist-summary-planted.json` is this summary with "
      "deliberate")
    w("errors in it, and says so in its own first field. It exists so the "
      "checks in")
    w("`reports/claims-matrix.md` can be shown catching something.")
    w("")
    for p in plants:
        w(f"- **{p['kind']}** on `{p['posting']}`: {p['field']} "
          f"{p['honest']!r} → {p['planted']!r}. {p['what_a_reader_sees']}.")
    w("")
    return "\n".join(L) + "\n"
