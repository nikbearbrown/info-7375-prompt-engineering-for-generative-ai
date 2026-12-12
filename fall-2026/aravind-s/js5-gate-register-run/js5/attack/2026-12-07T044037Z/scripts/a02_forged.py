from harness import *
import shutil

# A1: future-dated decision (no review ever happened: no REVIEW.md, no review.json)
f = Flow()
d = f.good_decision(review_started_at="9999-12-29T00:00:00Z", decided_at="9999-12-30T00:00:00Z",
                    expires_at="9999-12-31T00:00:00Z", review_page_sha256="0" * 64)
f.write_decision(d)
use_at = datetime(2027, 6, 1, tzinfo=timezone.utc)  # six months after the proposal
r = f.use(now=use_at)
show("A1 future-dated, never reviewed, used 6 months later", (r["status"], r.get("approved"), f.queue_files()))
show("A1 folder files", f.files())
f.close()

# A2: decision dated before the proposal even existed, no review files, window still open at use
f = Flow(now=T0)
d = f.good_decision(review_started_at="2026-12-07T22:00:00Z", decided_at="2026-12-07T22:00:00Z",
                    expires_at="2026-12-08T22:00:00Z")
f.write_decision(d)
r = f.use(now=T0 + timedelta(hours=1))
show("A2 decided 1h before the proposal was created, no review", (r["status"], f.queue_files()))
f.close()

# A3: replay by copying a used decision's folder under a new proposal-id-shaped name in the same root
f = Flow(); f.review(); f.decide()
r1 = f.use()
copy_folder = f.approvals / "p-2026-12-08T000000Z"
copy_folder.mkdir()
for name in ("proposal.json", "decision.json"):
    shutil.copy(f.folder / name, copy_folder / name)
r2 = gate.use(copy_folder, DECIDED + timedelta(minutes=30), fetch_boards=fake_fetch(f.postings), queue_root=f.queue)
show("A3 first use", r1["status"])
show("A3 replay from copied folder", (r2["status"], r2.get("approved"), f.queue_files()))
q2 = gate.read_json(f.queue / "queue.v2.json")
show("A3 v2 decision_id/added", (q2["decision_id"], q2["added"], len(q2["postings"])))
# replay after Aravind rolled back the queue by hand (deleted v1 and v2): the postings come back
for p in f.queue.iterdir(): p.unlink()
copy2 = f.approvals / "p-2026-12-08T000001Z"; copy2.mkdir()
for name in ("proposal.json", "decision.json"):
    shutil.copy(f.folder / name, copy2 / name)
r3 = gate.use(copy2, DECIDED + timedelta(minutes=40), fetch_boards=fake_fetch(f.postings), queue_root=f.queue)
show("A3b replay after hand rollback", (r3["status"], f.queue_files(),
      gate.read_json(f.queue / "queue.v1.json")["added"]))
f.close()
