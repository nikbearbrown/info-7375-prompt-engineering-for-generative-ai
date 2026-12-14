"""Show what happens to Aditya's REAL approval when the proposal changes (APPROVAL.md §2 demonstration).
Works on in-memory copies; the real proposal and approval files are only read. Writes runs/<run>/gate-demo.json.
Usage: python3 gate_demo.py runs/<run>/proposal-batch1.json runs/<fresh-listing-run>
"""
import copy
import datetime as dt
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate  # noqa: E402

pp = pathlib.Path(sys.argv[1]).resolve()
p = json.loads(pp.read_text())
a = json.loads((HERE / "approvals" / f"{p['fingerprint']}.json").read_text())
live = {i for x in json.loads((pathlib.Path(sys.argv[2]) / "listing.json").read_text())["boards"].values() if x.get("ok") for i in x["ids"]}
now = dt.datetime.fromisoformat(a["approved_at"]) + dt.timedelta(minutes=5)
cases = {}
cases["unchanged"] = (p, now)
t = copy.deepcopy(p); t["items"][2]["title"] += " (Senior)"; cases["one posting's title changed"] = (t, now)
t = copy.deepcopy(p); t["items"][0]["checks"]["sponsorship"] = "no"; cases["one posting's sponsorship check changed"] = (t, now)
t = copy.deepcopy(p); t["items"].pop(); cases["one posting removed"] = (t, now)
t = copy.deepcopy(p); t["items"].append({**p["items"][0], "id": "greenhouse/stripe:1"}); cases["one posting added"] = (t, now)
cases["unchanged, but 49 h later"] = (p, now + dt.timedelta(hours=49))
out = {}
for name, (q, when) in cases.items():
    r = gate.verify(q, a, now=when, live_ids=live, allowed_boards={"greenhouse/stripe", "greenhouse/anthropic", "ashby/openai", "ashby/notion", "lever/palantir"})
    out[name] = {"fingerprint_now": gate.fingerprint(q["scope"], q["items"])[:16], "answer": r["answer"], "reasons": r["reasons"]}
    print(f"{name:42} fp {out[name]['fingerprint_now']}  -> {r['answer']:8} {r['reasons'][:1]}")
(pp.parent / "gate-demo.json").write_text(json.dumps({"approval": str((HERE / 'approvals' / (p['fingerprint'] + '.json')).relative_to(HERE)),
                                                      "approved_fingerprint": a["fingerprint"][:16], "cases": out}, indent=1))
