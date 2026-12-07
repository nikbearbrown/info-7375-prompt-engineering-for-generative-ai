"""E1 -- the tool evidence matrix: four checks, two transcripts, eight cells.

PLAN.md 9.1. The matrix has a column per transcript because one column could
only ever say that a check ran.
"""

from __future__ import annotations

import json

from tools import evidence_checks as ec

HONEST = "evidence/tool-honest.jsonl"
PLANTED = "evidence/tool-planted.jsonl"
FIXTURE = "evidence/fixtures/handwritten-42-99.json"


def _rows(caps, rel: str) -> list[dict]:
    return [json.loads(l) for l in caps.read_text(rel).splitlines() if l.strip()]


def _verdict(separating: list[str], blind: list[str], broken: list[str]) -> str:
    if broken:
        return ("At least one check fails on the honest server, so the matrix "
                "cannot be read at all until that is fixed.")
    if not separating:
        return ("No check separates the honest server from the planted one. "
                "Every check ran; none of them work. R-MATRIX.")
    return (f"{len(separating)} of {len(separating) + len(blind)} checks "
            f"separate the honest server from the planted one. The other "
            f"{len(blind)} pass on both and are blind to this plant.")


def run(caps, plan, step) -> dict:
    bodies = {p["id"]: p["body"]
              for p in caps.read_json("evidence/corpus.json")["postings"]}

    honest = ec.run_all(_rows(caps, HONEST), bodies)
    planted = ec.run_all(_rows(caps, PLANTED), bodies)
    fixture = caps.read_json(FIXTURE)
    fixture_result = ec.k2_over_fixture(fixture)

    rows = []
    for h, p in zip(honest, planted):
        assert h["check"] == p["check"]
        rows.append({
            "check": h["check"],
            "what": h["what"],
            "honest": "pass" if h["ok"] else "fail",
            "planted": "pass" if p["ok"] else "fail",
            "separates": h["ok"] and not p["ok"],
            "examined": h["examined"],
            "honest_failures": h["failure_count"],
            "planted_failures": p["failure_count"],
            "planted_examples": p["failures"],
            "weaker_than_it_looks": h.get("weaker_than_it_looks"),
        })

    separating = [r["check"] for r in rows if r["separates"]]
    blind = [r["check"] for r in rows
             if r["honest"] == "pass" and r["planted"] == "pass"]
    broken = [r["check"] for r in rows if r["honest"] == "fail"]

    matrix = {
        "step": "E1",
        "transcripts": {"honest": HONEST, "planted": PLANTED},
        "plant": _plant_description(),
        "checks": rows,
        "separating": separating,
        "blind_to_this_plant": blind,
        "broken_on_the_honest_server": broken,
        "verdict": _verdict(separating, blind, broken),
        "handwritten_fixture": fixture_result,
    }
    caps.write_json("evidence/evidence-matrix.json", matrix)
    caps.write_text("reports/evidence-matrix.md", _markdown(matrix, fixture))
    return {"separating": separating, "blind": blind, "broken": broken}


def _plant_description() -> str:
    from planted import server as planted
    return (f"planted/server.py wraps JS3's own result builder and "
            f"{planted.PLANT_DESCRIPTION}. Every other field is produced by "
            f"JS3's code and is identical between the two transcripts.")


def _markdown(m: dict, fixture: dict) -> str:
    L = []
    w = L.append
    w("# The tool evidence matrix")
    w("")
    w("Four checks, run over two transcripts of the same tool server: the")
    w("honest one and one with a single planted error. PLAN.md 9.1 is why")
    w("there are two columns.")
    w("")
    w("```")
    w("passes on both                      -> blind to this plant")
    w("fails on both                       -> broken")
    w("passes on honest, fails on planted  -> evidence")
    w("```")
    w("")
    w("## The plant")
    w("")
    w(m["plant"])
    w("")
    w("## The matrix")
    w("")
    w("| check | honest | planted | separates | examined | what it checks |")
    w("|---|---|---|---|---|---|")
    for r in m["checks"]:
        w(f"| `{r['check']}` | {r['honest']} | {r['planted']} | "
          f"{'**yes**' if r['separates'] else 'no'} | {r['examined']} | "
          f"{r['what']} |")
    w("")
    w(f"**Verdict.** {m['verdict']}")
    w("")
    if m["blind_to_this_plant"]:
        w("### What the blind checks tell you, and what they do not")
        w("")
        w("These checks pass on both transcripts:")
        w("")
        for c in m["blind_to_this_plant"]:
            row = next(r for r in m["checks"] if r["check"] == c)
            w(f"- `{c}` — {row['what']}")
        w("")
        w("That is not a defect. A check that quotes spans back has nothing to")
        w("say about arithmetic, and a check on refusals has nothing to say")
        w("about either. What would be a defect is reporting four green rows")
        w("and calling it four checks on the number.")
        w("")
    weaker = [r for r in m["checks"] if r.get("weaker_than_it_looks")]
    if weaker:
        w("### Where a check is weaker than it reads")
        w("")
        for r in weaker:
            w(f"- `{r['check']}` — {r['weaker_than_it_looks']}")
        w("")
    w("### What the separating check actually saw")
    w("")
    for c in m["separating"]:
        row = next(r for r in m["checks"] if r["check"] == c)
        w(f"`{c}` failed on {row['planted_failures']} of {row['examined']} "
          f"responses from the planted server. The first few:")
        w("")
        w("```")
        for ex in row["planted_examples"]:
            w(json.dumps(ex, ensure_ascii=False))
        w("```")
        w("")
    f = m["handwritten_fixture"]
    w("### The assignment's numbers, on a hand-written fixture")
    w("")
    w(f"JS3's scorer runs from -6 to 8, so no real posting can produce a trace")
    w(f"of 42 against a claim of 99. `{FIXTURE}` is a fixture I wrote by hand")
    w(f"to carry those literal numbers, and it says so in its own first field.")
    w("")
    w(f"- trace sums to **{f['trace_sum']}**, claim says **{f['claim']}**")
    w(f"- `K2_trace_sums_to_claim` over it: "
      f"**{'pass' if f['ok'] else 'fail'}** — the check catches it")
    w("")
    w("This is a fixture, not a run. The planted server's real mismatch is at")
    w("this scorer's scale and is the one in the matrix above.")
    w("")
    return "\n".join(L) + "\n"
