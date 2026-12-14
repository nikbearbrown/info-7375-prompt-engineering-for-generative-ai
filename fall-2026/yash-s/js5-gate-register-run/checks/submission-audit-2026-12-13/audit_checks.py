#!/usr/bin/env python3
"""Read-only checks for the final submission audit (2026-12-13). Nothing is changed.

    python3 checks/submission-audit-2026-12-13/audit_checks.py     (run from the js5-gate-register-run folder)

Each line is PASS, FAIL, WARN or INFO. Standard library only. Written by Claude Code on 2026-12-13.
"""
import re
import subprocess
import sys
from pathlib import Path

JS5 = Path(__file__).resolve().parents[2]
REL = "fall-2026/yash-s/js5-gate-register-run"
fails = warns = 0


def git(*a):
    return subprocess.run(["git", *a], cwd=JS5, capture_output=True, text=True)


def out(kind, text):
    global fails, warns
    fails += kind == "FAIL"
    warns += kind == "WARN"
    print(f"{kind:<5} {text}")


def show(commit, path):
    return git("show", f"{commit}:{REL}/{path}").stdout


print("## 1. Required files")
packet = ["brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem", "evidence", "artifact", "audit-note",
          "transfer-reflection"]
for p in packet:
    f = JS5 / "packet" / f"{p}.md"
    out("PASS" if f.is_file() and f.stat().st_size > 500 else "FAIL", f"packet/{p}.md ({f.stat().st_size if f.exists() else 0} bytes)")
for f in ["README.md", "APPROVAL.md", "REGISTER.md", "SOURCES.md", "FRICTIONAL.md", "SIGNOFF.md", "gate.py", "approve.py",
          "fingerprint.py", "proposal.py", "pause.py", "claims/claim-graph.json", "claims/CLAIM-GRAPH.md", "claims/orphan-removed.md",
          "demo/controlled-failure/result.json", "demo/controlled-failure/recovery.json",
          "review/independent-review-2026-12-13.response.md", "review/REVIEW-CHECK.md", "evaluation/results.json"]:
    out("PASS" if (JS5 / f).is_file() else "FAIL", f)
out("PASS" if len(list((JS5 / "tests").glob("test_*.py"))) >= 8 else "FAIL", f"tests/: {len(list((JS5 / 'tests').glob('test_*.py')))} test files")

print("\n## 2. Predictions unchanged since they were committed")
fr_old, fr_now = show("66c5656b", "FRICTIONAL.md"), (JS5 / "FRICTIONAL.md").read_text(encoding="utf-8")
out("PASS" if fr_now.startswith(fr_old.rstrip("\n")) else "FAIL", "FRICTIONAL.md: the 2026-12-10 predictions (66c5656b) are a byte-for-byte prefix of the file")
pat = r"### My Audit Predictions.*?No review findings have been observed yet\."
a_old = re.search(pat, show("61627881", "packet/audit-note.md"), re.S)
a_now = re.search(pat, (JS5 / "packet/audit-note.md").read_text(encoding="utf-8"), re.S)
out("PASS" if a_old and a_now and a_old.group(0) == a_now.group(0) else "FAIL", "packet/audit-note.md: the audit predictions equal 61627881's, character for character")
pm_now = (JS5 / "packet/pre-mortem.md").read_text(encoding="utf-8")
pm_pred = re.search(r"## The controlled failure I will trigger.*?### Results", show("ca35be66", "packet/pre-mortem.md"), re.S).group(0)
out("PASS" if pm_pred in pm_now else "FAIL", "packet/pre-mortem.md: the controlled-failure prediction (ca35be66) is unchanged")
pm_res = show("f0fd61fc", "packet/pre-mortem.md")
out("PASS" if pm_now.startswith(pm_res.rstrip("\n")) else "FAIL", "packet/pre-mortem.md: the PM1 Results (f0fd61fc) are unchanged; later text is only appended")
ap_old = show("7591cb64", "APPROVAL.md")
out("PASS" if (JS5 / "APPROVAL.md").read_text(encoding="utf-8").startswith(ap_old.rstrip("\n")) else "FAIL",
    "APPROVAL.md: the original policy (7591cb64) is unchanged; §8 entries are only appended")

