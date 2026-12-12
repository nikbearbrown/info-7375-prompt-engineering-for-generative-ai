from harness import *
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"
records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}", "score": 80 - n,
            "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [], "flags": []} for n in range(1, 4)]
current = {"records": records, "chosen": {"top": records},
           "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records},
           "filter_version": FV, "profile_sha256": PROFILE,
           "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None, "sha256": None}]}
# P1 at T0: refuse all three, record later hand-edited to full-width year digits (same instant)
p1 = gate.propose(T0, current=current, approvals_root=root); gate.review(p1["folder"], T0)
items = p1["proposal"]["bound"]["target"]["postings"]
gate.decide(p1["folder"], [outcome(p, "refuse") for p in items], confirmation=p1["proposal"]["fingerprint"][:8],
            approver="aravind", now=DECIDED)
d = gate.read_json(p1["folder"] / "decision.json")
for k in ("review_started_at", "decided_at", "expires_at"):
    d[k] = d[k].replace("2026", "２０２６", 1)
(p1["folder"] / "decision.json").unlink(); (p1["folder"] / "decision.json").write_text(json.dumps(d))
# P2 one day later (content changed so the refused postings come back), Aravind defers all three
changed = copy.deepcopy(current)
for k in changed["postings"]:
    changed["postings"][k]["description"] += " FIXTURE: new text."
later = DECIDED + timedelta(days=1)
p2 = gate.propose(later, current=changed, approvals_root=root); gate.review(p2["folder"], later)
items2 = p2["proposal"]["bound"]["target"]["postings"]
gate.decide(p2["folder"], [outcome(p, "defer") for p in items2], confirmation=p2["proposal"]["fingerprint"][:8],
            approver="aravind", now=later + timedelta(minutes=5))
st = gate.statuses(gate.history(root), later + timedelta(hours=1))
show("statuses after a later defer", {k: v["status"] for k, v in st.items()})
waiting, paused = gate.waiting_pool(changed, gate.history(root), later + timedelta(hours=1))
show("waiting (deferred postings should wait again)", [r["_key"] for r in waiting])
tmp.cleanup()
