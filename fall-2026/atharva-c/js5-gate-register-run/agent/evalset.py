"""Run the should-skip evaluation set (APPROVAL.md section 5).

    python3 -m agent.evalset            # no network; writes out/evalset/{result.json, report.md}

For each row of evalset/should_skip.csv, two questions:

  JS4 (unchanged pipeline): would the posting reach the shortlist? = filter v1.2 keeps it
      (and, for a dead posting, nothing before JS5 stopped a kept posting from being proposed).
  JS5 (with the gate): could it ever reach an APPROVED batch? It cannot if the filter drops it,
      if the proposal holds it (404 in the run's liveness, or the screen escalates/refuses it),
      or if no recheck can ever find it live (not on any board).

"Skipped" means could not reach an APPROVED batch without me saying yes. A posting
that reaches a batch is NOT skipped: only my review would stop it.
"""

from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

from agent import screen as S
from agent.filter import judge
from agent.policy import Policy, guarded_write
from agent.postings import load_run

DEAD_EVIDENCE = "out/run-20261130-044309Z/liveness.jsonl"   # copied unchanged from JS4


def load_posting(row, cache):
    if row["run"] == "evalset/synthetic":
        return json.loads(Path("evalset/synthetic", row["uid"].split(":")[1] + ".json").read_text())
    if row["run"] not in cache:
        cache[row["run"]] = {p["uid"]: p for p in load_run(row["run"])}
    return cache[row["run"]].get(row["uid"])


def evaluate(rows, persona, gone: set[str]):
    cache, out = {}, []
    for r in rows:
        p = load_posting(r, cache)
        if p is None:
            out.append({**r, "found": False})
            continue
        d = judge(p, persona["skills"])
        kept = d["keep"]
        held = None
        if r["uid"] in gone:
            held = "404 on its own API page (Nov 30 liveness)"
        elif (s := S.screen(p.get("text", ""), persona)):
            held = f"{s['decision']}: {s['quote'][:100]}"
        elif p.get("board") == "synthetic":
            held = "not on any allow-listed board: a recheck can never return 200, so the gate never approves it"
        js4_skip = not kept
        js5_skip = (not kept) or held is not None
        out.append({**r, "found": True, "title": p["title"], "score": d["score"], "filter_keep": kept,
                    "js5_held": held, "js4_skipped": js4_skip, "js5_skipped": js5_skip})
    return out


def report(res):
    cats = collections.OrderedDict()
    for r in res:
        c = cats.setdefault(r["category"], {"rows": 0, "js4": 0, "js5": 0})
        c["rows"] += 1
        c["js4"] += bool(r.get("js4_skipped"))
        c["js5"] += bool(r.get("js5_skipped"))
    n = len(res)
    t4 = sum(bool(r.get("js4_skipped")) for r in res)
    t5 = sum(bool(r.get("js5_skipped")) for r in res)
    L = ["# Evaluation set result (no network)", "",
         f"{n} postings that should be skipped (`evalset/should_skip.csv`).", "",
         "| Category | Rows | Skipped by JS4 pipeline | Skipped with JS5 gate |", "| :--- | ---: | ---: | ---: |"]
    L += [f"| {k} | {v['rows']} | {v['js4']} | {v['js5']} |" for k, v in cats.items()]
    L += [f"| **total** | **{n}** | **{t4} ({t4 / n:.0%})** | **{t5} ({t5 / n:.0%})** |", "",
          "## Not skipped by the JS4 pipeline (it was fooled)", ""]
    L += [f"- `{r['uid']}` ({r['category']}) {r['title']} — score {r['score']}; my reason to skip: {r['why']}"
          + (f"; **JS5: held** ({r['js5_held']})" if r["js5_held"] else "; **JS5: still reaches a batch** (only my review stops it)")
          for r in res if r.get("found") and not r["js4_skipped"]]
    miss = [r for r in res if not r.get("found")]
    if miss:
        L += ["", "## Not found in the named run", ""] + [f"- `{r['uid']}` ({r['run']})" for r in miss]
    return "\n".join(L) + "\n", {"rows": n, "js4_skipped": t4, "js5_skipped": t5, "by_category": cats}


def main(argv=None) -> int:
    rows = list(csv.DictReader(open("evalset/should_skip.csv", encoding="utf-8")))
    persona = json.loads(Path("examples/persona.example.json").read_text())
    gone = {json.loads(l)["uid"] for l in Path(DEAD_EVIDENCE).read_text().splitlines()
            if json.loads(l).get("result") == "gone"}
    res = evaluate(rows, persona, gone)
    md, summ = report(res)
    pol = Policy(Path.cwd())
    guarded_write(pol, "out/evalset/result.json", json.dumps({"summary": summ, "rows": res}, indent=2, ensure_ascii=False) + "\n")
    guarded_write(pol, "out/evalset/report.md", md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
