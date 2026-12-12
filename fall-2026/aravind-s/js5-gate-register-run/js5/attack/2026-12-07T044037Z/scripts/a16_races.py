from harness import *
# revoke lands between use's check and its close
f = Flow(); f.review(); f.decide()
def revoke_now():
    gate.revoke(f.folder, reason="FIXTURE race", approver="aravind", now=DECIDED + timedelta(minutes=9))
r = gate.use(f.folder, DECIDED + timedelta(minutes=10), fetch_boards=fake_fetch(f.postings), queue_root=f.queue, pause_before_close=revoke_now)
show("revoke inside use's pause", (r["status"], r["why"], f.queue_files(), gate.read_json(f.folder / "closed.json")["by"]))
f.close()
# a second use that sees a change lands between the first use's check and close
f = Flow(); f.review(); f.decide()
changed = [dict(f.postings[0], description="changed")] + f.postings[1:]
def other_use():
    gate.use(f.folder, DECIDED + timedelta(minutes=10, seconds=1), fetch_boards=fake_fetch(changed), queue_root=f.queue)
r = gate.use(f.folder, DECIDED + timedelta(minutes=10), fetch_boards=fake_fetch(f.postings), queue_root=f.queue, pause_before_close=other_use)
show("cancel inside use's pause", (r["status"], f.queue_files(), gate.read_json(f.folder / "closed.json")["by"]))
f.close()
# REVIEW.md edited after review -> decide refused; decide with a clock before review -> refused
f = Flow(); f.review(T0)
try:
    f.decide(now=T0 - timedelta(minutes=1)); out = "recorded"
except Refused as e:
    out = "refused: " + str(e)[:90]
show("decide dated before the review", out); f.close()
