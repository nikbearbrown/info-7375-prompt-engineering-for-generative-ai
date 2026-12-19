"""Re-runs the attack's twelve report snippets (scripts/report_snippets.py, unchanged) against the gate as it is now.

One adaptation: the fixed gate binds a ninth posting field, location_facts (finding H4), so a hand-built posting
without it is refused when the proposal is made. This wrapper adds that field, empty, to the snippets' P()
postings; every snippet then runs as the attack wrote it.

One addition: a snippet's own line was written to show the hole, so after a fix it can say little (s11 prints only
when something is raised; s3 and s8 read a queue file that is no longer written). So under each snippet's lines,
this wrapper prints what the gate answered to each use and each fresh fetch in it, the same way for every snippet.
Each snippet runs on its own, so an exception in one is printed and the rest still run. The output is
RERUN-after-fixes.txt, next to this file.

Run from the repo root:

    PYTHONDONTWRITEBYTECODE=1 python3 -I js5/attack/2026-12-07T044037Z/rerun_after_fixes.py
"""

import contextlib
import importlib.util
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("report_snippets", HERE / "scripts" / "report_snippets.py")
snippets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snippets)
gate = snippets.g
attack_posting, gate_use, gate_fetch_fresh = snippets.P, gate.use, gate.fetch_fresh
answers = []


def posting_with_location_facts(n, **fields):
    return {"location_facts": {"addresses": [], "country": None, "workplace_type": None},
            **attack_posting(n, **fields)}


def traced_use(folder, now, **options):
    result = gate_use(folder, now, **options)
    answers.append(f"use -> {result['status']}: {result.get('why')}")
    return result


def traced_fetch_fresh(boards, now, **options):
    fresh = gate_fetch_fresh(boards, now, **options)
    answers.append(f"fetch_fresh -> {len(fresh['postings'])} posting(s); listed twice with other content: "
                   f"{sorted(fresh.get('duplicates', {}))}")
    return fresh


snippets.P, gate.use, gate.fetch_fresh = posting_with_location_facts, traced_use, traced_fetch_fresh
for name, snippet in list(vars(snippets).items()):
    if not (name.startswith("s") and name[1:2].isdigit() and callable(snippet)):
        continue
    answers.clear()
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        try:
            snippet()
        except Exception as exc:  # a snippet that raises is reported, and the rest still run
            print(f"{name.split('_')[0]} raised {type(exc).__name__}: {exc}")
    print(said.getvalue().rstrip("\n") or f"{name.split('_')[0]} printed nothing (it prints only when something "
                                             "is raised)")
    for answer in answers:
        print("    gate:", answer)
