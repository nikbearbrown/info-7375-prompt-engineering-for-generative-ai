from harness import *
def make_current(postings_by_n, scores):
    records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}", "score": scores[n],
                "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [], "flags": []} for n in postings_by_n]
    return {"records": records, "chosen": {"top": records}, "postings": dict((r["_key"], postings_by_n[int(r["id"].split("-")[1])]) for r in records),
            "filter_version": FV, "profile_sha256": PROFILE,
            "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None, "sha256": None}]}
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"; queue = Path(tmp.name) / "queue"
X = posting(1)
cur1 = make_current({1: X}, {1: 80})
p1 = gate.propose(T0, current=cur1, approvals_root=root); gate.review(p1["folder"], T0)
gate.decide(p1["folder"], [outcome(X)], confirmation=p1["proposal"]["fingerprint"][:8], approver="aravind", now=DECIDED)
gate.use(p1["folder"], DECIDED + timedelta(minutes=5), fetch_boards=fake_fetch([X]), queue_root=queue)
# the next day X's text changes (clearance now required); Y is new on the same board
X_new = dict(X, description=X["description"] + " Requires U.S. citizenship and an active TS/SCI clearance.")
Y = posting(2)
cur2 = make_current({1: X_new, 2: Y}, {1: 80, 2: 75})
t2 = T0 + timedelta(days=1)
p2 = gate.propose(t2, current=cur2, approvals_root=root)
show("day 2 proposal (X changed; is it shown again?)", [gate.posting_key(p) for p in p2["proposal"]["bound"]["target"]["postings"]])
gate.review(p2["folder"], t2)
gate.decide(p2["folder"], [outcome(Y)], confirmation=p2["proposal"]["fingerprint"][:8], approver="aravind", now=t2 + timedelta(minutes=5))
r = gate.use(p2["folder"], t2 + timedelta(minutes=10), fetch_boards=fake_fetch([X_new, Y]), queue_root=queue)
v2 = gate.read_json(queue / "queue.v2.json")
x_in_v2 = [p for p in v2["postings"] if p["id"] == "fixture-1"][0]
show("use 2", (r["status"], [gate.posting_key(p) for p in v2["postings"]]))
show("X in queue.v2 has the OLD text (fresh fetch at this use had the new text)", "TS/SCI" not in x_in_v2["description"])
# and if X disappears entirely, a later version still lists it
Z = posting(3); cur3 = make_current({2: Y, 3: Z}, {2: 75, 3: 70}); t3 = T0 + timedelta(days=2)
p3 = gate.propose(t3, current=cur3, approvals_root=root); gate.review(p3["folder"], t3)
gate.decide(p3["folder"], [outcome(Z)], confirmation=p3["proposal"]["fingerprint"][:8], approver="aravind", now=t3 + timedelta(minutes=5))
gate.use(p3["folder"], t3 + timedelta(minutes=10), fetch_boards=fake_fetch([Y, Z]), queue_root=queue)
v3 = gate.read_json(queue / "queue.v3.json")
show("queue.v3 written after X vanished from the board still lists X", [gate.posting_key(p) for p in v3["postings"]])
tmp.cleanup()
