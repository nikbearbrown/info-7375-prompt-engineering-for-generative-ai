"""Trigger the failure predicted in CONTROLLED-FAILURE.md (committed 7a1e0f83, before any code).
1. Build a proposal from the SAVED JS4 collection of 2026-12-06 (REPLAYED, stale on purpose).
2. Write a TEST approval for it (channel 'test': never a human decision; stored under runs/, not approvals/).
3. Act on it now: fetch a FRESH live listing and run the gate. Expected: refuse, naming dead postings.
Usage: python3 controlled_failure.py
"""
import datetime as dt
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent5  # noqa: E402
import gate  # noqa: E402
from jobwatch2 import ats  # noqa: E402

J4 = HERE.parent / "js4-plan-evidence-memory" / "runs" / "20261207T033102Z"
ATTEMPT = 2 if "--full" in sys.argv else 1
out = HERE / "runs" / f"controlled-failure-attempt{ATTEMPT}"
out.mkdir(parents=True, exist_ok=True)
listing = {"fetched_at": "2026-12-07T03:31:02Z", "label": "REPLAYED: JS4 live collection of 2026-12-06, stale on purpose",
           "boards": {}}
for f in sorted((J4 / "raw").iterdir()):
    b = f.stem.replace("__", "/")
    body = f.read_bytes()
    listing["boards"][b] = {"ok": True, "raw": str(pathlib.Path("..") / ".." / ".." / "js4-plan-evidence-memory" / "runs" /
                                                 "20261207T033102Z" / "raw" / f.name),
                            "sha256": hashlib.sha256(body).hexdigest(),
                            "ids": [f"{b}:{p['id']}" for p in ats.parse(b.split('/')[0], body)]}
(out / "listing.json").write_text(json.dumps(listing, indent=1))
# stale proposal: everything the agent would have proposed from the Dec 6 collection, against JS4's Dec 1 baseline
day1 = {"postings": {}}
for k in json.loads((HERE / "inputs" / "js4-memory-v3.json").read_text())["postings"].items():
    if k[1].get("seeded"):
        day1["postings"][k[0]] = k[1]
(out / "baseline-dec1.json").write_text(json.dumps(day1))
created = dt.datetime(2026, 12, 7, 3, 31, 2, tzinfo=dt.timezone.utc) if "--as-of-dec6" in sys.argv else dt.datetime.now(dt.timezone.utc)
# attempt 1: only postings NEW on Dec 6 (vs the Dec 1 baseline) -> 7 items, all still live (prediction not triggered)
# attempt 2 (--full): the FULL Dec 6 shortlist (no baseline), every batch of 10, nothing cherry-picked
paths, summary = agent5.propose(out, label="REPLAYED-STALE", memory=None if ATTEMPT == 2 else out / "baseline-dec1.json",
                                created=created)
fresh = agent5.collect(keep_raw=False)
live = {i for x in json.loads((fresh / "listing.json").read_text())["boards"].values() if x.get("ok") for i in x["ids"]}
batches_out = []
for path in paths:
    p = json.loads(path.read_text())
    test_approval = {"fingerprint": p["fingerprint"], "approver": "Aditya Hasija", "channel": "test",
                     "approved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                     "verbatim": "TEST APPROVAL written by controlled_failure.py - NOT a human decision",
                     "items": {it["id"]: "approve" for it in p["items"]}}
    r = gate.verify(p, test_approval, now=dt.datetime.now(dt.timezone.utc), live_ids=live, allowed_boards=set(agent5.BOARDS))
    liveness = {it["id"]: ("live" if it["id"] in live else "DEAD") for it in p["items"]}
    batches_out.append({"proposal": str(path.relative_to(HERE)), "items": len(p["items"]), "gate": r,
                        "dead": {i: next(it["title"] for it in p["items"] if it["id"] == i) for i, v in liveness.items() if v == "DEAD"}})
res = {"attempt": ATTEMPT, "fresh_listing": str(fresh.relative_to(HERE)), "batches": batches_out,
       "total_items": sum(b["items"] for b in batches_out), "total_dead": sum(len(b["dead"]) for b in batches_out)}
(out / "result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(f"attempt {ATTEMPT}: {len(paths)} batches, {res['total_items']} items, {res['total_dead']} dead; fresh {fresh.name}")
for b in batches_out:
    print(" ", b["proposal"], "->", b["gate"]["answer"], "| dead:", b["dead"])
    for x in b["gate"]["reasons"]:
        print("     reason:", x[:160])
sys.exit(0)
p = None
test_approval = {"fingerprint": p["fingerprint"], "approver": "Aditya Hasija", "channel": "test",
                 "approved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                 "verbatim": "TEST APPROVAL written by controlled_failure.py - NOT a human decision",
                 "items": {it["id"]: "approve" for it in p["items"]}}
(out / "TEST-approval.json").write_text(json.dumps(test_approval, indent=1))
fresh = agent5.collect(keep_raw=False)
live = {i for x in json.loads((fresh / "listing.json").read_text())["boards"].values() if x.get("ok") for i in x["ids"]}
r = gate.verify(p, test_approval, now=dt.datetime.now(dt.timezone.utc), live_ids=live, allowed_boards=set(agent5.BOARDS))
# the liveness check in isolation (independent of the approval's other faults), item by item
liveness = {it["id"]: ("live" if it["id"] in live else "DEAD") for it in p["items"]}
res = {"stale_proposal": str(paths[0].relative_to(HERE)), "proposal_items": len(p["items"]),
       "fresh_listing": str(fresh.relative_to(HERE)), "gate": r, "liveness_by_item": liveness,
       "dead": [i for i, v in liveness.items() if v == "DEAD"],
       "titles": {it["id"]: it["title"] for it in p["items"]}}
(out / "result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(f"stale proposal: {len(p['items'])} items; fresh listing {fresh.name}")
print("gate answer:", r["answer"])
for x in r["reasons"]:
    print("  reason:", x)
for i, v in liveness.items():
    print(f"  {v:5} {res['titles'][i]}  ({i})")
