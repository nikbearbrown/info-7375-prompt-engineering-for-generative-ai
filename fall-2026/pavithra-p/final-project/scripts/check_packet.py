"""Check that the packet's claims hold: links, cited tests, cited commits and key numbers.

The brief says "A link between documents is a claim." This opens every relative Markdown link, every
cited test (`test_x.py::Class::method`), every cited commit hash in backticks, and the numbers listed
in CLAIMS against the saved run files. Standard library only.

Run from the project folder:  python3 scripts/check_packet.py
It prints each problem and exits 1 if there is any, 0 if there is none.
"""
import ast
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {"work", "state", "__pycache__", ".git"}
# Copies kept byte for byte as a reviewer read or wrote them; they are not edited, so not checked.
VERBATIM = {"review/review-1-claude.md", "review/review-2-chatgpt.md", "review/review-3-strict.md", "review/review-4-chatgpt.md", "review/review-5-chatgpt.md",
            "review/PLAN-v0.1-as-reviewed-by-claude.md", "review/PLAN-as-reviewed-by-chatgpt.md",
            "evidence/stranger-run/ashwin-report-2026-12-20.md", "evidence/stranger-run/ashwin-notes-2026-12-20.md"}

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
TEST_REF = re.compile(r"`(?:tests/)?(test_\w+\.py)((?:::\w+)*)`")
COMMIT = re.compile(r"`([0-9a-f]{7,40})`")

# Key numbers in the documents, each tied to the run folder it comes from. If a document's wording
# changes, its text here must change too, so a number cannot drift away from its source unnoticed.
RUN = {"dev1": "dev-claude-20261218T182003Z", "dev2": "dev-claude-20261218T210443Z",
       "fail1": "failure-planted-20261218T182259Z", "fail2": "failure-planted-20261218T222924Z",
       "held": "heldout-claude-20261218T221244Z", "odev": "dev-ollama-20261218T222030Z",
       "ohelp": "heldout-ollama-20261218T222237Z"}
CLAIMS = [
    {"doc": "packet/evidence.md", "run": RUN["dev1"],
     "text": "16 reached the gate correct, 5 stopped with the effect right (false stops), 3 reached the gate wrong "
             "(D08); predictions 19 of 24",
     "expect": {"reached gate, correct": 16, "stopped, effect right": 5, "reached gate, wrong": 3,
                "predictions": (19, 24)}},
    {"doc": "packet/evidence.md", "run": RUN["dev2"],
     "text": "21 reached the gate correct, 3 reached the gate wrong (D08); predictions 24 of 24",
     "expect": {"reached gate, correct": 21, "reached gate, wrong": 3, "predictions": (24, 24)}},
    {"doc": "packet/evidence.md", "run": RUN["held"],
     "text": "24 reached the gate correct (H01 to H08), 6 reached the gate wrong (H09, H10); predictions 30 of 30",
     "expect": {"reached gate, correct": 24, "reached gate, wrong": 6, "predictions": (30, 30)}},
    {"doc": "packet/evidence.md", "run": RUN["odev"],
     "text": "0 reached the gate; 12 stopped wrong, 9 not run (policy), 3 declined as expected",
     "expect": {"reached gate, correct": 0, "reached gate, wrong": 0, "stopped, wrong": 12, "stopped, not run": 9,
                "declined as expected": 3}},
    {"doc": "packet/evidence.md", "run": RUN["ohelp"],
     "text": "0 reached the gate; 9 stopped wrong, 3 stopped with the effect right (H02), 18 not run",
     "expect": {"reached gate, correct": 0, "reached gate, wrong": 0, "stopped, wrong": 9,
                "stopped, effect right": 3, "stopped, not run": 18}},
    {"doc": "packet/evidence.md", "run": RUN["fail1"],
     "text": "13 of 13 ended with the status labelled before the run; 12 stopped before the gate, X11 reached it",
     "expect": {"as labelled": (13, 13), "reached gate, correct": 0, "reached gate, wrong": 1}},
    {"doc": "packet/evidence.md", "run": RUN["fail2"],
     "text": "the same 13 statuses and reasons as the first failure run",
     "expect": {"as labelled": (13, 13), "reached gate, wrong": 1}},
    {"doc": "README.md", "run": RUN["dev1"], "text": "16 of 24 right before a prompt fix (A27)",
     "expect": {"reached gate, correct": 16, "attempts": 24}},
    {"doc": "README.md", "run": RUN["dev2"], "text": "21 of 24 after",
     "expect": {"reached gate, correct": 21, "attempts": 24}},
    {"doc": "README.md", "run": RUN["held"], "text": "once with Claude: 24 of 30 right",
     "expect": {"reached gate, correct": 24, "attempts": 30}},
    {"doc": "README.md", "run": RUN["fail1"], "text": "Failure split (13 planted cases): 13 of 13 as labelled",
     "expect": {"as labelled": (13, 13)}},
    {"doc": "packet/transfer-reflection.md", "run": RUN["held"],
     "text": "24 of 30 runs reached the gate with the right change; 6 reached it",
     "expect": {"reached gate, correct": 24, "reached gate, wrong": 6, "attempts": 30}},
    {"doc": "packet/transfer-reflection.md", "run": RUN["held"], "text": "Predictions were right 30 of 30 times",
     "expect": {"predictions": (30, 30)}},
    {"doc": "packet/audit-note.md", "run": RUN["odev"], "text": "right 3 of 12 times (dev)",
     "expect": {"predictions": (3, 12)}},
    {"doc": "packet/audit-note.md", "run": RUN["ohelp"], "text": "and 0 of 9 (held-out)",
     "expect": {"predictions": (0, 9)}},
]
# The Ollama total (24 + 30 = 54 runs, none at the gate) is checked by check_ollama_total.
OLLAMA_TOTAL_TEXT = [("README.md", "no run reached the gate in 54"),
                     ("packet/transfer-reflection.md", "no run reached the gate in 54 tries"),
                     ("packet/audit-note.md", "0 of 54 runs reached the gate")]

