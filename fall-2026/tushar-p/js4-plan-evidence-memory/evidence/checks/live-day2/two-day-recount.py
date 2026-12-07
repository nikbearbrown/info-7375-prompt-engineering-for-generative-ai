import json, sys
from pathlib import Path
src, run, v3p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
v3 = json.loads(v3p.read_bytes())
print("day 1: JS3 raw listings (observed 2026-11-22T04:28:28Z) =", src)
print("day 2: live raw listings + lookups (2026-12-04) =", run)
print("board               day1  day2  new  still  reappeared  absent  gone(404)  lookup_live  unknown(absent, not confirmed)  v3_status_gone  v3_status_unknown")
for prov, tok in (("greenhouse", "stripe"), ("ashby", "notion"), ("ashby", "linear")):
    d1 = {j["id"] for j in json.loads((src / f"raw/{prov}/{tok}/attempt-1.raw").read_bytes())["jobs"]}
    d2 = {j["id"] for j in json.loads((run / f"raw/{prov}/{tok}/attempt-1.raw").read_bytes())["jobs"]}
    absent = d1 - d2
    gone = live = set()
    lk = run / f"lookups/{prov}/{tok}"
    if lk.exists():
        res = {}
        for d in lk.iterdir():
            m = json.loads(sorted(d.glob("attempt-*.meta.json"))[-1].read_bytes())
            body = (d / Path(m["raw_path"]).name).read_bytes() if m.get("raw_path") else b""
            ok200 = m.get("status") == 200 and body and json.loads(body).get("id") == int(d.name)
            res[int(d.name)] = "gone" if m.get("status") == 404 else "live" if ok200 else "unknown"
        gone = {i for i, v in res.items() if v == "gone"}
        live = {i for i, v in res.items() if v == "live"}
    recs = [r for r in v3["postings"].values() if r["provider"] == prov and r["board"] == tok]
    sg = sum(r["status"]["value"] == "gone" for r in recs)
    su = sum(r["status"]["value"] == "unknown" for r in recs)
    print(f"{prov + "/" + tok:<18}{len(d1):>6}{len(d2):>6}{len(d2 - d1):>5}{len(d1 & d2):>7}{0:>12}{len(absent):>8}{len(gone & absent):>11}{len(live & absent):>13}{len(absent - gone - live):>32}{sg:>16}{su:>19}")
print("reappeared is 0 by construction: every day-1 record was imported as live, so nothing was gone/unknown before day 2")
