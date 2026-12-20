"""Plant mistakes in private mode (PERSONAL.md) in a copy of the code, one at a time, and check the tests catch each.

The same approach as tools/mutants.py (exact text swaps on a copy; a mutant is caught when a test fails), and it
reuses that tool's list of copied folders, plus PERSONAL.md for the private gate's table check. Only the private-mode
tests (tests/test_personal_*.py) run, on the unbroken copy first and then against each mutant, so each mistake
must be caught by them on their own. (The whole suite needs more of the repo than tools/mutants.py copies, such as
js3/filter-run/ and PLAN.md, and it runs in the repo itself.) The repo itself is never touched.

Usage (from the repo root):  python3 tools/personal_mutants.py
Exit 0 when every mutant is caught, 1 when one survives, 2 when the unbroken copy fails or a mutant's target
text is not found exactly once.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutants  # noqa: E402  (tools/mutants.py: its COPIED list and run_tests)
import os  # noqa: E402
import subprocess  # noqa: E402

REPO = mutants.REPO
P = "job_agent/personal/"

# (label, file, old text, new text)
MUTANTS = [
    # The five blockers, and silence.
    ("silence about sponsorship blocks", P + "assess.py",
     '"says sponsorship is not offered"), kind="blocker"))\n    return found\n',
     '"says sponsorship is not offered"), kind="blocker"))\n    return found or [dict(_blocker("sponsorship", '
     '"descriptionPlain", "", None, "says nothing"), kind="blocker")]\n'),
    ("a refusal limited to other candidates blocks", P + "assess.py",
     "        if match and _LIMITED_REFUSAL.search(sentence):", "        if False:"),
    ("any 'sponsor' blocks", P + "assess.py",
     "    re.compile(rf\"\\b{_NEG}\\b(?:{_GAP}", "    re.compile(r\"sponsor\"),\n    re.compile(rf\"\\b{_NEG}\\b(?:{_GAP}"),
    ("a question is read as a refusal", P + "assess.py",
     '        if sentence.rstrip().endswith("?") or any(phrase in lowered for phrase in NOT_A_REFUSAL):',
     '        if any(phrase in lowered for phrase in NOT_A_REFUSAL):'),
    ("the negation window crosses a semicolon", P + "assess.py",
     '_GAP = r"[\\s/]+"', '_GAP = r"\\W+"'),
    ("past dates are read as start dates", P + "assess.py",
     "if (y, m) >= (today.year, today.month)]", "if True]"),
    ("any early start option blocks", P + "assess.py",
     "    return max(future, key=lambda d: d[:2]) if future else None",
     "    return min(future, key=lambda d: d[:2]) if future else None"),
    ("an open-ended start blocks", P + "assess.py",
     " or _NOT_A_START.search(sentence) or _OPEN_ENDED.search(sentence):", " or _NOT_A_START.search(sentence):"),
    ("benefits and hiring sentences are read as start dates", P + "assess.py",
     "    if not _START_WORD.search(sentence) or _NOT_A_START.search(sentence) or _OPEN_ENDED",
     "    if not _START_WORD.search(sentence) or _OPEN_ENDED"),
    ("a hedged or wanted status blocks", P + "assess.py",
     "        if _REQUIREMENT.search(sentence) and not _HEDGE.search(sentence) and not _SOFT.search(sentence):",
     "        if _REQUIREMENT.search(sentence):"),
    ("equal-opportunity wording blocks", P + "assess.py",
     "        if not terms or _EEO.search(sentence):", "        if not terms:"),
    ("a cap is compared in years, not months", P + "assess.py",
     "            if months < have:", "            if months < have * 12:"),
    ("a ceiling is read as years asked", P + "assess.py",
     "        if any(p.search(sentence) for p in CAPS):\n            continue\n        found += rule.years_asked(sentence)",
     "        found += rule.years_asked(sentence)"),
    ("graduation is compared with the earliest start", P + "assess.py",
     '    grad = profile["availability"]["graduation"]', '    grad = profile["availability"]["earliest_full_time_start"]'),
    ("an open-ended graduation window blocks", P + "assess.py",
     "        if named and not _OPEN_ENDED.search(sentence):", "        if named:"),
    ("the abbreviation rule is not applied", P + "text.py",
     '            if current.endswith(".") and _ends_with_abbreviation(current):', "            if False:"),
    # Lanes, catches and places.
    ("a posting with no title is judged", P + "assess.py",
     '    if posting.get("_cannot_tell"):  # FILTER.md v1.0', '    if False:  # FILTER.md v1.0'),
    ("outside words are read in the whole title", P + "assess.py",
     '    outside = None if software else next((w for w in prefs["outside_lanes"] if has_word(part, w)), None)',
     '    outside = None if software else next((w for w in prefs["outside_lanes"] if has_word(title, w)), None)'),
    ("role words are read in the whole title", P + "assess.py",
     '    included = next((p for p in prefs["title_includes"] if has_word(part, p)), None)',
     '    included = next((p for p in prefs["title_includes"] if has_word(title, p)), None)'),
    ("another job in the role part does not move a title out", P + "assess.py",
     "    if included is None and not any(has_word(part, noun) for noun in ROLE_NOUNS):", "    if included is None:"),
    ("a software role can be moved outside the lanes", P + "assess.py",
     "    software = any(has_word(part, w) for w in SOFTWARE_WORDS)", "    software = False"),
    ("a catch is hidden like an outside posting", P + "digest.py",
     '    return {"blocked": "blocked", "catch": "catches", "fits": "fits"}[verdict["place"]]',
     '    return {"blocked": "blocked", "catch": "outside", "fits": "fits"}[verdict["place"]]'),
    ("short skills match without their capitals", P + "assess.py",
     "    if len(skill) <= 3:", "    if False:"),
    ("Cambridge, United Kingdom reads as Cambridge, MA", P + "places.py",
     '        if not abroad and country in ("", "united states", "us", "usa"):',
     '        if country in ("", "united states", "us", "usa"):'),
    # Applications, the digest and the run.
    ("a posting you applied to shows as new", P + "digest.py",
     '    if item.get("applied"):\n        return "applied"\n', ""),
    ("a title with no software word and no skill in the text fits", P + "assess.py",
     "    if not any(has_word(title, w) for w in CODE_TITLE_WORDS) and not skills_named(title, text, profile):",
     "    if False:"),
    ("the not-clearly-software catch ignores your skills", P + "assess.py",
     "    if not any(has_word(title, w) for w in CODE_TITLE_WORDS) and not skills_named(title, text, profile):",
     "    if not any(has_word(title, w) for w in CODE_TITLE_WORDS):"),
    ("the not-clearly-software catch ignores the title", P + "assess.py",
     "    if not any(has_word(title, w) for w in CODE_TITLE_WORDS) and not skills_named(title, text, profile):",
     "    if not skills_named(title, text, profile):"),
    ("the repost check is skipped", P + "run.py",
     '"repost": None if exact else applied.repost(board.system, board.name, board.company, posting),',
     '"repost": None,'),
    ("Not applied counts as applied", P + "applications.py",
     'APPLIED_STATUSES = ("Applied", "Applied?",', 'APPLIED_STATUSES = ("Not applied", "Applied", "Applied?",'),
    ("an import overwrites the last one", P + "applications.py",
     '    with open(target, "x", encoding="utf-8") as handle:', '    with open(target, "w", encoding="utf-8") as handle:'),
    ("the exit line comes before the counts line", P + "digest.py",
     '    out = [data["counts_line"], "", data["exit_line"], "",', '    out = [data["exit_line"], "", data["counts_line"], "",'),
    ("a quiet day prints nothing", P + "digest.py",
     '    lines = [data["counts_line"], data["exit_line"]]',
     '    lines = [data["counts_line"], data["exit_line"]] if data["counts"]["new"] else []'),
    ("postings are sorted stalest first", P + "digest.py",
     "    for item in sorted(items, key=sort_key):", "    for item in sorted(items, key=sort_key, reverse=True):"),
    ("no pause between boards", P + "run.py", "        if index and pause:", "        if False:"),
    ("private runs may call Claude", P + "limits.py", "MAX_CLAUDE_CALLS = 0", "MAX_CLAUDE_CALLS = 20"),
    # The approval and the private folder.
    ("a board list with no approval runs", P + "boards.py",
     "    if not isinstance(approval, dict) or not all(", "    if False and not all("),
    ("a board list changed after its approval runs", P + "boards.py",
     '    if approval["fingerprint"] != fingerprint(data["boards"]):', "    if False:"),
    ("a private folder inside the repo is accepted", P + "privacy.py",
     "    if root == repo or repo in root.parents:", "    if root == repo:"),
    ("a symlink into the repo is not resolved", P + "privacy.py",
     "    root = given.resolve()", "    root = given.absolute()"),
    ("a folder inside a git work tree is accepted", P + "privacy.py",
     "    if work_tree is not None:", "    if False:"),
    ("a private run may write the profile", P + "privacy.py",
     "write_roots=[RUNS, STATE], read_roots", "write_roots=[RUNS, STATE, PROFILE], read_roots"),
    ("private files are written without the marker", P + "privacy.py",
     '    return {"_private": MARKER, **{k: v for k, v in data.items() if k != "_private"}}',
     "    return dict(data)"),
    ("more countable months than the years allow pass", P + "profile.py",
     "        if months > (years + 1) * 12:", "        if False:"),
    ("contact fields are kept", P + "profile.py",
     "    contact = [field for field in CONTACT_FIELDS if field in data]", "    contact = []"),
    ("the leak scan ignores the marker", P + "leaks.py", "        if privacy.MARKER in text:", "        if False:"),
    ("the leak scan ignores private links", P + "leaks.py", "        if _links(text) & private_only:", "        if False:"),
]


def run_personal_tests(work: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    args = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-p", "test_personal_*.py"]
    try:
        return subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, "", "the tests did not end within 600 s")


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="job-agent-personal-mutants-"))
    try:
        for item in mutants.COPIED:
            shutil.copytree(REPO / item, work / item, ignore=shutil.ignore_patterns("__pycache__"))
        for item in (*mutants.COPIED_FILES, "PERSONAL.md"):
            shutil.copy2(REPO / item, work / item)
        for label, file, old, new in MUTANTS:
            text = (work / file).read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"{label}: the text to break is not found exactly once in {file}")
                return 2
            compile(text.replace(old, new), file, "exec")
        baseline = run_personal_tests(work)
        if baseline.returncode != 0:
            print("the unbroken copy FAILS its tests:\n" + baseline.stderr[-3000:])
            return 2
        print("unbroken copy passes")
        survived = []
        for label, file, old, new in MUTANTS:
            path = work / file
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace(old, new), encoding="utf-8")
            try:
                result = run_personal_tests(work)
            finally:
                path.write_text(original, encoding="utf-8")
            caught = result.returncode != 0
            failing = [line.split(" (")[0] for line in result.stderr.splitlines() if line.startswith(("FAIL:", "ERROR:"))]
            detail = f"{len(failing)} failing, first {failing[0]}" if failing else ""
            print(f"{'caught  ' if caught else 'SURVIVED'}  {label}   {detail}")
            if not caught:
                survived.append(label)
        print(f"\n{len(MUTANTS) - len(survived)} of {len(MUTANTS)} planted mistakes caught")
        return 1 if survived else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
