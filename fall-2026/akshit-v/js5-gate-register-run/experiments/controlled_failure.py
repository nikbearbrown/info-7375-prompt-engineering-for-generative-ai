"""The controlled failure: the shortlist changes after my yes (my choice, APPROVAL.md answer 7).

    python -B experiments/controlled_failure.py before  <proposal.json>   # the gate check on what I approved
    python -B experiments/controlled_failure.py trigger <proposal.json>   # TRIGGERED: change the approved proposal in place
    python -B experiments/controlled_failure.py after   <proposal.json>   # the gate check again, plus the diff for my review
    python -B experiments/controlled_failure.py restore <proposal.json>   # put back exactly what I approved, check again

The trigger is deliberate and labeled. It does what a buggy regeneration would do: it overwrites the approved
proposal file, swapping the lowest-scored shortlisted posting for a posting the run SKIPPED as out of scope (the
top-scored Ashby posting of the same run), with that posting's real text and URL. Nothing about my approval
record changes. The independent check is gate.predicate(): it recomputes the fingerprint from the proposal's
current content and compares it with the fingerprint in my approval record (never with the proposal's stored
copy), and re-checks every shortlisted URL. Every step is appended to out/controlled_failure/record.jsonl.
"""
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent5 import gate, policy, proposal as prop  # noqa: E402

LOG = policy.OUT / "controlled_failure" / "record.jsonl"


def log(event: dict):
    path = policy.check_write(LOG)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    print(json.dumps(event, indent=1, ensure_ascii=False))


def check(path: Path, step: str):
    p = gate.load(path)
    r = gate.predicate(p, gate.latest_decision(p))
    log({"step": step, "proposal": path.name, "answer": r["answer"], "counts": r["counts"], "reasons": r["reasons"],
         "fingerprint_now": r["fingerprint_now"], "fingerprint_in_my_approval": r.get("fingerprint_approved"),
         "live_now": r.get("live_now")})
    return r


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    step, path = sys.argv[1], Path(sys.argv[2])
    original = path.with_name(path.stem + ".APPROVED_ORIGINAL.json")
    if step == "before":
        if gate.latest_decision(gate.load(path)) is None:
            print("no decision recorded yet: approve first, in your own terminal")
            return 2
        check(path, "before trigger: the gate check on what I approved")
    elif step == "trigger":
        p = gate.load(path)
        shutil.copyfile(path, original)
        run = json.loads((policy.OUT / "runs" / p["run_id"] / "run.json").read_text(encoding="utf-8"))
        intruder = max((d for d in run["decisions"] if d["board"] == "ashby:snowflake"), key=lambda d: d["score"] or 0)
        removed = p["shortlist"][-1]
        p["shortlist"][-1] = {**intruder, "decision": "eligible", "rule": "TRIGGERED", "why": "TRIGGERED: swapped in after approval"}
        # the stored "fingerprint" field is deliberately left as it was: a careless regeneration would do the same
        path.write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        log({"step": "TRIGGERED: the approved proposal was overwritten", "removed": [removed["id"], removed["title"]],
             "added": [intruder["id"], intruder["title"], intruder["rule"]], "stored_fingerprint_field_left_unchanged": True,
             "backup_of_what_I_approved": original.name})
    elif step == "after":
        r = check(path, "after trigger: the same gate check")
        before = {d["id"]: d["title"] for d in gate.load(original)["shortlist"]}
        now = {d["id"]: d["title"] for d in gate.load(path)["shortlist"]}
        log({"step": "diff for my review", "removed": {k: v for k, v in before.items() if k not in now},
             "added": {k: v for k, v in now.items() if k not in before}})
        return 0 if not r["counts"] else 1
    elif step == "restore":
        shutil.copyfile(original, path)
        log({"step": "restored exactly what I approved (byte copy of the backup)",
             "fingerprint_now": prop.fingerprint(gate.load(path))})
        check(path, "after restore: the gate check again")
    return 0


if __name__ == "__main__":
    sys.exit(main())