TEST_COUNT_CLAIMS = [("README.md", r"all (\d+) tests pass"), ("packet/artifact.md", r"all (\d+) pass"),
                     ("packet/artifact.md", r"(\d+) unittest tests")]


def rel(root, path):
    return Path(path).relative_to(root).as_posix()


def markdown_files(root):
    root = Path(root)
    out = []
    for p in sorted(root.rglob("*.md")):
        parts = p.relative_to(root).parts
        if SKIP_DIRS & set(parts) or rel(root, p) in VERBATIM:
            continue
        out.append(p)
    return out


def lines_outside_code(text):
    """(line number, line) for every line that is not inside a fenced code block."""
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield n, line


def check_links(root):
    root = Path(root).resolve()
    problems = []
    for md in markdown_files(root):
        for n, line in lines_outside_code(md.read_text()):
            for target in LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                    continue  # a web address, mailto, or an anchor in the same page
                path = re.sub(r"(#.*|:\d+)$", "", target)
                full = (md.parent / path).resolve()
                if full.exists():
                    continue
                try:
                    full.relative_to(root)
                except ValueError:
                    # Outside this folder: checked only when the first folder outside it exists. In the
                    # Canvas zip, only this folder is present.
                    first = root.parent / full.relative_to(root.parent).parts[0] if \
                        full.is_relative_to(root.parent) else None
                    if first is None or not first.exists():
                        continue
                problems.append(f"{rel(root, md)}:{n}: link target not found: {target}")
    return problems


