"""Write a redacted, publishable summary of the gate's decision log (REGISTER.md, decision records).

    python3 redact.py runs/<UTC>_proposal

- **What stays local:** `state/approvals.jsonl`, `state/tracker.jsonl`, and `runs/*_sitting/sitting.json`
  are personal. They hold the approver's name, typed prefixes, exact decision times, and review times.
- **What this writes:** `runs/<UTC>_redacted/decisions.json`, which keeps only what the evidence needs:
  - the posting key and title (both public)
  - the decision, the item fingerprint, and the proposal fingerprint
  - the sitting id, the decision date (not the time), and the sitting-start verification status
  - what `gate.status` says now
- **What it leaves out:** the name, the typed prefix, the time of day, the review seconds, and the identity note.
"""
import json
import os
import sys

import gate
from policy import Policy
from tracing import Trace, TracingTools

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = ("key", "decision", "fingerprint", "proposal_fingerprint", "run_id", "sitting")


def redact(tools, run_dir, now=gate.utc_now):
    proposal = json.loads(tools.read_text(f"{run_dir}/proposal.json"))
    gate.verify_integrity(proposal)
    titles = {i["key"]: i["material"]["title"] for i in proposal["items"]}
    log = [e for e in gate.read_jsonl(tools, gate.APPROVALS) if e.get("run_id") == proposal["scope"]["run_id"]]
    st = {r["key"]: r for r in gate.status(tools, run_dir, now=now)["rows"]}
    rows = []
    for e in log:
        row = {k: e.get(k) for k in KEEP}
        row["title"] = titles.get(e["key"])
        row["decided_date"] = e.get("decided_utc", "")[:10]
        row["verification_status"] = (e.get("verification") or {}).get("status")
        row["source"] = e.get("source")
        row["authorizes_at_redaction"] = st.get(e["key"], {}).get("authorizes")
        rows.append(row)
    out = {"proposal_run": proposal["scope"]["run_id"], "proposal_fingerprint": proposal["proposal_fingerprint"],
           "redacted_utc": gate.iso(now()), "left_out": ["name", "typed_prefix", "decided time of day", "review_seconds", "identity_note"],
           "decisions": rows,
           "counts": {d: sum(r["decision"] == d for r in rows) for d in ("approve", "refuse", "defer", "revoke")}}
    t = now()
    out_dir = f"runs/{t.strftime('%Y-%m-%dT%H%M%SZ')}_redacted"
    tools.make_run_dir(out_dir)
    tools.write_text(f"{out_dir}/decisions.json", json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False))
    return out_dir, out


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    tools = TracingTools(Policy(root=HERE), Trace())
    out_dir, out = redact(tools, os.path.relpath(os.path.abspath(argv[0]), HERE))
    print(json.dumps({"written": f"{out_dir}/decisions.json", "counts": out["counts"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
