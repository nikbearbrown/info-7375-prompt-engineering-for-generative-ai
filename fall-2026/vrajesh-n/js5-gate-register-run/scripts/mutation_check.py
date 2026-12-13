"""Do the gate tests fail when the behaviour they guard is broken? One exact change per mutation, in a temp copy; the suite must FAIL.

    python scripts/mutation_check.py review/5-mutation-checks.txt
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = shutil.ignore_patterns("raw", "__pycache__", "review", "reports", "proposals", "results", "approvals", ".git", "controlled-failure", "eval")

MUTATIONS = [
    ("M1 approval: accept a changed proposal (fingerprint check off)", "gate/approval.py", 'if rec.get("fingerprint") != fp:', "if False:"),
    ("M2 approval: ignore expiry", "gate/approval.py", 'if now >= _parse(p["expires_at"]):', "if False:"),
    ("M3 approval: accept any approver name", "gate/approval.py", 'if rec.get("approver") not in approvers(root):', "if False:"),
    ("M4 approval: a gone posting no longer refuses", "gate/approval.py", 'elif res["status"] == "gone":', "elif False:"),
    ("M5 approval: escalation outranks refusal", "gate/approval.py", 'answer = "REFUSED" if refuse else "ESCALATED" if escalate else',
     'answer = "ESCALATED" if escalate else "REFUSED" if refuse else'),
    ("M6 approval: do not check the approval record hash", "gate/approval.py", 'if rec.get("record_sha256") != record_hash(rec):', "if False:"),
    ("M7 approval: trust the proposal's own verdict", "gate/approval.py", 'if again != it["verdict"]:', "if False:"),
    ("M8 proposal: leave the expiry out of the fingerprint", "gate/proposal.py", '"scope": p["scope"], "expires_at": p["expires_at"]}', '"scope": p["scope"]}'),
    ("M9 approval: no attention budget", "gate/approval.py", 'if len(p["items"]) > lim["items_per_review"]:', "if False:"),
    ("M10 recheck: a 404 is no longer 'gone'", "gate/recheck.py", 'elif obs.get("error") == "HTTP 404":', "elif False:"),
    ("M11 recheck: a 200 for another id counts as live", "gate/recheck.py", 'same = str(json.loads(obs["body"]).get("id")) == str(it["id"])', "same = True"),
    ("M12 approval: ignore the PAUSE file", "gate/approval.py", 'if (root / "PAUSE").exists():', "if False:"),
    ("M13 approval: an unrechecked posting passes without being accepted", "gate/approval.py",
     'elif res["status"] == "not-rechecked" and key not in accepted:', 'elif res["status"] == "not-rechecked" and False:'),
    ("M14 cli: approve without a terminal", "gate/__main__.py", "if not at_a_terminal():", "if False:"),
    ("M15 quotes: an empty quote counts as found", "gate/approval.py", "    if not pieces:\n        return False", "    if not pieces:\n        return True"),
    ("M16 proposal: no cut at the attention limit", "gate/proposal.py", "items, rest = candidates[:limit], candidates[limit:]", "items, rest = candidates, []"),
    # added after the independent review (audit finding 9): scope/day, staleness, record fields, the escalation paths
    ("M17 approval: no staleness limit on the listings", "gate/approval.py", 'if age is not None and age > lim["max_snapshot_age_days"]:', "if False:"),
    ("M18 approval: scope.day not matched to source paths", "gate/approval.py", 'if f"/raw/{day}/" not in', "if False and f'/raw/{day}/' not in"),
    ("M19 approval: no cap on how far out the expiry is", "gate/approval.py", 'elif (_parse(p["expires_at"]) - now).total_seconds() > lim["expiry_hours"] * 3600:', "elif False:"),
    ("M20 approval: record schema not checked", "gate/approval.py", 'if rec.get("schema") != "js5-approval/1":', "if False:"),
    ("M21 approval: record decision not checked", "gate/approval.py", 'if rec.get("decision") != "approve":', "if False:"),
    ("M22 approval: personal contact data no longer escalates", "gate/approval.py", "if EMAIL.search(text) or PHONE.search(text):", "if False:"),
    ("M23 approval: cannot_tell no longer escalates", "gate/approval.py", 'if it["verdict"] == "cannot_tell":', "if False:"),
    ("M24 approval: deferral outranks escalation", "gate/approval.py", '"ESCALATED" if escalate else "DEFERRED" if defer else "APPROVED"', '"DEFERRED" if defer else "ESCALATED" if escalate else "APPROVED"'),
]


def run_suite(tree):
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_gate.py"], cwd=tree, capture_output=True,
                           text=True, timeout=90, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return 1, ["(suite hung: counts as a failure)"]
    out = p.stdout + p.stderr
    return p.returncode, sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", out, re.M)))


def main():
    report = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "review" / "5-mutation-checks.txt"
    lines, missed = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "p"
        shutil.copytree(ROOT, tree, ignore=SKIP)
        code, failing = run_suite(tree)
        if code != 0:
            print("BASELINE FAILS:", failing)
            return 2
        lines.append("baseline (no mutation): suite passes")
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "p"
            shutil.copytree(ROOT, tree, ignore=SKIP)
            f = tree / rel
            src = f.read_text(encoding="utf-8")
            if src.count(old) != 1:
                lines.append(f"{name}: CANNOT APPLY ({src.count(old)} matches)")
                missed += 1
                continue
            f.write_text(src.replace(old, new), encoding="utf-8")
            code, failing = run_suite(tree)
            missed += code == 0
            lines.append(f"{name}: {'CAUGHT' if code else 'NOT CAUGHT'} by {len(failing)} test(s)" + (": " + ", ".join(t.split('.')[-1] for t in failing[:3]) if failing else ""))
    lines.append(f"\n{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if missed else 0


if __name__ == "__main__":
    raise SystemExit(main())
