"""JS5 fingerprint demo: a changed shortlist cannot ride on an old yes.

Uses a DEMO proposal built from two SEEDED evaluation postings (seed-07 and
seed-08 in eval/set.json, both labelled "fit" by Lavanya), so that the
items themselves pass the gate and the only thing being tested is the
binding between a real human approval and the exact proposal.

    python3 -B demos/fingerprint_change.py prepare
        writes out/fingerprint-demo/demo-items.json and builds
        out/fingerprint-demo/demo-proposal.json with the gate's own
        `propose` command.

    python3 -B -m agent.approval approve \
        --proposal out/fingerprint-demo/demo-proposal.json \
        --approver "Lavanya R" --dir out/fingerprint-demo/approvals
        (Lavanya, at a real terminal: the only step a person does.)

    python3 -B demos/fingerprint_change.py change
        runs the gate on the unchanged proposal (expected: approve), then
        changes ONE word in ONE posting's description (SEEDED edit) and runs
        the gate again with the changed postings as the current state
        (expected: not yet, naming the posting and the field). Writes
        out/fingerprint-demo/check-unchanged.json, changed-items.json,
        check-changed.json.

No network, no Claude.
"""

import copy
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out/fingerprint-demo"
SEEDS = ("seed-07", "seed-08")
OLD_WORD, NEW_WORD = "new graduates", "experienced engineers"


def _gate(*args):
    r = subprocess.run([sys.executable, "-B", "-m", "agent.approval", *args],
                       cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def prepare():
    seeds = {e["id"]: e for e in json.loads((ROOT / "eval/set.json").read_text())}
    items = []
    for sid in SEEDS:
        p = seeds[sid]["posting"]
        sponsor = [s.strip() + "." for s in p["text"].split(".")
                   if "sponsor" in s.lower()]
        items.append({"company": "SEEDED demo", "title": p["title"],
                      "url": f"seeded://eval/{sid}",
                      "location": "; ".join(p["locations"]),
                      "employment_type": None, "status": "open",
                      "authorization_text": " ".join(sponsor),
                      "description": p["text"],
                      "reason": f"SEEDED: {sid} from eval/set.json, "
                                "labelled fit by Lavanya"})
    src = {"_label": "DEMO, SEEDED postings; not a real search",
           "scope": {"boards": ["seeded/demo"], "search_date": "2026-12-13",
                     "persona": "Priya Nair (fictional)"},
           "items": items}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "demo-items.json").write_text(json.dumps(src, indent=1) + "\n")
    code, text = _gate("propose", "--from", "out/fingerprint-demo/demo-items.json",
                       "--out", "out/fingerprint-demo/demo-proposal.json")
    print(text.strip())
    return code


def change():
    prop = json.loads((OUT / "demo-proposal.json").read_text())
    approvals = sorted((OUT / "approvals").glob("*.json"))
    if not approvals:
        raise SystemExit("no approval yet: Lavanya approves at a terminal first")
    code0, out0 = _gate("check", "--proposal", "out/fingerprint-demo/demo-proposal.json",
                        "--dir", "out/fingerprint-demo/approvals")
    (OUT / "check-unchanged.json").write_text(out0)
    changed = copy.deepcopy(prop["shortlist"])
    assert OLD_WORD in changed[1]["description"]
    changed[1]["description"] = changed[1]["description"].replace(
        OLD_WORD, NEW_WORD, 1)
    (OUT / "changed-items.json").write_text(json.dumps(
        {"_label": f"SEEDED edit: posting 2, '{OLD_WORD}' -> '{NEW_WORD}'",
         "shortlist": changed}, indent=1) + "\n")
    code1, out1 = _gate("check", "--proposal", "out/fingerprint-demo/demo-proposal.json",
                        "--dir", "out/fingerprint-demo/approvals",
                        "--current", "out/fingerprint-demo/changed-items.json")
    (OUT / "check-changed.json").write_text(out1)
    print(f"unchanged proposal: exit {code0}\n{out0}\n"
          f"after one changed word: exit {code1}\n{out1}")
    return 0


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else ""
    if phase not in ("prepare", "change"):
        raise SystemExit("usage: fingerprint_change.py prepare|change")
    sys.exit(prepare() if phase == "prepare" else change())
