"""Facts behind Nishant U's verdicts on final-audit findings A3 and D1 (Claude Code, 2026-12-18).

A3: what the review page showed under "Seniority / years" for the two same-title Faire postings, recomputed
    with the page's own code (agent5.proposal.texts_from_run + agent5.review_page.essentials) from the run the
    proposal names. Read-only.
D1: whether the Faire employee's address (redacted, REDACTION.md) is anywhere in this branch's history. The
    address is read from JS5 commit 58329bed into memory and never printed; no hash or length of it is shown
    (a hash could confirm a guessed address). Needs that commit in the local object store. Read-only.

Run from the final-project folder:  python runs/2026-12-18-audit-checks/check_a3_d1.py
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
from agent5 import proposal as pm, review_page as rp

PROPOSAL = HERE / "approved/proposals/2026-12-12-r7-live-41ef3f465d52.json"
p = json.loads(PROPOSAL.read_text(encoding="utf-8"))
texts = pm.texts_from_run(HERE / "runs" / p["run_id"])
print(f"A3: proposal {PROPOSAL.name}, run {p['run_id']}")
for e in p["entries"]:
    if e["key"] in ("greenhouse:faire:8618124002", "greenhouse:faire:8660923002"):
        ess = rp.essentials(e, texts.get(e["key"]), rp._skills())
        print(f"  {e['key']}  title={e['title']!r}")
        for y in ess["years"]:
            print(f"    years shown: {y}")

def git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True, encoding="utf-8").stdout

body = git("show", "58329bed:fall-2026/nishant-u/js5-gate-register-run/runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.body")
m = re.search(r"contact us directly at\s*(?:<[^>]*>|&lt;[^&]*&gt;)*\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", body)
if not m:
    sys.exit("D1: could not read the address from 58329bed (commit missing locally?)")
a = m.group(1)
print("D1: address read from 58329bed into memory (not printed, no hash or length shown)")
print(f"  58329bed is an ancestor of HEAD: {not subprocess.run(['git', 'merge-base', '--is-ancestor', '58329bed', 'HEAD'], cwd=HERE).returncode}")
print(f"  positive control, commits changing it in 58329bed's history: {len(git('log', '-S' + a, '--text', '--format=%h', '58329bed').split())}")
print(f"  commits reachable from HEAD: {git('rev-list', '--count', 'HEAD').strip()}")
print(f"  commits changing it in HEAD's history (--text, case-insensitive): {len(git('log', '-S' + a, '--text', '--regexp-ignore-case', '--format=%h', 'HEAD').split())}")
print(f"  files containing it in HEAD's tree: {len(git('grep', '-l', '-i', '-F', a, 'HEAD').split())}")
