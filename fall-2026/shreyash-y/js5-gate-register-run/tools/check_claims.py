"""Check the claim-to-evidence graph (claims.json) and write CLAIMS.md from it.

python3 tools/check_claims.py [--write]

Every claim must have an owner and a residual gap, and every evidence path must exist in this folder.
A claim with no evidence is an orphan unless it is marked "unsupported", and an orphan fails the check:
it must be removed, narrowed or marked. The check also lists evidence cited by three or more claims,
because one defect there would undo several conclusions. Exit 0 when nothing fails. Written by Claude
Code on 2026-12-13."""
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def check(graph):
    problems, notes = [], []
    cited = collections.Counter()
    for c in graph["claims"]:
        if c["status"] not in ("supported", "partial", "unsupported"):
            problems.append(f"{c['id']}: status {c['status']!r} is not supported, partial or unsupported")
        if not c["evidence"] and c["status"] != "unsupported":
            problems.append(f"{c['id']}: ORPHAN, no evidence for a claim marked {c['status']!r}: {c['claim']}")
        if c["status"] == "unsupported":
            notes.append(f"{c['id']}: marked unsupported: {c['claim']}")
        if not c.get("owner"):
            problems.append(f"{c['id']}: no decision owner")
        if not c.get("gap"):
            problems.append(f"{c['id']}: no residual gap written")
        for e in c["evidence"]:
            cited[e["path"]] += 1
            if not (ROOT / e["path"]).exists():
                problems.append(f"{c['id']}: evidence {e['path']} does not exist")
    for path, n in sorted(cited.items()):
        if n >= 3:
            notes.append(f"{path} is cited by {n} claims: one defect there would undo all of them")
    return problems, notes


def markdown(graph):
    L = ["# CLAIMS.md: the claim-to-evidence graph", "",
         "Generated from [`claims.json`](claims.json) by `python3 tools/check_claims.py --write`. Every claim the "
         "[README](README.md) makes is a row. **Unsupported** claims are marked, and a removed orphan is listed "
         "at the end with the reason it was removed. Drafted by Claude Code on 2026-12-13. Whether each edge is "
         "real, meaning that this evidence bears on this claim, is for Shreyash to judge. His judgment, in his words "
         "(22:02 EST, [`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md)): *\"I accept the reported evidence links for G1–G11 within their documented limits, but I do not treat them as proof that the entire system is safe.\"* He accepted them together, "
         "not one by one. He also ran three checks himself ([`evidence/js5/commands-run-by-shreyash-2026-12-13.md`]"
         "(evidence/js5/commands-run-by-shreyash-2026-12-13.md)): the suite, the single-use check and the race count. "
         "They bear on G3 and G9.", "",
         "| ID | Claim | Producing mechanism | Evidence | Decision owner | Residual gap | Status |",
         "|---|---|---|---|---|---|---|"]
    for c in graph["claims"]:
        ev = "<br>".join(f"[`{e['path']}`]({e['path']}): {e['shows']}" for e in c["evidence"]) or "**none**"
        status = {"supported": "supported", "partial": "**partly supported**", "unsupported": "**UNSUPPORTED**"}[c["status"]]
        L.append(f"| {c['id']} | {c['claim']} | {c['mechanism']} | {ev} | {c['owner']} | {c['gap']} | {status} |")
    if graph.get("removed"):
        L += ["", "## Removed orphan claims", ""]
        for r in graph["removed"]:
            L.append(f"- **{r['id']}**, removed {r['removed']}: *\"{r['claim']}\"* {r['why']}")
    return "\n".join(L) + "\n"


def main(argv):
    graph = json.loads((ROOT / "claims.json").read_text())
    problems, notes = check(graph)
    for n in notes:
        print("NOTE  " + n)
    for p in problems:
        print("FAIL  " + p)
    print(f"\n{len(graph['claims'])} claims, {len(graph.get('removed', []))} removed, {len(problems)} problem(s)")
    if "--write" in argv:
        (ROOT / "CLAIMS.md").write_text(markdown(graph))
        print("wrote CLAIMS.md")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
