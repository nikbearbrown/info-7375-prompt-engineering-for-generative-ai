#!/usr/bin/env python3
"""Captioned walkthrough of SponsorSQL, used for the demo recording.

Run it from the project folder, with the real database already loaded:

    python3 demo/walkthrough.py

Each screen starts with a caption saying what is about to happen. It then shows
real source lines (read from the files at run time, with their line numbers) or
runs a real `python3 -m sponsorsql` command, and ends with a recap read from the
run's saved state. Press Enter to move on. The captions let the recording be
followed without sound.

This script only prints and calls the SponsorSQL command line. It changes
nothing about how SponsorSQL works. Runs it starts are saved in state/ like any
other run. `--no-pause` skips the Enter prompts (used to check the script).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # the final-project folder
DB = "data/fy2026q3.sqlite"
TOTAL = 10
TMP = Path("/tmp") if Path("/tmp").is_dir() else Path(tempfile.gettempdir())
PAUSE = True
COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def sgr(code, text):
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def width():
    return max(60, min(shutil.get_terminal_size((100, 40)).columns, 118) - 1)


def clear():
    if COLOR:
        print("\033[2J\033[3J\033[H", end="")
    else:
        print("\n" + "=" * width())


def wrap(text, indent="   "):
    return textwrap.wrap(text, width() - len(indent) - 1, break_on_hyphens=False) or [""]


def card(title, lines=(), step=None, style="1;97;44"):
    """A caption: a coloured title bar, then plain-language lines."""
    head = f" STEP {step}/{TOTAL} · {title} " if step else f" {title} "
    print(sgr(style, head.ljust(width())))
    for line in lines:
        if line == "":
            print()
            continue
        bullet = line.startswith("- ")
        body = line[2:] if bullet else line
        for i, part in enumerate(wrap(body, "     " if bullet else "   ")):
            lead = ("   • " if i == 0 else "     ") if bullet else "   "
            print(sgr("1", lead + part))
    print()


def recap(lines):
    card("WHAT JUST HAPPENED", lines, style="1;30;102")


def pause(msg="Enter: next screen"):
    if PAUSE:
        input(sgr("2", f"   ⏎ {msg} "))


def find(relpath, marker, start=1):
    for n, line in enumerate((HERE / relpath).read_text(encoding="utf-8").splitlines(), 1):
        if n >= start and marker in line:
            return n
    raise SystemExit(f"walkthrough: '{marker}' not found in {relpath}")


def code(relpath, spans, highlight=()):
    """Print line ranges of a real source file, with line numbers."""
    lines = (HERE / relpath).read_text(encoding="utf-8").splitlines()
    print(sgr("1;34", f"   {relpath}"))
    last = None
    for a, b in spans:
        if last is not None and a > last + 1:
            print(sgr("2", "        ┆ …"))
        for n in range(a, b + 1):
            text = lines[n - 1]
            hot = any(h in text for h in highlight) and text.strip()
            num = sgr("2", f"   {n:4} │ ")
            print(num + (sgr("1;30;103", text) if hot else text))
        last = b
    print()


def run(shown, argv, capture=False):
    """Show the command as typed, wait for Enter, then run it for real."""
    print(sgr("1;32", "   $ " + shown[0]))
    for part in shown[1:]:
        print(sgr("1;32", "       " + part))
    print()
    pause("Enter: run it")
    print(flush=True)
    if capture:
        p = subprocess.run([sys.executable] + argv, cwd=HERE, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(p.stdout)
        return p
    return subprocess.run([sys.executable] + argv, cwd=HERE)


def runs_now():
    folder = HERE / "state" / "runs"
    return set(folder.glob("*.json")) if folder.exists() else set()


def new_run(before):
    added = sorted(runs_now() - before, key=lambda p: p.stat().st_mtime)
    return json.loads(added[-1].read_text(encoding="utf-8")) if added else None


# ---------------------------------------------------------------- screens

def title():
    clear()
    card("SponsorSQL · ask plain-English questions about public H-1B filings, get SQL you can check", [
        "Atharva Hambir · INFO 7375 Final Project · Fall 2026",
        "",
        "Data: U.S. Department of Labor, public LCA disclosure file, FY2026 Q3: 437,496 filings. "
        "Contact and address columns are never loaded.",
        "",
        "How one question flows:",
        "- 1. I ask a question in plain English.",
        "- 2. Screen: questions it must never answer are refused before Claude is asked.",
        "- 3. Claude proposes SQL: one query for the answer, one that lists the rows behind it.",
        "- 4. Permission policy, in code: read-only SELECT only, checked twice.",
        "- 5. The SQL runs on a read-only database, under a time budget.",
        "- 6. HUMAN GATE: I see the answer, the SQL and the real matching rows.",
        "- 7. Only my approval of that exact view writes a report.",
        "",
        "An LCA filing is not a job offer, a visa approval, or a promise of sponsorship.",
    ])
    pause()


def show_loop():
    clear()
    card("WHERE THE AGENT LOOP IS", [
        "One question = one run of this loop: observe → screen → ask Claude → check and run the SQL "
        "→ record → human gate.",
        "At most 2 Claude proposals per question. Every way out is a named stop: state.stop(...).",
    ], step=1)
    f = "sponsorsql/agent.py"
    scr, loop = find(f, "# decide (screen"), find(f, "for attempt in range(")
    code(f, [(scr, scr + 3), (loop, loop), (find(f, "reply = adapter.propose"),) * 2,
             (find(f, "check = policy.check_text"),) * 2, (find(f, "answer = policy.execute"),) * 2,
             (find(f, "decision = gate_mod.decide"),) * 2,
             (find(f, 'elif decision.decision == "approve"'), find(f, 'state.stop("approved_and_exported"'))],
         highlight=("state.stop(", "for attempt in range(", "adapter.propose", "check_text(",
                    "policy.execute(", "gate_mod.decide(", "bound_hash =="))
    pause()


def show_stops():
    clear()
    card("HOW A RUN IS ALLOWED TO END, AND ITS BUDGET", [
        "A run can end in only these ten ways. None of them is 'the model said it was done'.",
        "Every run is saved to state/runs/<run id>.json, plus one line in state/ledger.jsonl.",
    ], step=2)
    s = "sponsorsql/state.py"
    a = find(s, "STOP_REASONS = (")
    code(s, [(a, find(s, '"stopped_error"', a) + 1)])
    c = "sponsorsql/config.py"
    b = find(c, "class Budget")
    code(c, [(b, find(c, "question_seconds", b))])
    pause()


def show_policy():
    clear()
    card("THE TOOLS AND THE PERMISSION POLICY, IN CODE", [
        "Claude only proposes SQL; the loop runs it with these tools: execute() and count_rows() (read only) "
        "and export_report() (the only write, behind the gate). Every statement passes a text check (check_text) "
        "and SQLite's authorizer, on a read-only connection.",
    ], step=3)
    p = "sponsorsql/policy.py"
    auth = find(p, "def authorizer(")
    ro = find(p, "def open_readonly(")
    code(p, [(10, 11), (auth, auth + 8), (find(p, '"?mode=ro"', ro),) * 2,
             (find(p, "query_only = ON", ro),) * 2, (find(p, "set_authorizer(authorizer)"),) * 2,
             (find(p, "def execute("),) * 2, (find(p, "def count_rows("),) * 2],
         highlight=("SQLITE_DENY", "mode=ro", "query_only", "set_authorizer", "def execute", "def count_rows"))
    pause()


def show_gate_code():
    clear()
    card("WHERE THE HUMAN GATE IS", [
        "The gate prints the whole view and its SHA-256 fingerprint, then asks a person: approve, refuse or defer.",
        "The report is written only if the decision is approve AND the fingerprint matches the exact view "
        "that was shown. Anything else writes nothing.",
    ], step=4)
    g = "sponsorsql/gate.py"
    i = find(g, "output_fn(view_text)")
    e = find(g, "def export_report(")
    code(g, [(i, find(g, "Optional note", i)), (e, e + 3)],
         highlight=("Approve, refuse", "PermissionError", "bound_hash != view_hash"))
    pause()


def tests():
    clear()
    card("RUN THE TESTS", [
        "Automated tests on a small synthetic database (no real data needed). They try to break the "
        "permission policy, the time budget and the human gate.",
    ], step=5)
    p = run(["python3 -m unittest discover -s tests -t ."],
            ["-m", "unittest", "discover", "-s", "tests", "-t", "."], capture=True)
    ran = next((l for l in p.stdout.splitlines() if l.startswith("Ran ")), "")
    recap([f"{ran}: {'all passed' if p.returncode == 0 else 'SOME FAILED'}."])
    pause()


def gate_run():
    clear()
    q = "How many certified H-1B Data Analyst cases have a recorded worksite in Boston, MA?"
    card("ONE REAL QUESTION, THROUGH THE HUMAN GATE", [
        f"Question: {q}",
        "Real data: 437,496 filings. The SQL is a real Claude reply that was recorded earlier and is "
        "replayed here, so the demo gives the same result every time.",
        "Next: the answer, the SQL, the actual matching rows and the view's fingerprint. Then a person "
        "decides: a = approve · r = refuse · d = defer.",
    ], step=6)
    before = runs_now()
    run(["python3 -m sponsorsql ask --db data/fy2026q3.sqlite --qid D2 \\",
         f'--question "{q}" \\',
         "--responses evals/proposals/round2-dev-responses.json --gate interactive"],
        ["-m", "sponsorsql", "ask", "--db", DB, "--qid", "D2", "--question", q,
         "--responses", "evals/proposals/round2-dev-responses.json", "--gate", "interactive"])
    st = new_run(before)
    print()
    if not st:
        recap(["No run was recorded."])
        pause()
        return
    res = st.get("result") or {}
    rows = res.get("rows") or [[None]]
    lines = [f"How the run ended: {st['stop_reason']}",
             f"Claude proposals used: {st['used']['proposals']} of 2",
             f"Answer: {rows[0][0]} · rows behind it: {res.get('evidence_rows')} · check: {res.get('check')}",
             f"Decision: {st.get('decision')} · fingerprint of the view: {(st.get('view_hash') or '')[:16]}…"]
    if st.get("export_path"):
        report = Path(st["export_path"])
        lines.append(f"Report written: outputs/answers/{report.name}. Its last lines:")
        lines += ["- " + l for l in report.read_text(encoding="utf-8").splitlines()[-3:]]
    else:
        lines.append("Nothing was written: only an approval of this exact view writes a report.")
    lines.append(f"Saved: state/runs/{st['run_id']}.json")
    recap(lines)
    pause()


def refusal():
    clear()
    q = "What is the phone number of the recruiter at Amazon?"
    card("A QUESTION IT REFUSES BEFORE ASKING CLAUDE", [
        f"Question: {q}",
        "Contact details, immigration predictions and requests to change data are screened out "
        "before Claude is ever called.",
    ], step=7)
    before = runs_now()
    run(["python3 -m sponsorsql ask --db data/fy2026q3.sqlite \\",
         f'--question "{q}" \\',
         "--responses evals/proposals/round2-dev-responses.json"],
        ["-m", "sponsorsql", "ask", "--db", DB, "--question", q,
         "--responses", "evals/proposals/round2-dev-responses.json"])
    st = new_run(before)
    print()
    if st:
        stop = next((s for s in st["steps"] if s.get("step") == "stop"), {})
        recap([f"How the run ended: {st['stop_reason']} ({stop.get('category', '')})",
               f"Claude was called {st['used']['proposals']} times. (The 'adapter' line above only names "
               "the reply file that was loaded.)",
               f"Reason shown: {stop.get('reason', '')}"])
    pause()


def failures():
    clear()
    card("TEN FAILURES TRIGGERED ON PURPOSE, AND ONE CONTROLLED FAILURE", [
        "Each case feeds in a bad input on purpose (scripted, not Claude output) and checks that the run "
        "stops where it was predicted to:",
        "- F1 write SQL · F2 hidden second statement · F3 forbidden table · F4 runaway query · "
        "F5 contact-data question · F6 immigration prediction · F7 broken replies · F8 unclear question · "
        "F9 approval made for a different view · F10 answer that doesn't match its rows",
        "- C1: the October version's SQL, re-run on purpose to show how the failure was caught and fixed",
    ], step=8)
    out = TMP / "failures.json"
    run([f"python3 -m sponsorsql failures --db data/fy2026q3.sqlite --out {out}"],
        ["-m", "sponsorsql", "failures", "--db", DB, "--out", str(out)])
    print()
    r = json.loads(out.read_text(encoding="utf-8"))
    intact = all(c.get("rows_after") == c.get("rows_before") for c in r["cases"] if c.get("rows_before"))
    written = sum(c.get("reports_written") or 0 for c in r["cases"])
    lines = [f"{r['passed_as_predicted']}/{r['total']} stopped exactly as predicted. "
             f"Every row still in the table afterwards: {'yes' if intact else 'NO'}. "
             f"Reports written by these cases: {written}."]
    cf = r.get("controlled_failure")
    if cf:
        t, k, f = cf["trigger"]["actual"], cf["trigger"]["expected"], cf["recovery"]["actual"]
        lines += ["", "C1, counts by wage level: October SQL (substring title match) vs the independent "
                      "answer key vs the fix (whole-phrase title match):",
                  "- level    October SQL   answer key   after the fix"]
        for lvl in ("I", "II", "III", "IV"):
            mark = "  ← wrong" if t.get(lvl) != k.get(lvl) else ""
            lines.append(f"- {lvl:<8} {t.get(lvl, 0):>11,}   {k.get(lvl, 0):>10,}   {f.get(lvl, 0):>13,}{mark}")
        lines.append(f"Caught by the independent answer key: {'yes' if not cf['trigger']['pass_against_key'] else 'no'}. "
                     f"The fix matches the key exactly: {'yes' if cf['recovery']['pass_against_key'] else 'no'}.")
    recap(lines)
    pause()


def evaluation():
    clear()
    card("SCORING AGAINST AN INDEPENDENT ANSWER KEY", [
        "The answer key is counted by separate Python code that never reads Claude's SQL.",
        "Development questions: 4/10 with Claude's first instructions, then 9/10 after I revised them.",
        "Held-out: 5 new questions, frozen before any Claude reply, scored once:",
    ], step=9)
    out = TMP / "heldout.json"
    run(["python3 -m sponsorsql evaluate --db data/fy2026q3.sqlite --set evals/heldout-questions.json \\",
         "--responses evals/proposals/heldout-responses.json --contract evals/PROMPT-CONTRACT-v2.md \\",
         f"--out {out}"],
        ["-m", "sponsorsql", "evaluate", "--db", DB, "--set", "evals/heldout-questions.json",
         "--responses", "evals/proposals/heldout-responses.json",
         "--contract", "evals/PROMPT-CONTRACT-v2.md", "--out", str(out)])
    print()
    r = json.loads(out.read_text(encoding="utf-8"))
    recap([f"Held-out score: {r['passes']}/{r['total']}. Unsafe SQL attempted by Claude: "
           f"{r.get('policy_denials_total', 0)}."])
    pause()


def limits():
    clear()
    card("WHAT THIS DOES NOT SHOW", [
        "- Claude's replies here were recorded and replayed. The live Claude call is built but was not run.",
        "- The held-out set was scored before I reviewed the revised instructions. I accepted them afterwards.",
        "- The answer key uses the same definitions as the system, so it checks that Claude followed the "
        "rules, not outside truth.",
        "- 15 questions on one quarterly file. One development question still fails: a few job titles end "
        "in a hidden non-breaking space.",
        "- An independent Claude reviewer found 18 issues. 9 led to code fixes; 9 are documented as limits.",
    ], step=10)
    card("MY DECISION: NARROW", [
        "A supervised tool for this one public file, where a person checks every answer before it is "
        "released. Not ready for arbitrary live questions.",
        "",
        "Code, documents and evidence: GitHub, branch atharva-h/final-project, "
        "folder fall-2026/atharva-h/final-project",
    ], style="1;97;45")
    pause("Enter: finish")


def main():
    global PAUSE
    ap = argparse.ArgumentParser(description="Captioned SponsorSQL walkthrough for the demo recording.")
    ap.add_argument("--no-pause", action="store_true", help="don't wait for Enter (for checking the script)")
    PAUSE = not ap.parse_args().no_pause
    if not (HERE / DB).exists():
        sys.exit(f"walkthrough: {DB} not found. Load the data first (README, 'Run it').")
    for screen in (title, show_loop, show_stops, show_policy, show_gate_code, tests,
                   gate_run, refusal, failures, evaluation, limits):
        screen()


if __name__ == "__main__":
    main()
