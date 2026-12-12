from harness import *
import sys
f = Flow(); f.review(); f.decide()
f.queue.mkdir(parents=True)
(f.queue / "queue.v1.json").write_text(json.dumps({"format": "job-agent-queue/1", "version": 1, "previous": None,
    "written_at": "2026-12-07T00:00:00Z", "decision_id": "x", "proposal_id": "x", "fingerprint": "f" * 64,
    "added": [], "postings": []}))
(f.queue / "Queue.v2.json").write_text("{}")   # same name as queue.v2.json on a case-insensitive disk
print("folder", f.folder, flush=True)
r = f.use()
print("returned", r["status"], flush=True)
