"""Run the evaluation set (APPROVAL §7) through the same item rules as the proposal.

python -m agent.evalset            # writes runs/eval/eval-result.json and prints one line per case
Real cases are read from the run named in the case; FIXTURE cases carry their own text. Dead cases are
presented as if listed (as stale memory would) and get a live per-posting lookup.
"""
import json
import os
import sys

from agent import filter as F
from agent import gate as G
from agent.policy import Policy
from agent.tools import http_get

ROOT = G.ROOT


def main(fetcher=http_get):
    cfg = F.load(os.path.join(ROOT, "filter", "filter-v4.json"))
    hosts = json.load(open(os.path.join(ROOT, "config", "allowlist.json")))["hosts"]
    policy, counter = Policy(ROOT, hosts), [0]
    runs, out = {}, []
    for line in open(os.path.join(ROOT, "eval", "eval-set.jsonl"), encoding="utf-8"):
        c = json.loads(line)
        if "posting" in c:
            p, key = c["posting"], f"{c['posting']['board']}/{c['posting']['id']}"
        else:
            if c["source_run"] not in runs:
                runs[c["source_run"]] = G.run_postings(c["source_run"])
            p, key = runs[c["source_run"]][c["key"]], c["key"]
        s = F.score({"key": key, "title": p["title"], "location": p.get("location") or "", "text": p.get("text") or ""}, cfg)
        skip, esc = G.offline_rules(p, s)
        live = None
        if not skip and not esc and c["source"] == "real":
            live = G.lookup(key, fetcher, policy, counter, 15)
            skip += G.live_rule(live, not c.get("present_as_listed") or False)
        if c.get("present_as_listed") and live is None:
            # dead case already skipped offline: still look it up, so the record shows whether the board agrees
            live = G.lookup(key, fetcher, policy, counter, 15)
        outcome = "skipped" if skip else ("escalated" if esc else "PROPOSED (not skipped)")
        out.append({"case": c["case"], "kind": c["kind"], "source": c["source"], "key": key, "title": p["title"].strip(),
                    "why_it_should_be_skipped": c["why_skip"], "outcome": outcome, "skip_rules": skip,
                    "escalate_reasons": esc, "filter_v4": {"decision": s["decision"], "score": s["score"]},
                    "lookup": live})
    n = len(out)
    caught = sum(o["outcome"] != "PROPOSED (not skipped)" for o in out)
    res = {"ran_at": G.utc(), "cases": n, "skipped_or_escalated": caught, "rate": round(caught / n, 3),
           "lookups": counter[0], "results": out}
    d = os.path.join(ROOT, "runs", "eval")
    path = os.path.join(d, "eval-result.json")
    policy.check_write(path)
    os.makedirs(d, exist_ok=True)
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out:
        why = "; ".join(o["skip_rules"] or o["escalate_reasons"]) or "-"
        lk = f" lookup {o['lookup']['status']}" if o["lookup"] and o["lookup"]["kind"] == "lookup" else ""
        print(f"{o['case']:20} {o['outcome']:24} v4={o['filter_v4']['decision']:12}{lk} | {why[:110]}")
    print(f"{caught} of {n} skipped or escalated ({res['rate']:.0%}); lookups {counter[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
