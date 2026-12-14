"""JS5: a changed shortlist cannot ride an old yes (APPROVAL.md section 2). SEEDED, under out/seeded/fingerprint/.
Copies the approved proposal, changes ONE posting's score by one point, and asks the gate about the changed copy using the real
approvals. The gate must refuse before any network request, because the approval is for a different fingerprint.

    /usr/bin/python3 -B scripts/js5_fingerprint_demo.py --run 2026-12-10
"""
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import pause  # noqa: E402
from jsagent import gate  # noqa: E402


def main():
    pause.refuse_if_paused(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    out = ROOT / "out" / "seeded" / "fingerprint"
    if out.exists():
        sys.exit(f"refused: {out} exists")
    out.mkdir(parents=True)
    p = json.loads((ROOT / "out" / a.run / "proposal.json").read_text())
    q = copy.deepcopy(p)
    item = q["shortlist"][-1]
    before = item["score"]
    item["score"] = before + 1
    q["SEEDED"] = f"one posting changed: {item['key']} score {before} -> {item['score']}"
    (out / "changed_proposal.json").write_text(json.dumps(q, indent=1, sort_keys=True) + "\n")
    summary = {"SEEDED": True, "changed": q["SEEDED"], "approved_fingerprint": gate.fingerprint(p),
               "changed_fingerprint": gate.fingerprint(q)}
    (out / "fingerprints.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "js5_gate.py"), "--run", a.run, "--proposal",
                    str(out / "changed_proposal.json"), "--approvals", str(ROOT / "out" / a.run / "approvals.jsonl"),
                    "--out-dir", str(out)], check=False)


if __name__ == "__main__":
    main()
