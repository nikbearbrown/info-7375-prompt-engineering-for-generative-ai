"""Do the tests actually fail when the behaviour they guard is broken?

For each mutation: copy the project to a temp folder, replace one exact piece of code, run the whole unittest suite there,
and require it to FAIL. A mutation the suite does not notice means a test that guards nothing. The real tree is never touched.

    python scripts/mutation_check.py [review/3-mutation-checks.txt]
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MUTATIONS = [
    ("M1 verify: stop comparing a claimed board count with the raw file", "earlybird/verify.py",
     'elif len(items) != c["value"]:', "elif False:"),
    ("M2 memdiff: remove the empty-board drop guard (review finding 4)", "earlybird/memdiff.py",
     "if live and not ids:", "if False:"),
    ("M3 store: accept a stale write", "earlybird/store.py", "if actual != expected:", "if False:"),
    ("M4 workers: put posting text into a finding", "earlybird/workers.py",
     'rec["verdict"], "worker A', 'rec["verdict"] + " " + (p.get("description") or p.get("descriptionPlain") or ""), "worker A'),
    ("M5 memdiff: label weak gone evidence as lookup-404", "earlybird/memdiff.py",
     '"evidence": f"listing-absent (weaker: {WEAK.get(kind, kind)})"}', '"evidence": "lookup-404"}'),
    ("M6 verify: stop checking numbers inside sentences", "earlybird/verify.py", "if nums != want:", "if False:"),
    ("M7 plan: stop requiring a producer to be an ancestor", "earlybird/plan.py",
     "elif produced[inp] not in anc:", "elif False:"),
    ("M8 verify: stop checking gone evidence in the memory candidate", "earlybird/verify.py",
     "disc += _gone_problems(key, pid, rec, ids, raw)", "pass"),
    ("M9 liveness: ignore the lookup cap", "earlybird/liveness.py", "elif (key, pid) not in picked:", "elif False:"),
    ("M10 verify: stop checking that note quotes occur in the posting", "earlybird/verify.py",
     "if not _quote_in(e[\"text\"], hay):", "if False:"),
    ("M11 verify: stop checking a pay value against its quote", "earlybird/verify.py",
     "elif nums != c[\"value\"]:", "elif False:"),
    ("M12 agent: commit without the hash-bound guard", "earlybird/agent.py",
     "commit_guard(b[\"verdict\"], b[\"summary\"], b[\"candidate\"])", "pass"),
    ("M13 tools: follow redirects again (security review finding)", "earlybird/tools.py",
     "raise urllib.error.HTTPError(req.full_url, code, f\"redirect refused (to {newurl})\", headers, fp)",
     "return super().redirect_request(req, fp, code, msg, headers, newurl)"),
]


def run_suite(tree):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=tree, capture_output=True,
                       text=True, timeout=240)
    out = p.stdout + p.stderr
    failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", out, re.M)))
    return p.returncode, failing, out


def main():
    report = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "review" / "3-mutation-checks.txt"
    lines, missed = [], 0
    with tempfile.TemporaryDirectory() as tmp:   # a failing baseline would make every mutation look "caught"
        tree = Path(tmp) / "p"
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns("raw", "__pycache__", "review", "reports", "state", ".git"))
        code, failing, _ = run_suite(tree)
        if code != 0:
            print("BASELINE FAILS, mutation results would be meaningless:", ", ".join(failing))
            return 2
        lines.append("baseline (no mutation): suite passes")
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "p"
            shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns("raw", "__pycache__", "review", "reports", "state", ".git"))
            f = tree / rel
            src = f.read_text(encoding="utf-8")
            if src.count(old) != 1:
                lines.append(f"{name}: CANNOT APPLY ({src.count(old)} matches of the target text in {rel})")
                missed += 1
                continue
            f.write_text(src.replace(old, new), encoding="utf-8")
            code, failing, _ = run_suite(tree)
            caught = code != 0
            missed += not caught
            lines.append(f"{name}: {'CAUGHT' if caught else 'NOT CAUGHT'} by {len(failing)} test(s)"
                         + (": " + ", ".join(t.split('.')[-1] for t in failing[:4]) if failing else ""))
    lines.append(f"\n{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if missed else 0


if __name__ == "__main__":
    raise SystemExit(main())
