import json, collections, re
from pathlib import Path
from job_agent.common.paths import Paths
from job_agent.inputs import load_criteria
from job_agent.watch.boards import greenhouse, ashby
from job_agent.judges import rule
from job_agent.judges.words import salaries_in, strip_html
R = Path("evidence/raw/2026-11-08T234257Z")
crit = load_criteria(Paths().default_resume, Paths().default_profile, Paths())
oa = json.loads((R/"openai_content.json").read_bytes())["jobs"]
print(collections.Counter((j.get("isRemote"), j.get("workplaceType")) for j in oa))
byid = {j["id"]: j for j in oa}
posts = ashby.parse((R/"openai_content.json").read_bytes())
kept = [p for p in posts if rule.judge(p, crit).failed_check is None and rule.judge(p, crit).verdict["status"]=="ok"]
print("openai kept", len(kept))
print(" kept remote combos", collections.Counter((byid[p.id].get("isRemote"), byid[p.id].get("workplaceType")) for p in kept))
print(" kept with salary in text", sum(bool(salaries_in(strip_html(p.content))) for p in kept))
st = json.loads((R/"stripe_content.json").read_bytes())["jobs"]
sp = greenhouse.parse((R/"stripe_content.json").read_bytes())
sk = [p for p in sp if rule.judge(p, crit).failed_check is None and rule.judge(p, crit).verdict["status"]=="ok"]
print("stripe kept", len(sk), "with salary", sum(bool(salaries_in(strip_html(p.content))) for p in sk))
print(" stripe kept locations", [p.location for p in sk][:14])
print(" stripe remote-ish", sum('remote' in p.location.lower() for p in sk))
errs = [p for p in sp+posts if rule.judge(p, crit).verdict["status"]!="ok"]
print("rule errors", len(errs))
# does content contain a pay range with $ ?
import html
ex = sk[0]; t = strip_html(ex.content); m = re.findall(r"\$[\d,]+(?:\s*[-–]\s*\$?[\d,]+)?", t); print(" example $ ranges", m[:3])
# planted value collision check
print("stripe fetched", len(sp))
