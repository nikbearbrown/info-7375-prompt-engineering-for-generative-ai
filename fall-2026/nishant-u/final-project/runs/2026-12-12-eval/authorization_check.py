"""B8 record (audit, 2026-12-12): run agent5.evaluate.check_authorization over every entry of proposal
f915046f2508 (run 2026-12-12-r7-live), on the posting text built by agent3.filter.make_posting from the r7
raw list bodies. Offline; reads saved files only.

Why this exists: `propose` and `review` do not run the authorization check; only `evaluate` does. This
is a one-off check of the proposal behind approved shortlist d-2026-12-12-02, not a control.

    python runs/2026-12-12-eval/authorization_check.py > runs/2026-12-12-eval/authorization-check-f915046f.json
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent3 import filter as flt  # noqa: E402
from agent5 import evaluate  # noqa: E402

PROPOSAL = ROOT / "approved" / "proposals" / "2026-12-12-r7-live-f915046f2508.json"
DECISION = ROOT / "approved" / "decisions" / "d-2026-12-12-02.json"
RUN = ROOT / "runs" / "2026-12-12-r7-live"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    proposal = json.loads(PROPOSAL.read_text(encoding="utf-8"))
    approved = set(json.loads(DECISION.read_text(encoding="utf-8"))["batch_keys"])
    jobs, bodies = {}, []
    for body in sorted(RUN.glob("W-*/raw/*.body")):
        system, board = body.name.split("-", 1)[1][:-len(".body")].split("-", 1)
        bodies.append({"file": body.relative_to(ROOT).as_posix(), "sha256": sha(body)})
        for job in json.loads(body.read_bytes())["jobs"]:
            jobs[f"{system}:{board}:{job['id']}"] = (system, board, job)
    rows = []
    for e in proposal["entries"]:
        k = e["key"]
        if k not in jobs:
            rows.append({"key": k, "checked": False, "why": "no r7 body text", "in_d02": k in approved})
            continue
        system, board, job = jobs[k]
        hit = evaluate.check_authorization({"text": flt.make_posting(system, board, job)["text"]})
        rows.append({"key": k, "checked": True, "restriction": hit, "in_d02": k in approved})
    print(json.dumps({
        "what": "agent5.evaluate.check_authorization over every entry of proposal f915046f2508",
        "proposal": PROPOSAL.relative_to(ROOT).as_posix(), "proposal_sha256": sha(PROPOSAL),
        "bodies": bodies,
        "entries": len(rows), "checked": sum(r["checked"] for r in rows),
        "restrictions_found": sum(1 for r in rows if r.get("restriction")),
        "approved_d02_checked": sum(1 for r in rows if r["checked"] and r["in_d02"]),
        "rows": rows,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
