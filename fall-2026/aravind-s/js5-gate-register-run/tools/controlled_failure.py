"""JS5's controlled failure, triggered on purpose (js5/CONTROLLED-FAILURE.md; packet/plan.md, step 7).

Aravind's locked prediction: after a real use, someone adds by hand a posting he never approved to Jane's queue; the
gate will not notice because it has finished; the independent checker fails the queue check and names the posting.

What this script does, in a temporary copy of the committed records (the repo is never touched, and his decision
records are not copied into it):
  1. copies the used proposal's folder, its fresh fetch, Jane's queue, FILTER.md, Jane's profile and boards.json;
  2. runs the independent checker (tools/check_approval.py) on the copy: the baseline;
  3. the failure: adds to queue.v1.json, by hand, the posting he DEFERRED in the same proposal, in both `postings` and
     `added`; same decision, same fingerprint. A forger who also edited decision.json would pass the checker (the
     outside review of 2026-12-09, finding 2), so this triggers only the failure the prediction named;
  4. asks the gate what it knows now: its status report, which counts what its decisions put in the queue;
  5. runs the independent checker again;
  6. calls the gate's own queue check (APPROVAL.md Section 4, step 8), the one a later `use` runs before closing a
     decision. It is called directly: no new decision is made, so nobody's yes is used or forged;
  7. the mechanical part of the recovery: restores queue.v1.json from the committed file and runs the checker again.
     The reviewed recovery, what changes because of this, is Aravind's and is recorded in CONTROLLED-FAILURE.md.

Usage (from the repo root):  python3 tools/controlled_failure.py [proposal id]
It prints the record; nothing is written in the repo.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from job_agent import approval as gate  # noqa: E402

DEFAULT = "p-2026-12-08T215854Z"


def checker(repo: Path, folder: Path) -> tuple:
    done = subprocess.run([sys.executable, str(REPO / "tools" / "check_approval.py"), str(folder), "--repo",
                           str(repo), "--queue", str(repo / "js5" / "queue")], capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr).replace(str(repo), "<copy>").rstrip()


def main(argv=None) -> int:
    proposal_id = (argv or sys.argv[1:] or [DEFAULT])[0]
    source = REPO / "js5" / "approvals" / proposal_id
    closed = gate.read_json(source / "closed.json")
    proposal, decision = gate.read_json(source / "proposal.json"), gate.read_json(source / "decision.json")
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        folder = repo / "js5" / "approvals" / proposal_id
        shutil.copytree(source, folder)
        shutil.copytree(REPO / closed["fresh_run"], repo / closed["fresh_run"])
        shutil.copytree(REPO / "js5" / "queue", repo / "js5" / "queue")
        (repo / "persona").mkdir()
        for name in ("FILTER.md", "boards.json", "persona/jane-doe.json"):
            shutil.copy(REPO / name, repo / name)
        queue = repo / "js5" / "queue" / "queue.v1.json"

        code, said = checker(repo, folder)
        out += ["## 1. Baseline: the independent checker on the untouched copy", "", f"exit {code}", "", "```text",
                said, "```", ""]

        deferred = [p for p in proposal["bound"]["target"]["postings"]
                    if next(o["outcome"] for o in decision["outcomes"] if gate.posting_key(o) == gate.posting_key(p))
                    != "approve"]
        forged = deferred[0]
        data = json.loads(queue.read_text(encoding="utf-8"))
        data["postings"].append(forged)
        data["added"].append(gate.posting_key(forged))
        queue.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        outcome = next(o for o in decision["outcomes"] if gate.posting_key(o) == gate.posting_key(forged))
        out += ["## 2. The failure", "",
                f"Added by hand to `queue.v1.json`, in `postings` and in `added`: {gate.posting_key(forged)}, "
                f"\"{forged['title']}\". In decision {decision['decision_id']} its outcome is "
                f"**{outcome['outcome']}** (\"{outcome['reason']}\"), not approve. The queue now holds "
                f"{len(data['postings'])} postings.", ""]

        now = datetime.now(timezone.utc).replace(microsecond=0)
        report = gate.status_report(gate.history(repo / "js5" / "approvals"), now)
        queued = sorted(report["postings_by_status"].get("queued", []))
        out += ["## 3. What the gate knows now", "",
                f"Its status report counts {len(queued)} postings in the queue, from its own decision records; it "
                "does not read the queue file after writing it, so the added posting is not in its count.", ""]

        code, said = checker(repo, folder)
        out += ["## 4. The independent checker after the failure", "", f"exit {code}", "", "```text", said, "```",
                ""]

        problems = gate.queue_problems(repo / "js5" / "queue", repo / "js5" / "approvals",
                                       {"decision_id": "none: the check is called directly, no new decision"},
                                       {"bound": {"target": {"postings": []}}})
        out += ["## 5. What a later use would do: the gate's own queue check (Section 4, step 8)", "",
                "Called directly, as a later `use` calls it before closing any new decision:", ""]
        out += [f"- {p}" for p in problems] or ["- no problem found"]
        out += ["", "A later use would therefore be refused before its decision is closed, and nothing would be "
                "written." if problems else "A later use would not notice.", ""]

        shutil.copy(REPO / "js5" / "queue" / "queue.v1.json", queue)
        code, said = checker(repo, folder)
        out += ["## 6. The mechanical recovery: queue.v1.json restored from the committed file", "",
                f"exit {code}", "", "```text", said, "```", ""]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
