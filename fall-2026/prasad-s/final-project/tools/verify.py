"""Verify the whole project folder offline, in one command (tests/expected/verify_cases.md V1-V7 and its two
amendments of 2026-12-17; Build 6). Run from the project folder:

    python3.13 -B tools/verify.py

It takes no arguments (-h or --help prints this text). It runs twelve checks in order; each prints one
line, "PASSED: ...", "FAILED: ..." with one indented line per problem, or "SKIPPED: sibling corpus folders
not present". A check that fails, or stops on an error, never stops the checks after it.

     1. sealed ids hash      vault/final_heldout_ids.tsv hashes to vault/final_heldout_ids.sha256's value
     2. labels hash          vault/final_labels.tsv hashes to vault/final_labels.sha256's value
     3. seal re-derivation   tools/seal_draw.py verify exits 0 and prints exactly "ok"        (needs the corpus)
     4. final report         tools/eval_final.py rebuild exits 0 and prints "identical: ..."
     5. final report from    tools/eval_final.py rebuild --from-corpus, the same              (needs the corpus)
        the corpus
     6. pair report          tools/pair.py rebuild exits 0 and prints "identical: eval/pair/report.md"
     7. approvals.tsv        every line has nine tab-separated columns (no JSON check: amendment 2)
     8. outbox/receipts.tsv  every line has nine tab-separated columns
     9. approved copies      every file in proposals/approved/ is named <64 hex>.md and hashes to its name
    10. outbox copies        every outbox/<64 hex>.md hashes to its name and is byte for byte the approved
                             copy of the same name in proposals/approved/
    11. tests                the unittest suite, run by this same interpreter in a temporary copy of the
                             folder outside it; the count and the result are read from unittest's output
    12. nothing written      every folder and every file's SHA-256 under the project (.git aside) is the same
                             after check 11 as before check 1

The hashes of checks 1, 2 and 12 are computed here; no sealed file's contents, id or title is printed.
Checks 3 to 6 run the project's own tools and show only their status lines (file names, "ok",
"identical", "differs"), which never hold an id or posting text. The counts in checks 7 to 11 come from
the files, never from constants. Hidden files (a leading ".", such as Finder's .DS_Store) are not copies.
A missing record file, folder, hash file or report fails its check; it is never skipped.

Checks 3 and 5 read the corpus in the sibling folders ../js1-contract-and-watch/ and ../js2-loop-tools-diff/
(tools/seal_draw.py's J1 and J2). When either folder is absent, as in a zip of this folder alone, both are
reported "SKIPPED: sibling corpus folders not present", and every other check still runs. No check uses
git, so a copy with no .git folder and no enclosing repository is verified the same way (V4).

The summary counts passed, failed and skipped checks, and says "Full verification" only when nothing was
skipped; otherwise "Partial verification", with the skipped checks counted as not run, never as passed.
Exit status: 0 when no check failed, 1 when any check failed, 2 when the command refuses (an argument, or
a Python older than 3.11).

Writes nothing in the project (V6). This script imports only the standard library, nothing from the
project, and sets sys.dont_write_bytecode; every process it starts runs with -B and
PYTHONDONTWRITEBYTECODE=1, from the project folder (checks 3-6) or from the temporary copy (check 11). The
copy is made with shutil.copytree in a tempfile.TemporaryDirectory outside the project, leaving out .git,
every __pycache__, vault/ and eval/judge_replies/ (amendment 2: the tests must not depend on the sealed data
or the saved judge replies), and is removed when the check ends, whatever its result. Check 12 shows on
every run that the tree is unchanged.

Python 3.9 (the Mac's /usr/bin/python3) can read this whole file, and the version is checked before any
other import: an older Python prints exactly "refused: Python 3.11 or newer is required; nothing written."
and exits 2 (V5).
"""

import sys

if sys.version_info < (3, 11):
    sys.stdout.write("refused: Python 3.11 or newer is required; nothing written.\n")
    sys.exit(2)

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIBLINGS = ("js1-contract-and-watch", "js2-loop-tools-diff")  # tools/seal_draw.py's J1 and J2, as folder names
SKIPPED_NO_CORPUS = "sibling corpus folders not present"
PASSED, FAILED, SKIPPED = "PASSED", "FAILED", "SKIPPED"
COLUMNS = 9  # approvals.tsv (tools/gate.py COLUMNS) and outbox/receipts.tsv (tools/handoff.py COLUMNS)
APPROVALS = "approvals.tsv"
RECEIPTS = "outbox/receipts.tsv"
APPROVED_DIR = "proposals/approved"
OUTBOX_DIR = "outbox"
COPY_LEAVES_OUT = (".git", "vault", "eval/judge_replies")  # and every __pycache__
TOOL_TIMEOUT = 1800  # seconds, for each tool run and for the test suite
NO_ARGUMENTS = "refused: verify takes no arguments; nothing written."
_HASH_LINE = re.compile(r"([0-9a-f]{64})  (\S+)")
_COPY_NAME = re.compile(r"[0-9a-f]{64}\.md")
_RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)


