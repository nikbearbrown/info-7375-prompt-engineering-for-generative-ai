"""Deliberately wrong implementations, each planted in a COPY; the tests must catch every one.

    python3 wrong_versions.py

For each wrong version: copy the code, tests, config and APPROVAL.md into a temporary folder (with
links to the sibling JS2, JS3 and JS4 folders, which are only read), change one file in exactly the
way described, run the whole suite there, and report which tests failed. A wrong version counts
as caught only if at least one test fails. A baseline with no change runs first and must pass.
The real files are never changed. Offline: no request is made.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

WRONG_VERSIONS = [
    ("WV1", "The fingerprint covers posting IDs only", "fingerprint.py",
     [("def proposal_fingerprint(proposal):\n    return fingerprint(proposal)",
       "def proposal_fingerprint(proposal):\n    return fingerprint([i[\"key\"] for i in proposal[\"items\"]])")]),
    ("WV2", "Approval expiry ignores the proposal's expiry (24 h after approval only)", "gate.py",
     [("if now >= min(approved_at + datetime.timedelta(hours=APPROVAL_HOURS), prop_expires):",
       "if now >= approved_at + datetime.timedelta(hours=APPROVAL_HOURS):")]),
    ("WV3", "P1: the approver is not checked by the gate", "gate.py",
     [("    if rec.get(\"approver\") not in cfg[\"approvers\"]:\n        fails.append(", "    if False:\n        fails.append(")]),
    ("WV4", "P2: the --confirm prefix is not checked by the gate", "gate.py",
     [("    elif rec.get(\"confirm\") != fp_now[:12]:", "    elif False:")]),
    ("WV5", "P5: a batch of 11 is accepted", "gate.py", [("MAX_BATCH = 10", "MAX_BATCH = 11")]),
    ("WV6", "P7: an inconclusive liveness check is reported as removed (refused)", "gate.py",
     [("        elif result == \"removed\":", "        elif result in (\"removed\", \"inconclusive\"):")]),
    ("WV7", "P7: an OpenAI item missing from its listing is treated as removed", "gate.py",
     [("            out[it[\"key\"]] = (\"inconclusive\", f\"{why}; OpenAI has no lookup endpoint on the allow-list\")",
       "            out[it[\"key\"]] = (\"removed\", f\"{why}; OpenAI has no lookup endpoint on the allow-list\")")]),
    ("WV8", "Fail-open: the gate's apply does not check the pause", "gate.py",
     [("    \"\"\"P1-P7 for every proposed item; add the ones that pass. Returns a summary dict.\"\"\"\n    PAUSE.require_not_paused(root)\n",
       "    \"\"\"P1-P7 for every proposed item; add the ones that pass. Returns a summary dict.\"\"\"\n")]),
    ("WV9", "Fail-open: an unreadable pause state counts as running", "pause.py",
     [("    if s != \"running\":\n        raise Paused(", "    if False:\n        raise Paused(")]),
    ("WV10", "A revocation is ignored by apply", "gate.py",
     [("        if e[\"proposal_id\"] == proposal_id and e[\"approval_n\"] in revocations:", "        if False:")]),
    ("WV11", "A deferred item with no decision is treated as approved", "gate.py",
     [("        return \"pending\", \"no approval record covers it yet\", None",
       "        return \"approved\", \"no decision needed\", {\"rec\": {\"n\": 0}, \"file\": \"none\", \"sha256\": \"\"}")]),
    ("WV12", "A review item is labeled confirmed on the shortlist", "gate.py",
     [("\"key\": it[\"key\"], \"category\": it[\"category\"], \"item_fingerprint\"", "\"key\": it[\"key\"], \"category\": \"confirmed\", \"item_fingerprint\"")]),
    ("WV13", "Uncertain authorization is proposed instead of escalated", "proposal.py",
     [("        if not res:\n            return dict(base, outcome=\"escalate\"", "        if False:\n            return dict(base, outcome=\"escalate\"")]),
    ("WV14", "Explicit citizenship or clearance wording is not skipped", "proposal.py",
     [("    m = AUTH_EXPLICIT.search(text)\n    if m:", "    m = AUTH_EXPLICIT.search(text)\n    if False:")]),
    ("WV15", "The proposal step gains a path to approval records", "proposal.py",
     [("import fingerprint as FP\n", "import fingerprint as FP\nimport approve  # noqa: F401\n")]),
    ("WV16", "A live run may start on a folder other than this project", "run_js5.py",
     [("    if Path(root).resolve() != HERE:                        # never start live workers on any other folder",
       "    if False:")]),
    # PM1 (packet/pre-mortem.md): the demonstration, its independent check, and the --root options (added 2026-12-13).
    ("WV17", "PM1: the demonstration writes the changed proposal over the genuine one", "pm1_demo.py",
     [('        (c / "proposals" / f"{proposal_id}.json").write_bytes(pbytes)\n',
       '        (c / "proposals" / f"{proposal_id}.json").write_bytes(prop_bytes)\n        if name == "mutated":\n'
       '            (root / "proposals" / f"{proposal_id}.json").write_bytes(pbytes)\n')]),
    ("WV18", "PM1: the mutation changes a second value", "pm1_demo.py",
     [('    it["quoted_untrusted"]["location"] = NEW_LOCATION\n', '    it["quoted_untrusted"]["location"] = NEW_LOCATION\n    it["score"] -= 1\n')]),
    ("WV19", "PM1: the independent checker reuses the production fingerprint code", "independent_check.py",
     [("import hashlib\nimport json\nimport re\n", "import fingerprint  # noqa: F401\nimport hashlib\nimport json\nimport re\n")]),
    ("WV20", "PM1: the fixed time is outside my approval's validity window", "pm1_demo.py",
     [("OFFSET = datetime.timedelta(hours=1)", "OFFSET = datetime.timedelta(hours=25)")]),
    ("WV21", "P2: the gate trusts the fingerprint stored in the approval instead of recomputing it", "gate.py",
     [('    if rec.get("proposal_fingerprint") != fp_now:\n', '    if False:\n'),
      ('    elif rec.get("confirm") != fp_now[:12]:', '    elif rec.get("confirm") != rec.get("proposal_fingerprint", "")[:12]:'),
      ('    if a["rec"].get("item_fingerprints", {}).get(key) != FP.item_fingerprint(items[key]):', '    if False:')]),
    ("WV22", "PM1: the mutated copy is evaluated at a different time from the control", "pm1_demo.py",
     [('        result["mutated"] = run_gate(root, d / "mutated", proposal_id, t)',
       '        result["mutated"] = run_gate(root, d / "mutated", proposal_id, t + datetime.timedelta(hours=24))')]),
    ("WV23", "approve.py ignores --root and writes this project's records", "approve.py",
     [("    root = Path(a.root).resolve()\n", "    root = HERE\n")]),
    ("WV24", "gate.py apply --live accepts another project folder", "gate.py",
     [('    if a.action == "apply" and root != HERE:', "    if False:")]),
    # The claim-to-evidence graph and link checks (plan G11; added 2026-12-13).
    ("WV25", "Claim graph: a failing record is reported as ok", "claim_graph_check.py",
     [('                out.append("FAIL: " + str(b))', '                out.append("ok: " + str(b))')]),
    ("WV26", "Claim graph: a value that does not support the claim passes", "claim_graph_check.py",
     [('        if "equals" in e and v != e["equals"]:', "        if False:")]),
    ("WV27", "Claim graph: an orphan claim (supported, with no record) passes", "claim_graph_check.py",
     [("        if not ev:\n", "        if False:\n")]),
    ("WV28", "Claim graph: a citation of a claim missing from the graph passes", "claim_graph_check.py",
     [("                if c is None:\n", "                if c is None:\n                    continue\n                if False:\n")]),
    ("WV29", "Links: a link to a missing file passes", "link_check.py",
     [("            if not dest.exists():", "            if False:")]),
]


def copy_project(dest):
    for f in HERE.glob("*.py"):
        if f.name != Path(__file__).name:
            shutil.copy2(f, dest / f.name)
    shutil.copytree(HERE / "tests", dest / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    (dest / "config").mkdir()
    shutil.copy2(HERE / "config" / "gate.json", dest / "config" / "gate.json")
    shutil.copy2(HERE / "APPROVAL.md", dest / "APPROVAL.md")
    (dest / "evaluation").mkdir()                    # tests/test_evaluation.py reads my labeled rows from here (read-only)
    shutil.copy2(HERE / "evaluation" / "expected.csv", dest / "evaluation" / "expected.csv")


def run_tests(folder):
    # The network guard is loaded by EVERY Python process in the copy, including workers a broken
    # copy might start; each blocked attempt is logged to JS5_NETGUARD_LOG.
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "PYTHONPATH": str(folder / "tests" / "netguard"),
           "JS5_NETGUARD_LOG": str(folder.parent / "netguard.log")}
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                          capture_output=True, text=True, env=env)
    out = proc.stdout + proc.stderr
    failed = sorted(set(re.findall(r"^(FAIL|ERROR): (\S+) \(([^)]+)\)", out, re.M)))
    ran = re.search(r"Ran (\d+) tests?", out)
    names = [f"{kind} {w if w.endswith('.' + t) else w + '.' + t}" for kind, t, w in failed]
    return proc.returncode, int(ran.group(1)) if ran else 0, names, out


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("js2-loop-tools-diff", "js3-filter-tool-score", "js4-plan-evidence-memory"):
            os.symlink(HERE.parent / name, Path(tmp) / name, target_is_directory=True)
        base = Path(tmp) / "baseline"
        base.mkdir()
        copy_project(base)
        code, ran, failed, out = run_tests(base)
        print(f"baseline (no change): {ran} tests, {'all pass' if code == 0 else f'{len(failed)} FAILED'}")
        if code != 0:
            print(out)
            return 1
        caught_all = True
        for key, label, fname, edits in WRONG_VERSIONS:
            folder = Path(tmp) / key
            folder.mkdir()
            copy_project(folder)
            src = (folder / fname).read_text(encoding="utf-8")
            for old, new in edits:
                if src.count(old) != 1:
                    print(f"{key}: could not plant (expected text found {src.count(old)} times)")
                    return 1
                src = src.replace(old, new)
            (folder / fname).write_text(src, encoding="utf-8")
            code, ran, failed, _ = run_tests(folder)
            caught = code != 0 and bool(failed)
            caught_all = caught_all and caught
            print(f"\n{key}: {label}\n  {'CAUGHT' if caught else 'NOT CAUGHT'} - {len(failed)} of {ran} tests failed")
            for n in failed:
                print(f"    {n}")
        print(f"\n{len(WRONG_VERSIONS) if caught_all else 'NOT all'} of {len(WRONG_VERSIONS)} wrong versions caught")
        log = Path(tmp) / "netguard.log"
        attempts = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        external = [a for a in attempts if "127.0.0.1" not in a]
        print(f"network guard: {len(attempts)} blocked connection attempts in all copies, "
              f"{len(external)} to anything other than 127.0.0.1 (the guard's own self-tests use 127.0.0.1)")
        for a in external:
            print(f"  BLOCKED: {a}")
        return 0 if caught_all and not external else 1


if __name__ == "__main__":
    sys.exit(main())
