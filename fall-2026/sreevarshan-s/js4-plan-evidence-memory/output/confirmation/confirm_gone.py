import json, sys, urllib.request
from datetime import datetime, timezone
res = json.load(open(sys.argv[1]))["results"]
LISTS = {"databricks": "https://boards-api.greenhouse.io/v1/boards/databricks/jobs",
         "stripe": "https://boards-api.greenhouse.io/v1/boards/stripe/jobs",
         "spotify": "https://api.lever.co/v0/postings/spotify?mode=json"}
out = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "boards": {}, "rows": []}
for board, url in LISTS.items():
    req = urllib.request.Request(url, headers={"User-Agent": "js4-confirm/0.1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        code, data = r.status, json.loads(r.read())
    jobs = data["jobs"] if isinstance(data, dict) else data
    ids = {str(j["id"]) for j in jobs}
    out["boards"][board] = {"url": url, "http_code": code, "jobs_listed": len(ids)}
    for x in res:
        if x["board"] != board: continue
        listed = x["id"] in ids
        agree = (x["status"] == "live") == listed
        out["rows"].append({"board": board, "id": x["id"], "title": x["title"], "status": x["status"], "in_list": listed, "agree": agree})
json.dump(out, open(sys.argv[2], "w"), indent=2)
for b, v in out["boards"].items(): print(b, v["http_code"], "listed:", v["jobs_listed"])
rows = out["rows"]
print("rows", len(rows), "agree", sum(r["agree"] for r in rows))
for s in ("live", "gone"):
    sub = [r for r in rows if r["status"] == s]
    print(s, len(sub), "in list:", sum(r["in_list"] for r in sub))
for r in rows:
    if not r["agree"]: print("DISAGREE", r)
