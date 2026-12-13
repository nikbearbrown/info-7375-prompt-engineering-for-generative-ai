"""APPROVAL.md section 3: what happens when one posting changes. No network, no model.

    python3 scripts/fingerprint_demo.py out/proposals/<id>.json

Works on a DEMO COPY of a real proposal (escalated items dropped so only the fingerprint is under test)
and a DEMO approval record whose approver is a test fixture. NOT a real approval; nothing is written
outside out/demo/. Each step changes one thing and shows which predicate stops the old yes.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5 import gate  # noqa: E402
from js5.common import config, dumps, iso, load_json, make_policy, stamp, utcnow  # noqa: E402
from js5.fingerprint import fingerprint  # noqa: E402

DEMO = "DEMO approver (test fixture, not a person)"


def main(path):
    now = utcnow()
    real = load_json(path)
    base = copy.deepcopy(real)
    base["items"] = [i for i in base["items"] if i["eligibility"] != "escalate"]
    base["fingerprint"] = fingerprint(base)
    owners = dict(config("owners"), approvers=[DEMO])
    gate_cfg = config("gate")
    rec = {"record_id": "DEMO", "decision": "approve", "by": DEMO, "fingerprint": base["fingerprint"],
           "items_reviewed": sorted(i["uid"] for i in base["items"])}
    live = lambda p: {i["uid"]: {"status": "live", "changed": []} for i in p["items"]}  # noqa: E731
    steps = []

    def step(name, p):
        res = gate.check_approval(rec, p, owners, gate_cfg, now, live(p), revoked=set())
        steps.append({"step": name, "fingerprint": fingerprint(p), "approval_counts": res["counts"], "failed": res["failed"]})

    step("0. the DEMO copy as approved", base)
    one = copy.deepcopy(base)
    one["items"][0]["title"] = one["items"][0]["title"] + " II"
    step(f"1. one posting's title changed ({base['items'][0]['uid']}: +' II')", one)
    txt = copy.deepcopy(base)
    txt["items"][1]["text_sha256"] = ("0" if txt["items"][1]["text_sha256"][0] != "0" else "1") + txt["items"][1]["text_sha256"][1:]
    step(f"2. one posting's text changed (first hex digit of {base['items'][1]['uid']}'s text sha256)", txt)
    swap = copy.deepcopy(base)
    gone = swap["items"].pop()
    step(f"3. one posting removed ({gone['uid']})", swap)
    same = copy.deepcopy(base)
    same["items"][0]["score"] = 99
    same["items"][0]["liveness_t0"]["checked_utc"] = "2030-01-01T00:00:00+00:00"
    step("4. only how it was found changed (score, liveness time): not in the fingerprint", same)
    out = {"run_utc": iso(now), "label": "DEMO (copy of a real proposal, test-fixture approver; not an approval)",
           "source_proposal": os.path.relpath(path, HERE), "source_fingerprint": real["fingerprint"],
           "demo_base_fingerprint": base["fingerprint"], "steps": steps}
    dest = os.path.join(HERE, "out", "demo", f"fingerprint-demo-{stamp(now)}.json")
    make_policy().write_bytes(dest, dumps(out))
    for s in steps:
        print(f"{s['step']}\n   fingerprint {s['fingerprint'][:16]}…  old approval counts: {s['approval_counts']}  "
              f"failed: {list(s['failed']) or '-'}")
    print("saved", os.path.relpath(dest, HERE))


if __name__ == "__main__":
    main(sys.argv[1])
