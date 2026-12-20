from harness import *
import subprocess, sys

# F1: a planted earlier queue version holding a posting nobody approved is carried into the gate's new version
f = Flow(); f.review(); f.decide()
f.queue.mkdir(parents=True)
planted = {"format": "job-agent-queue/1", "version": 1, "previous": None, "written_at": "2026-12-07T00:00:00Z",
           "decision_id": "d-p-2026-12-06T000000Z", "proposal_id": "p-2026-12-06T000000Z", "fingerprint": "f" * 64,
           "added": ["lever:evil:never-approved"],
           "postings": [posting(99, system="lever", board="evil", id="never-approved", title="Senior Staff Hardware Engineer")]}
(f.queue / "queue.v1.json").write_text(json.dumps(planted))
r = f.use()
v2 = gate.read_json(f.queue / "queue.v2.json")
show("F1 use", (r["status"], f.queue_files()))
show("F1 v2 postings / decision_id / fingerprint", ([gate.posting_key(p) for p in v2["postings"]], v2["decision_id"], v2["fingerprint"][:8]))
f.close()

# F2: a queue file whose version is written with a non-ASCII or zero-padded digit
for odd in ("queue.v２.json", "queue.v02.json", "queue.v٢.json"):
    f = Flow(); f.review(); f.decide()
    f.queue.mkdir(parents=True)
    (f.queue / "queue.v1.json").write_text(json.dumps(dict(planted, postings=[], added=[])))
    (f.queue / odd).write_text("{}")
    try:
        r = f.use(); out = r["status"]
    except Exception as e:
        out = f"CRASH {type(e).__name__}: {e}"
    closed = gate.read_json(f.folder / "closed.json") if (f.folder / "closed.json").exists() else None
    show(f"F2 {odd!r}", (out, "closed by " + str(closed and closed["by"]), f.queue_files(), (f.folder / "queue-written.json").exists()))
    st = gate.statuses(gate.history(f.approvals), DECIDED + timedelta(minutes=20))
    show("F2 statuses after the failed write", {k: v["status"] for k, v in st.items()})
    f.close()

# F4: a malformed previous version
f = Flow(); f.review(); f.decide()
f.queue.mkdir(parents=True); (f.queue / "queue.v1.json").write_text(json.dumps({"format": "x"}))
try:
    r = f.use(); out = r["status"]
except Exception as e:
    out = f"CRASH {type(e).__name__}: {e}"
show("F4 malformed previous version", (out, (f.folder / "closed.json").exists(), f.queue_files()))
f.close()
