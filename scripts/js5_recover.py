"""JS5: the reviewed recovery after a refused release (FAILURE.md section 1). Builds a recovery proposal from the refused one:
every posting the gate found gone is moved to "skipped" (dead at release), and the rest stay as they were. The new proposal has a
new fingerprint, so the old approval cannot carry over; it is released only after the owner reviews and approves it.

    /usr/bin/python3 -B scripts/js5_recover.py --run 2026-12-10 --gate-log out/seeded/stale/gate_log.jsonl --out-dir out/seeded/stale
"""
import argparse
import copy
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import pause  # noqa: E402
from jsagent import gate  # noqa: E402


def main():
    pause.refuse_if_paused(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--gate-log", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    target = out / "recovery_proposal.json"
    if target.exists():
        sys.exit(f"refused: {target} exists")
    refusal = [json.loads(l) for l in Path(a.gate_log).read_text().splitlines()][-1]
    if refusal["answer"] != "refuse":
        sys.exit("the last gate answer was not a refusal; nothing to recover from")
    gone = [k for k, v in refusal["per_posting"].items() if v == "gone"]
    p = json.loads((ROOT / "out" / a.run / "proposal.json").read_text())
    q = copy.deepcopy(p)
    keep = [i for i in q["shortlist"] if i["key"] not in gone]
    for i in q["shortlist"]:
        if i["key"] in gone:
            q["skipped"].append({k: i[k] for k in ("key", "title", "location", "url", "score")} |
                                {"reason": f"dead at release: the gate refused on {refusal['at']} (404)"})
    keys = [i["key"] for i in keep]
    q.update(shortlist=keep, review=keys[:q["budget"]], next_review=keys[q["budget"]:],
             created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
             recovered_from=gate.fingerprint(p), SEEDED="recovery from the SEEDED stale-approval trigger (FAILURE.md)")
    target.write_text(json.dumps(q, indent=1, sort_keys=True) + "\n")
    # the approvals so far (the old yes) come along, so the gate can show the old yes does not carry over
    if not (out / "approvals.jsonl").exists():
        shutil.copy(ROOT / "out" / a.run / "approvals.jsonl", out / "approvals.jsonl")
    print(json.dumps({"removed": gone, "recovery_fingerprint": gate.fingerprint(q), "review": len(q["review"])}, indent=1))


if __name__ == "__main__":
    main()