print("\n## 3. Records unchanged since their original commits")
for commit, paths, what in [
        ("4c71974c", ["runs/js5-live-2026-12-12", "proposals", "checks/js5-live-2026-12-12", "checks/js5-live-2026-12-12.console.txt", "memory"], "the live run, proposal, S12 checks, memory"),
        ("63f58ebe", ["approvals/prop-js5-live-2026-12-12.1.json"], "my approval 1"),
        ("39bd1682", ["shortlist", "checks/gate-apply-prop-js5-live-2026-12-12"], "the gate apply and shortlist"),
        ("1b8a5ecd", ["evaluation/expected.csv"], "my 53 labels"),
        ("35e67247", ["evaluation/cases.json"], "the evaluation cases"),
        ("186e3a32", ["evaluation/results.json", "checks/eval-score-2026-12-13"], "the evaluation results"),
        ("9b2cfac3", ["checks/pm1-trigger-2026-12-13", "demo/controlled-failure/result.json", "demo/controlled-failure/control"], "the PM1 trigger"),
        ("f53c8e43", ["demo/controlled-failure", "checks/pm1-recovery-2026-12-13"], "the PM1 recovery"),
        ("3c7725f8", ["review/independent-review-prompt.md", "review/run_review.py"], "the review prompt and runner"),
        ("63c1677b", ["review/independent-review-2026-12-13.response.md", "review/independent-review-2026-12-13.meta.json"], "the verbatim review and metadata"),
        ("fcdba467", ["review/REVIEW-CHECK.md", "review/review_check_probes.py", "review/review-check-probes.txt"], "the factual check")]:
    d = git("diff", "--name-only", commit, "--", *paths).stdout.split()
    u = [x for x in git("status", "--porcelain", "--untracked-files=all", "--", *paths).stdout.splitlines() if x.startswith("??")]
    out("PASS" if not d and not u else "FAIL", f"{what}: identical to {commit}{'' if not d and not u else ' — differs: ' + str(d + u)[:200]}")

print("\n## 4. Leftover placeholders and stale status wording (read by eye; each hit listed)")
docs = [p for p in JS5.rglob("*.md") if not ({"runs", "memory", "demo", "local-only"} & set(p.relative_to(JS5).parts))]
rx = re.compile(r"_{4,}|\bTODO\b|\bTBD\b|PLACEHOLDER|\[YASH|to come\b|\bpending\b|\bPENDING\b|[Nn]ot yet (written|done|run)|"
                r"for me to (confirm|review)|is not signed|\(unsigned\)|mine to give|still to give or withhold|I must read it|mine to confirm|Still mine to|is pending|\(pending\)", re.I)  # widened after the earlier run missed README:9 and SOURCES:91
for p in sorted(docs):
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        for m in rx.finditer(line):
            print(f"HIT   {p.relative_to(JS5)}:{n}: …{line[max(0, m.start() - 70):m.end() + 50].strip()}…")
            break

print("\n## 5. Privacy: what git would commit")
tracked = git("ls-files", "--", ".").stdout.splitlines()
untracked = [x[3:] for x in git("status", "--porcelain", "--untracked-files=all", "--", ".").stdout.splitlines() if x.startswith("??")]
files = [f.split(REL + "/", 1)[-1] for f in tracked + untracked]
pats = {"absolute user path": r"/Users/[A-Za-z]", "user name": r"\bsaket\b", "university email": r"@northeastern\.edu",
        "API key": r"sk-ant-[A-Za-z0-9_-]{10,}|\bsk-[A-Za-z0-9]{32,}", "auth header": r"Authorization:\s*Bearer\s+\S{10,}",
        "raw Claude log marker": r'"messaging_socket_path"|"session_id":\s*"[0-9a-f-]{20,}"'}
hits = 0
for f in files:
    p = JS5 / f
    if not p.is_file() or p.stat().st_size > 30_000_000 or Path(__file__).resolve().parent in p.resolve().parents:
        continue                     # this audit's own folder: its script holds the patterns and its outputs quote them (see audit-checks.first-run.txt)
    t = p.read_text(encoding="utf-8", errors="replace")
    for name, r in pats.items():
        m = re.search(r, t)
        if m:
            hits += 1
            print(f"HIT   {name}: {f}: {m.group(0)[:50]}")
out("PASS" if hits == 0 else "FAIL", f"{hits} privacy hits across {len(files)} files git would commit ({len(untracked)} of them new)")
names = [f for f in files if re.search(r"resume|cv\b|\.pdf$|\.docx$", f, re.I)]
out("PASS" if not names else "WARN", f"no résumé-like or document files tracked: {names or 'none'}")
ign = git("check-ignore", "review/local-only/x.jsonl").returncode == 0
lo = [f for f in files if f.startswith("review/local-only/")]
out("PASS" if ign and not lo else "FAIL", f"review/local-only/ is git-ignored and nothing in it is tracked ({lo or 'none'})")

print(f"\n{fails} FAIL, {warns} WARN")
