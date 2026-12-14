import json, collections, re
from pathlib import Path
from job_agent.common.paths import Paths
from job_agent.inputs import load_criteria
from job_agent.watch.boards import greenhouse, ashby
from job_agent.judges import rule
R = Path("evidence/raw/2026-11-08T234257Z")
p = Paths()
crit = load_criteria(p.default_resume, p.default_profile, p)
for name, ad in [("stripe", greenhouse), ("openai", ashby)]:
    raw = json.loads((R/f"{name}_content.json").read_bytes())
    jobs = raw["jobs"]
    ids = [j["id"] for j in jobs]
    print(name, "jobs", len(jobs), "unique", len(set(ids)), "meta", raw.get("meta"))
    print("  job keys:", sorted(jobs[0].keys()))
    posts = ad.parse((R/f"{name}_content.json").read_bytes())
    res = [rule.judge(x, crit) for x in posts]
    kept = [r for r in res if r.verdict.get("verdict") == "relevant" or r.verdict.get("relevant") is True]
    print("  verdict sample keys", list(res[0].verdict.keys()))
    c = collections.Counter(r.failed_check for r in res); print("  failed_check counts", c)
    if name == "openai":
        print("  isListed", collections.Counter(j.get("isListed") for j in jobs))
        print("  compensation key present", sum("compensation" in j for j in jobs))
        print("  workplaceType", collections.Counter(j.get("workplaceType") for j in jobs))
        print("  isRemote", collections.Counter(j.get("isRemote") for j in jobs))
