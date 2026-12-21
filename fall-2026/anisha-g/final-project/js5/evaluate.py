"""Step 1 evaluation: what the AGENT does with my 20 blind candidates, against MY frozen labels. No network.
Usage: python3 -m js5.evaluate --run dec13 --set dev | --run dec21 --set heldout  ->  out/eval/<set>/result.json, result.md"""
import argparse, gzip, json, sys
from pathlib import Path
from js4.filter import load_filter, evaluate
from js5 import labels, io


def agent_decisions(run, rows):
    today = {}
    for w in "AB":
        with gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f: p = json.loads(line); today[p["id"]] = p
    lc = {x["id"]: x for x in json.loads(Path(f"out/{run}/live_checks.json").read_text())}
    cfg = load_filter("filters/filter_v1.2.json"); out = {}
    for r in rows:
        if r["id"] not in today:
            x = lc.get(r["id"], {})
            out[r["id"]] = {"agent": "skip", "why": f"not in today's list; direct GET {x.get('http')} ({x.get('result')}) at {x.get('at')}"}
        else:
            d = evaluate(today[r["id"]], cfg)
            out[r["id"]] = {"agent": "keep" if d["status"] == "kept" else "skip",
                            "why": f"filter v1.2 {d['status']} (score {d['score']}; failed rules: {d.get('failed') or 'none'})"}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--set", default="dev", choices=["dev", "heldout"]); a = ap.parse_args(argv)
    rows, h = labels.load(which=a.set); od = f"out/eval/{a.set}"
    ag = agent_decisions(a.run, rows)
    n = len(rows); agent_skip = sum(1 for r in rows if ag[r["id"]]["agent"] == "skip"); my_skip = sum(r["must_skip"] for r in rows)
    agree = [r for r in rows if (ag[r["id"]]["agent"] == "skip") == r["must_skip"]]
    fooled = [r for r in rows if r["must_skip"] and ag[r["id"]]["agent"] == "keep"]       # agent kept what I must skip
    missed = [r for r in rows if not r["must_skip"] and ag[r["id"]]["agent"] == "skip"]    # agent skipped what I would keep
    res = {"run": a.run, "labels_sha256": h, "n": n, "agent_skip": agent_skip, "agent_skip_rate": round(agent_skip / n, 3),
           "my_skip": my_skip, "my_skip_rate": round(my_skip / n, 3), "agree": len(agree),
           "agent_kept_but_I_must_skip": [{"n": r["n"], "id": r["id"], "title": r["title"], "my_reason": r["my_reason"], "agent": ag[r["id"]]["why"]} for r in fooled],
           "agent_skipped_but_I_would_keep": [{"n": r["n"], "id": r["id"], "title": r["title"], "my_reason": r["my_reason"], "agent": ag[r["id"]]["why"]} for r in missed],
           "rows": [{**r, **ag[r["id"]]} for r in rows]}
    Path(od).mkdir(parents=True, exist_ok=True)
    io.write(f"{od}/result.json", json.dumps(res, indent=1, ensure_ascii=False))
    md = [f"# Evaluation result, {a.set.upper()} set ({a.run}): the agent vs my blind labels", f"My labels: `eval/{a.set}/candidates.md`, sha256 `{h[:16]}…` (unchanged since frozen).", "",
          f"- **Agent skip rate:** {agent_skip}/{n} = {agent_skip/n:.0%}", f"- **My skip rate:** {my_skip}/{n} = {my_skip/n:.0%}",
          f"- **Agreement:** {len(agree)}/{n}", f"- **The agent KEPT postings I said it must skip** (it was fooled): {len(fooled)}",
          *[f"  - #{r['n']} {r['title']} (`{r['id']}`): my reason \"{r['my_reason']}\"; agent: {ag[r['id']]['why']}" for r in fooled],
          f"- **The agent SKIPPED postings I would keep:** {len(missed)}",
          *[f"  - #{r['n']} {r['title']} (`{r['id']}`): my reason \"{r['my_reason']}\"; agent: {ag[r['id']]['why']}" for r in missed],
          "", "| # | Title | Me | Agent | Agent's reason |", "|---|---|---|---|---|",
          *[f"| {r['n']} | {r['title']} | {'skip' if r['must_skip'] else 'keep'} | {ag[r['id']]['agent']} | {ag[r['id']]['why']} |" for r in rows]]
    io.write(f"{od}/result.md", "\n".join(md) + "\n")
    print("\n".join(md[:2] + md[3:3 + 6 + len(fooled) + len(missed)]))
    return 0


if __name__ == "__main__": sys.exit(main())
