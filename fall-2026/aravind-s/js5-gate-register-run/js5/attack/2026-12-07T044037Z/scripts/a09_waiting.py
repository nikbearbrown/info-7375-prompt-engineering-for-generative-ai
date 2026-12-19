from harness import *

def make_current(n_range, score_base=80):
    records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}",
                "score": score_base - n, "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [],
                "flags": []} for n in n_range]
    return {"records": records, "chosen": {"top": records},
            "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records},
            "filter_version": FV, "profile_sha256": PROFILE,
            "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None, "sha256": None}]}

# G2: propose twice before deciding -> the same postings twice; an older approve is usable after a newer refuse
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"; queue = Path(tmp.name) / "queue"
cur = make_current(range(1, 4))
p1 = gate.propose(T0, current=cur, approvals_root=root)
p2 = gate.propose(T0 + timedelta(seconds=1), current=cur, approvals_root=root)
k = lambda p: sorted(gate.posting_key(x) for x in p["proposal"]["bound"]["target"]["postings"])
show("G2 two proposals, same postings?", k(p1) == k(p2))
for p, kind, t in ((p1, "approve", T0 + timedelta(minutes=10)), (p2, "refuse", T0 + timedelta(minutes=20))):
    gate.review(p["folder"], t - timedelta(minutes=5))
    gate.decide(p["folder"], [outcome(x, kind) for x in p["proposal"]["bound"]["target"]["postings"]],
                confirmation=p["proposal"]["fingerprint"][:8], approver="aravind", now=t)
items = p1["proposal"]["bound"]["target"]["postings"]
r = gate.use(p1["folder"], T0 + timedelta(minutes=30), fetch_boards=fake_fetch(items), queue_root=queue)
show("G2 older approve used after newer refuse", (r["status"], sorted(x.name for x in queue.iterdir())))
st = gate.statuses(gate.history(root), T0 + timedelta(minutes=31))
show("G2 statuses (the postings ARE in the queue)", {kk: v["status"] for kk, v in st.items()})
tmp.cleanup()

# G3: intake pause undercount. Waiting postings that fall out of the top 10 vanish from the count.
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"
def top10(cur):
    cur = copy.deepcopy(cur); cur["chosen"]["top"] = sorted(cur["records"], key=lambda r: -r["score"])[:10]; return cur
day1 = top10(make_current(range(1, 11), score_base=80))                 # A: fixture-1..10, scores 70..79
gate.propose(T0, current=day1, approvals_root=root)                    # 5 proposed, 5 listed as waiting
both = make_current(range(1, 11), 80); both_b = make_current(range(11, 21), 120)  # B: fixture-11..20, scores 100..109
merged = {**both, "records": both["records"] + both_b["records"], "postings": {**both["postings"], **both_b["postings"]}}
day2 = top10(merged)
w2, paused2 = gate.waiting_pool(day2, gate.history(root), T0 + timedelta(days=1))
show("G3 day 2: waiting by the gate", (len(w2), paused2, "fixture-6..10 still counted?",
     any(r["_key"].endswith("fixture-6") for r in w2)))
gate.propose(T0 + timedelta(days=1), current=day2, approvals_root=root)  # proposes 5 of B, lists the rest
both_c = make_current(range(21, 31), 160)
merged3 = {**merged, "records": merged["records"] + both_c["records"], "postings": {**merged["postings"], **both_c["postings"]}}
day3 = top10(merged3)
hist = gate.history(root)
on_list = set()
for e in hist:
    on_list.update(gate.posting_key(p) for p in e["proposal"]["bound"]["target"]["postings"])
    on_list.update(e["proposal"]["display"].get("waiting", []))
w3, paused3 = gate.waiting_pool(day3, hist, T0 + timedelta(days=2))
show("G3 day 3: postings proposed or listed as waiting, none decided", len(on_list))
show("G3 day 3: gate's waiting count / paused / new C postings admitted", (len(w3), paused3,
     sum(r["_key"] in {f'ashby:openai:fixture-{n}' for n in range(21, 31)} for r in w3)))
tmp.cleanup()
