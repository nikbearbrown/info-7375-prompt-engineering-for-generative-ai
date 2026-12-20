from harness import *
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"
records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}", "score": 80 - n,
            "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [], "flags": []} for n in range(1, 4)]
current = {"records": records, "chosen": {"top": records},
           "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records},
           "filter_version": FV, "profile_sha256": PROFILE,
           "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None, "sha256": None}]}
def run(t, kind, forge=False):
    p = gate.propose(t, current=current, approvals_root=root); gate.review(p["folder"], t)
    items = p["proposal"]["bound"]["target"]["postings"]
    gate.decide(p["folder"], [outcome(x, kind) for x in items], confirmation=p["proposal"]["fingerprint"][:8],
                approver="aravind", now=t + timedelta(minutes=5))
    if forge:
        d = gate.read_json(p["folder"] / "decision.json")
        for k in ("review_started_at", "decided_at", "expires_at"):
            d[k] = d[k].replace("2026", "２０２６", 1)
        (p["folder"] / "decision.json").unlink(); (p["folder"] / "decision.json").write_text(json.dumps(d))
        assert gate.decision_problems(d, p["proposal"]) == []
    return p
run(T0, "defer", forge=True)                     # older record, year written in full-width digits
run(T0 + timedelta(days=1), "refuse")            # newer record: I refuse all three, content unchanged
now = T0 + timedelta(days=1, hours=2)
st = gate.statuses(gate.history(root), now)
show("statuses", {k: v["status"] for k, v in st.items()})
p3 = gate.propose(now, current=current, approvals_root=root)
show("third proposal re-proposes the refused, unchanged postings",
     sorted(gate.posting_key(x) for x in p3["proposal"]["bound"]["target"]["postings"]) if p3["proposal"] else None)
tmp.cleanup()