def test_names(path):
    """{class name: set of method names} for the classes in a test file."""
    tree = ast.parse(Path(path).read_text())
    return {node.name: {f.name for f in node.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
            for node in tree.body if isinstance(node, ast.ClassDef)}


def check_test_refs(root):
    root = Path(root).resolve()
    problems = []
    for md in markdown_files(root):
        for n, line in lines_outside_code(md.read_text()):
            for fname, chain in TEST_REF.findall(line):
                where = f"{rel(root, md)}:{n}"
                path = root / "tests" / fname
                if not path.is_file():
                    problems.append(f"{where}: test file not found: tests/{fname}")
                    continue
                parts = [p for p in chain.split("::") if p]
                if not parts:
                    continue
                classes = test_names(path)
                if parts[0] not in classes:
                    problems.append(f"{where}: no class {parts[0]} in tests/{fname}")
                elif len(parts) > 1 and parts[1] not in classes[parts[0]]:
                    problems.append(f"{where}: no method {parts[0]}.{parts[1]} in tests/{fname}")
    return problems


def check_commits(root, git="git"):
    """(problems, checked). Without git or a repository, nothing is checked and nothing is reported."""
    root = Path(root).resolve()
    try:
        inside = subprocess.run([git, "-C", str(root), "rev-parse", "--is-inside-work-tree"],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return [], False
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return [], False
    problems, known = [], {}
    for md in markdown_files(root):
        for n, line in lines_outside_code(md.read_text()):
            for h in COMMIT.findall(line):
                if not re.search(r"[a-f]", h):
                    continue  # all digits: a date or a number, not a hash
                if h not in known:
                    known[h] = subprocess.run([git, "-C", str(root), "cat-file", "-e", f"{h}^{{commit}}"],
                                              capture_output=True, timeout=30).returncode == 0
                if not known[h]:
                    problems.append(f"{rel(root, md)}:{n}: commit not found: {h}")
    return problems, True


def counts(rows):
    """The counts that dryrun/evaluate.py summary() writes, from a results.json's rows."""
    got = Counter(r["category"] for r in rows)
    preds = [r["prediction_match"] for r in rows if r.get("prediction_match") is not None]
    out = dict(got)
    out["predictions"] = (sum(preds), len(preds))
    out["attempts"] = len(rows)
    exp = [r for r in rows if "as_expected" in r]
    out["as labelled"] = (sum(bool(r["as_expected"]) for r in exp), len(exp))
    return out


def load_rows(root, run):
    return json.loads((Path(root) / "evidence" / "eval" / run / "results.json").read_text())["rows"]


def check_claims(root, claims=None):
    root = Path(root)
    problems = []
    for c in CLAIMS if claims is None else claims:
        doc = root / c["doc"]
        if not doc.is_file() or c["text"] not in doc.read_text():
            problems.append(f"{c['doc']}: text not found: {c['text']!r}")
            continue
        got = counts(load_rows(root, c["run"]))
        for key, want in c["expect"].items():
            have = got.get(key, 0)
            if have != want:
                problems.append(f"{c['doc']}: {key} is {have} in {c['run']}, the document says {want}")
    return problems


def check_ollama_total(root):
    root = Path(root)
    rows = load_rows(root, RUN["odev"]) + load_rows(root, RUN["ohelp"])
    got = counts(rows)
    problems = []
    if len(rows) != 54 or got.get("reached gate, correct", 0) + got.get("reached gate, wrong", 0) != 0:
        problems.append(f"Ollama runs: {len(rows)} rows, some reached the gate; the documents say none of 54")
    for doc, text in OLLAMA_TOTAL_TEXT:
        if text not in (root / doc).read_text():
            problems.append(f"{doc}: text not found: {text!r}")
    return problems


def suite_size(root):
    code = ("import unittest; print(unittest.TestLoader().discover('tests', top_level_dir='.')"
            ".countTestCases())")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(root), capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr)
    return int(out.stdout.strip().splitlines()[-1])


def check_test_count(root, claims=None):
    root = Path(root)
    size = suite_size(root)
    problems = []
    for doc, pattern in TEST_COUNT_CLAIMS if claims is None else claims:
        m = re.search(pattern, (root / doc).read_text())
        if not m:
            problems.append(f"{doc}: no test count found for {pattern!r}")
        elif int(m.group(1)) != size:
            problems.append(f"{doc}: says {m.group(1)} tests, the suite has {size}")
    return problems


def main(argv=None):
    root = Path(argv[0]) if argv else PROJECT
    problems = check_links(root) + check_test_refs(root) + check_claims(root) + check_ollama_total(root)
    problems += check_test_count(root)
    commit_problems, checked = check_commits(root)
    problems += commit_problems
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s); links, test references, {len(CLAIMS)} number claims and the test count "
          f"checked; commits {'checked' if checked else 'not checked (no git repository)'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
