"""Trigger the predicted failure (FAILURE-PREDICTION.md): act on a stale yes.

    python3 src/controlled_failure.py trigger --run-id live-20261203   # two changed copies, two use attempts
    python3 src/controlled_failure.py rebuild --run-id live-20261203   # recovery: a fresh proposal for review

trigger: copies the approved proposal twice, each with one DELIBERATE change (labeled in the file),
and runs use.py on each with Smit's original approval. Expected: refused, nothing written.
rebuild: re-evaluates today's postings (live lookups) and writes runs/<run>/recovery/proposal.json
with a new fingerprint. It does NOT approve: Smit reviews it, and only his recorded decision can.
Writes runs/<run>/controlled-failure.json.
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate  # noqa: E402
import use  # noqa: E402

ROOT = gate.ROOT


def trigger(run_id):
    d = os.path.join(ROOT, "runs", run_id)
    t = os.path.join(d, "trigger")
    os.makedirs(t, exist_ok=True)
    with open(os.path.join(d, "proposal.json"), encoding="utf-8") as f:
        original = json.load(f)
    with open(os.path.join(d, "gate-evaluation.json"), encoding="utf-8") as f:
        deferred = next(r for r in json.load(f)["rows"] if r["answer"] == "defer")
    edited = json.loads(json.dumps(original))
    edited["items"][0]["claims"]["pay"] = "$150,000 - $180,000"

    swapped = json.loads(json.dumps(original))
    swapped["items"].append({k: deferred[k] for k in ("board", "id", "title", "url", "claims")})
    # The labels live in the result file, NOT inside the proposals: a label inside a proposal would
    # itself change the fingerprint, and the test would not show that the posting change was caught.
    unchanged = json.loads(json.dumps(original))
    labels = {"proposal-UNCHANGED-copy.json": "CONTROL: an exact copy of the approved proposal (must be allowed)",
              "proposal-EDITED.json": "DELIBERATE: one claim edited after approval (pay 'not stated' -> '$150,000 - $180,000')",
              "proposal-SWAPPED-IN.json": f"DELIBERATE: a deferred posting ({deferred['board']}:{deferred['id']}) added after approval"}
    results = []
    for name, prop in (("proposal-UNCHANGED-copy.json", unchanged), ("proposal-EDITED.json", edited),
                       ("proposal-SWAPPED-IN.json", swapped)):
        path = os.path.join(t, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(prop, f, indent=1, ensure_ascii=False)
        before = sorted(os.listdir(os.path.join(ROOT, "private"))) if os.path.isdir(os.path.join(ROOT, "private")) else []
        rec = use.use(run_id, proposal_path=path)
        after = sorted(os.listdir(os.path.join(ROOT, "private"))) if os.path.isdir(os.path.join(ROOT, "private")) else []
        results.append({"trigger": labels[name], "proposal": os.path.relpath(path, ROOT),
                        "fingerprint_of_this_file": gate.fingerprint(prop),
                        "use_allowed": rec["allowed"], "reasons": rec["reasons"],
                        "private_file_list_unchanged": before == after})
    original_check = gate.verify(run_id)
    out = {"approved_fingerprint": original["fingerprint"], "triggers": results,
           "original_proposal_still_counts": original_check["counts"]}
    with open(os.path.join(d, "controlled-failure.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


def rebuild(run_id):
    """Recovery: build a fresh proposal from today's postings; Smit must review it."""
    d = os.path.join(ROOT, "runs", run_id)
    r = os.path.join(d, "recovery")
    os.makedirs(r, exist_ok=True)
    for f in ("gate-evaluation.json", "proposal.json"):
        shutil.copy(os.path.join(d, f), os.path.join(r, f"first-{f}"))   # keep the first round
    ev = gate.evaluate(run_id)                                            # fresh live lookups
    prop = gate.propose(run_id)
    for f in ("gate-evaluation.json", "proposal.json"):
        shutil.move(os.path.join(d, f), os.path.join(r, f))
        shutil.move(os.path.join(r, f"first-{f}"), os.path.join(d, f))  # the approved proposal stays as it was
    print(json.dumps({"evaluated": ev["evaluated"], "counts": ev["counts"],
                      "items": [f"{i['board']}:{i['id']} {i['title']}" for i in prop["items"]],
                      "fingerprint": prop["fingerprint"], "expires_at": prop["expires_at"]}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["trigger", "rebuild"])
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    {"trigger": trigger, "rebuild": rebuild}[a.cmd](a.run_id)


if __name__ == "__main__":
    main()