class Result:
    def __init__(self, status, summary, details=()):
        self.status, self.summary, self.details = status, summary, list(details)


def child_env():
    """The environment of every process verify starts: no bytecode written anywhere."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def siblings_present(root):
    return all((Path(root).parent / name).is_dir() for name in SIBLINGS)


# ---------------------------------------------------------------- checks 1 and 2: the hashes

def hash_check(root, target, hash_file, named):
    """target hashes to the one "<sha256>  <named>" line of hash_file."""
    try:
        lines = (Path(root) / hash_file).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return Result(FAILED, f"{hash_file} not found")
    except (OSError, UnicodeDecodeError) as exc:
        return Result(FAILED, f"{hash_file} cannot be read ({type(exc).__name__})")
    match = _HASH_LINE.fullmatch(lines[0]) if len(lines) == 1 else None
    if match is None or match.group(2) != named:
        return Result(FAILED, f"{hash_file} is not one line \"<sha256>  {named}\"")
    try:
        actual = sha256(Path(root) / target)
    except OSError as exc:
        return Result(FAILED, f"{target} cannot be read ({type(exc).__name__})")
    if actual != match.group(1):
        return Result(FAILED, f"{target} does not match {hash_file}")
    return Result(PASSED, f"{target} matches {hash_file}")


def check_sealed_ids(root):
    return hash_check(root, "vault/final_heldout_ids.tsv", "vault/final_heldout_ids.sha256",
                      "vault/final_heldout_ids.tsv")


def check_labels(root):
    return hash_check(root, "vault/final_labels.tsv", "vault/final_labels.sha256", "final_labels.tsv")


# ---------------------------------------------------------------- checks 3 to 6: the project's own tools

def run_tool(root, script, *args):
    """(exit status, stdout, stderr) of python -B tools/<script> <args>, run from the project folder."""
    result = subprocess.run([sys.executable, "-B", str(Path(root) / "tools" / script), *args], cwd=str(root),
                            env=child_env(), capture_output=True, text=True, timeout=TOOL_TIMEOUT)
    return result.returncode, result.stdout, result.stderr


def tool_check(root, script, args, passes, needs_corpus=False):
    if needs_corpus and not siblings_present(root):
        return Result(SKIPPED, SKIPPED_NO_CORPUS)
    try:
        code, out, err = run_tool(root, script, *args)
    except subprocess.TimeoutExpired:
        return Result(FAILED, f"tools/{script} did not finish within {TOOL_TIMEOUT} s")
    shown = [line for line in out.splitlines() if line.strip()]
    if code == 0 and passes(shown):
        return Result(PASSED, f"tools/{script} {' '.join(args)}: exit 0", shown)
    problems = shown + [line for line in err.splitlines() if line.strip()]
    return Result(FAILED, f"tools/{script} {' '.join(args)}: exit {code}", problems or ["(no output)"])


def _identical(prefix):
    return lambda shown: bool(shown) and shown[-1].startswith(prefix) and not any(
        line.startswith("differs:") for line in shown)


def check_seal_rederivation(root):
    return tool_check(root, "seal_draw.py", ("verify",), lambda shown: shown == ["ok"], needs_corpus=True)


def check_final_report(root):
    return tool_check(root, "eval_final.py", ("rebuild",), _identical("identical: eval/final/report.md"))


def check_final_report_from_corpus(root):
    return tool_check(root, "eval_final.py", ("rebuild", "--from-corpus"), _identical("identical: eval/final/report.md"),
                      needs_corpus=True)


def check_pair_report(root):
    return tool_check(root, "pair.py", ("rebuild",), lambda shown: shown == ["identical: eval/pair/report.md"])


# ---------------------------------------------------------------- checks 7 and 8: the records

def columns_check(root, rel):
    """Every line of rel has nine tab-separated columns; each line that does not is named."""
    try:
        text = (Path(root) / rel).read_bytes().decode("utf-8")
    except FileNotFoundError:
        return Result(FAILED, f"{rel} not found")
    except (OSError, UnicodeDecodeError) as exc:
        return Result(FAILED, f"{rel} cannot be read as UTF-8 ({type(exc).__name__})")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    bad = [f"{rel}, line {number}: {len(line.split(chr(9)))} columns, not {COLUMNS}"
           for number, line in enumerate(lines, start=1) if len(line.split("\t")) != COLUMNS]
    if bad:
        return Result(FAILED, f"{len(bad)} of {len(lines)} lines without {COLUMNS} columns", bad)
    return Result(PASSED, f"{len(lines)} lines, each with {COLUMNS} columns")


def check_approvals(root):
    return columns_check(root, APPROVALS)


def check_receipts(root):
    return columns_check(root, RECEIPTS)


# ---------------------------------------------------------------- checks 9 and 10: the copies

def _entries(folder, leave_out=()):
    return sorted(p for p in folder.iterdir() if not p.name.startswith(".") and p.name not in leave_out)


def _copy_problem(path, shown):
    """Why path is not a copy named by its own fingerprint, or None."""
    if path.is_symlink() or not path.is_file():
        return f"{shown}: not a regular file"
    if not _COPY_NAME.fullmatch(path.name):
        return f"{shown}: not named <64 hex characters>.md"
    if sha256(path) != path.name[:-3]:
        return f"{shown}: does not hash to its name"
    return None


def check_approved_copies(root):
    folder = Path(root) / APPROVED_DIR
    if not folder.is_dir():
        return Result(FAILED, f"{APPROVED_DIR}/ not found")
    entries = _entries(folder)
    problems = [p for p in (_copy_problem(path, f"{APPROVED_DIR}/{path.name}") for path in entries) if p]
    if problems:
        return Result(FAILED, f"{len(problems)} of {len(entries)} approved copies", problems)
    return Result(PASSED, f"{len(entries)} approved copies, each hashing to its name")


def check_outbox_copies(root):
    folder = Path(root) / OUTBOX_DIR
    if not folder.is_dir():
        return Result(FAILED, f"{OUTBOX_DIR}/ not found")
    entries = _entries(folder, leave_out=(Path(RECEIPTS).name,))
    problems = []
    for path in entries:
        shown = f"{OUTBOX_DIR}/{path.name}"
        problem = _copy_problem(path, shown)
        if problem is None:
            approved = Path(root) / APPROVED_DIR / path.name
            if not approved.is_file():
                problem = f"{shown}: no approved copy {APPROVED_DIR}/{path.name}"
            elif approved.read_bytes() != path.read_bytes():
                problem = f"{shown}: differs from {APPROVED_DIR}/{path.name}"
        if problem:
            problems.append(problem)
    if problems:
        return Result(FAILED, f"{len(problems)} of {len(entries)} outbox copies", problems)
    return Result(PASSED, f"{len(entries)} outbox copies, each hashing to its name and matching its approved copy")


# ---------------------------------------------------------------- check 11: the tests

def _leave_out(root):
    root = Path(root).resolve()
    left = {}
    for rel in COPY_LEAVES_OUT:
        parent, _, name = rel.rpartition("/")
        left.setdefault(root / parent if parent else root, set()).add(name)

    def ignore(folder, names):
        skip = left.get(Path(folder).resolve(), set())
        return {name for name in names if name in skip or name == "__pycache__"}

    return ignore


def check_tests(root):
    version = ".".join(str(n) for n in sys.version_info[:3])
    with tempfile.TemporaryDirectory(prefix="verify-tests-") as tmp:  # removed on leaving, whatever happens
        copy = Path(tmp) / Path(root).resolve().name
        shutil.copytree(root, copy, symlinks=True, ignore=_leave_out(root))
        try:
            result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                                    cwd=str(copy), env=child_env(), capture_output=True, text=True,
                                    timeout=TOOL_TIMEOUT)
        except subprocess.TimeoutExpired:
            return Result(FAILED, f"the suite did not finish within {TOOL_TIMEOUT} s (Python {version})")
    output = result.stderr
    ran = _RAN.findall(output)
    lines = [line for line in output.splitlines() if line.strip()]
    last = lines[-1] if lines else "(no output)"
    count = f"{ran[-1]} tests" if ran else "no test count"
    summary = f"{count}, {last} (Python {version}, in a temporary copy, now removed)"
    if result.returncode == 0 and ran and last.startswith("OK"):
        return Result(PASSED, summary)
    named = [line for line in lines if line.startswith(("FAIL: ", "ERROR: "))]
    return Result(FAILED, summary, named)


# ---------------------------------------------------------------- check 12: nothing written

def tree(root):
    """{relative path: "dir" | "link -> target" | SHA-256} for everything under root except .git."""
    root = Path(root)
    found = {}
    for folder, dirs, files in os.walk(root):
        here = Path(folder)
        if here == root and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            path = here / name
            found[path.relative_to(root).as_posix()] = ("link -> " + os.readlink(path)) if path.is_symlink() else "dir"
        for name in files:
            path = here / name
            rel = path.relative_to(root).as_posix()
            found[rel] = ("link -> " + os.readlink(path)) if path.is_symlink() else sha256(path)
    return found


def compare_trees(before, after):
    changes = [f"created: {rel}" for rel in sorted(set(after) - set(before))]
    changes += [f"removed: {rel}" for rel in sorted(set(before) - set(after))]
    changes += [f"changed: {rel}" for rel in sorted(set(before) & set(after)) if before[rel] != after[rel]]
    return changes


# ---------------------------------------------------------------- running them

CHECKS = (
    ("sealed ids hash", check_sealed_ids),
    ("labels hash", check_labels),
    ("seal re-derivation (tools/seal_draw.py verify)", check_seal_rederivation),
    ("final report rebuild (tools/eval_final.py rebuild)", check_final_report),
    ("final report rebuild from the corpus (tools/eval_final.py rebuild --from-corpus)", check_final_report_from_corpus),
    ("pair report rebuild (tools/pair.py rebuild)", check_pair_report),
    ("approvals.tsv format", check_approvals),
    ("outbox/receipts.tsv format", check_receipts),
    ("approved copies (proposals/approved/)", check_approved_copies),
    ("outbox copies (outbox/)", check_outbox_copies),
    ("tests (unittest, temporary copy)", check_tests),
)
NOTHING_WRITTEN = "nothing written (the project tree before and after)"


def run_check(function, root):
    try:
        return function(root)
    except Exception as exc:  # one check's error is that check's failure, never the end of the run
        return Result(FAILED, f"the check stopped: {type(exc).__name__}: {exc}")


def report(out, number, name, result):
    out.write(f"{number:2d}. {name}: {result.status}: {result.summary}\n")
    for line in result.details:
        out.write(f"      {line}\n")
    out.flush()


def main(argv=None, root=ROOT, out=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    out = out or sys.stdout
    if argv in (["-h"], ["--help"]):
        out.write(__doc__)
        return 0
    if argv:
        out.write(NO_ARGUMENTS + "\n")
        return 2
    root = Path(root).resolve()
    out.write(f"verify: {root.name} (Python {'.'.join(str(n) for n in sys.version_info[:3])})\n")
    try:
        before, snapshot_error = tree(root), None
    except OSError as exc:
        before, snapshot_error = None, f"the tree could not be read before the checks ({type(exc).__name__})"
    results = []
    for number, (name, function) in enumerate(CHECKS, start=1):
        result = run_check(function, root)
        results.append(result)
        report(out, number, name, result)
    if snapshot_error is None:
        try:
            changes = compare_trees(before, tree(root))
            last = (Result(FAILED, f"{len(changes)} changes in the project tree", changes) if changes else
                    Result(PASSED, f"{len(before)} entries, the same before and after"))
        except OSError as exc:
            last = Result(FAILED, f"the tree could not be read after the checks ({type(exc).__name__})")
    else:
        last = Result(FAILED, snapshot_error)
    results.append(last)
    report(out, len(results), NOTHING_WRITTEN, last)
    counts = {status: sum(1 for r in results if r.status == status) for status in (PASSED, FAILED, SKIPPED)}
    if counts[SKIPPED]:
        scope = (f"Partial verification: {counts[SKIPPED]} checks skipped ({SKIPPED_NO_CORPUS}); a skipped check "
                 "did not run and is not counted as passed.")
    else:
        scope = "Full verification."
    verdict = "Verification failed. " if counts[FAILED] else ""
    out.write(f"summary: {len(results)} checks: {counts[PASSED]} passed, {counts[FAILED]} failed, "
              f"{counts[SKIPPED]} skipped. {verdict}{scope}\n")
    return 1 if counts[FAILED] else 0


if __name__ == "__main__":
    sys.exit(main())
