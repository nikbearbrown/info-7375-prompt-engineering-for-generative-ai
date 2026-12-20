"""Tests for tools/verify.py and the packet wording of tools/approve.py: one test per case in
tests/expected/verify_cases.md, V1 to V10, as its two amendments of 2026-12-17 correct it. Each test checks
one example that works and one that must refuse or be caught.

V1-V7 run the real tools/verify.py as a subprocess, copied into a constructed project folder in a temporary
directory, outside any git repository: constructed vault hash pairs, approvals.tsv, outbox/receipts.tsv,
approved and outbox copies, a constructed eval/judge_replies/ file, a small constructed test suite, and
stubs of tools/seal_draw.py, tools/eval_final.py and tools/pair.py that print a fixed status (the real
rebuilds need the sealed evaluation, which no test reads). The sibling corpus folders are empty folders
beside the project when a test wants them present. Every run gets its own TMPDIR, outside the project, so a
test can see that verify's temporary copy is gone afterwards.

V8-V10 run tools/approve.py in-process on tests/test_packets.py's constructed project (a constructed
proposal and a packet built from it), and V9 runs its --help as a subprocess.

Nothing here reads the real vault, corpus, replies, approvals.tsv, outbox or packets, or opens a socket.
"""

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import test_packets as TP  # a module, so its TestCases are not collected twice
from gate_support import APPROVER

from tools import gate, seal_draw

PROJECT = Path(__file__).resolve().parent.parent
VERIFY = PROJECT / "tools" / "verify.py"
GIT = shutil.which("git")
SYSTEM_PYTHON = Path("/usr/bin/python3")
REFUSAL = "refused: Python 3.11 or newer is required; nothing written.\n"
SKIP_LINE = "SKIPPED: sibling corpus folders not present"
SEALED_MARK = "c-verify-sealed-1"  # the constructed sealed id; never printed
REPLY_MARK = "constructed reply text, not Claude output"
LINE = re.compile(r"^ ?(\d+)\. (.+?): (PASSED|FAILED|SKIPPED): (.*)$")

SEAL_OK = {"verify": (0, "ok\n")}
EVAL_OK = {
    "rebuild": (0, "rebuild mode: plain (constructed stub)\nidentical: eval/final/report.md, eval/final/judge_set.tsv\n"),
    "rebuild --from-corpus": (0, "rebuild mode: from corpus (constructed stub)\nidentical: eval/final/report.md, "
                                 "eval/final/rules.tsv, every reply's checker result, eval/final/judge_set.tsv\n"),
}
PAIR_OK = {"rebuild": (0, "identical: eval/pair/report.md\n")}

STUB = '''"""A constructed stub of tools/{name} (tests/test_verify.py): prints a fixed status."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stub_helper  # noqa: E402,F401  (an import that leaves a __pycache__ unless bytecode is off)

# A process this tool starts itself, without -B: only PYTHONDONTWRITEBYTECODE keeps its import from
# writing tools/__pycache__/ into the project.
subprocess.run([sys.executable, "-c", "import stub_helper"], cwd=HERE, check=True)

OUTPUTS = {outputs!r}
WRITES = {writes!r}
code, text = OUTPUTS.get(" ".join(sys.argv[1:]), (2, "stub: unknown arguments\\n"))
if WRITES:
    with open(WRITES, "w") as handle:
        handle.write("written by a stub\\n")
sys.stdout.write(text)
sys.exit(code)
'''

SUITE = '''import os
import sys
import unittest


class Constructed(unittest.TestCase):
    def test_the_same_interpreter(self):
        self.assertEqual(os.path.realpath(sys.executable), os.path.realpath({executable!r}))

    def test_no_sealed_data_or_replies_in_the_copy(self):
        self.assertFalse(os.path.exists("vault"))
        self.assertFalse(os.path.exists(os.path.join("eval", "judge_replies")))
        self.assertTrue(os.path.exists("approvals.tsv"))

    def test_writes_in_its_own_folder(self):
        with open("written_by_a_test.txt", "w") as handle:
            handle.write("x")
'''
FAILING = '''import unittest


class Failing(unittest.TestCase):
    def test_fails(self):
        self.fail("a constructed failure")
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def approval_line(n):
    return "\t".join([f"2026-12-1{n}T00:00:00Z", "approved", f"packet-constructed-{n}.md", "a" * 64, "",
                      "Constructed", "", "", ""])


def receipt_line(n):
    if n == 2:  # a held receipt with a non-empty ninth column, as in the real file (amendment, V3)
        return "\t".join(["2026-12-12T00:00:00Z", "held", "packet-constructed-2.md", "b" * 64, "", "record", "", "",
                          '{"answer": "escalated"}'])
    return "\t".join([f"2026-12-1{n}T00:00:00Z", "handed off", f"packet-constructed-{n}.md", "c" * 64, "c" * 64, "",
                      "", f"outbox/{'c' * 64}.md", ""])


class Project:
    """A constructed project folder at <tmp>/work/final-project with tools/verify.py copied in."""

    def __init__(self, tmp, siblings=True, approvals=7, receipts=5, copies=3, seal=SEAL_OK, final=EVAL_OK,
                 pair=PAIR_OK, writes=None, failing=False):
        self.base = Path(tmp).resolve() / "work"
        self.root = self.base / "final-project"
        self.temp = Path(tmp).resolve() / "tmpdir"  # verify's TMPDIR, outside the project
        self.temp.mkdir(parents=True)
        tools = self.root / "tools"
        tools.mkdir(parents=True)
        shutil.copy(VERIFY, tools / "verify.py")
        self.write("tools/stub_helper.py", "HELPER = 1\n")
        for name, outputs in (("seal_draw.py", seal), ("eval_final.py", final), ("pair.py", pair)):
            self.write(f"tools/{name}", STUB.format(name=name, outputs=outputs,
                                                    writes=(writes or {}).get(name)))
        self.write("vault/final_heldout_ids.tsv",
                   f"board_key\tid\tgroup\trank\nconstructed:verify\t{SEALED_MARK}\tproduct\t{'0' * 64}\n")
        self.write("vault/final_heldout_ids.sha256",
                   f"{self.sha('vault/final_heldout_ids.tsv')}  vault/final_heldout_ids.tsv\n")
        self.write("vault/final_labels.tsv", f"position\tboard_key\tid\tverdict\n1\tconstructed:verify\t{SEALED_MARK}\tworth\n")
        self.write("vault/final_labels.sha256", f"{self.sha('vault/final_labels.tsv')}  final_labels.tsv\n")
        self.write("eval/judge_replies/constructed.txt", REPLY_MARK + "\n")
        self.write("approvals.tsv", "".join(approval_line(n) + "\n" for n in range(1, approvals + 1)))
        self.write("outbox/receipts.tsv", "".join(receipt_line(n) + "\n" for n in range(1, receipts + 1)))
        (self.root / "proposals" / "approved").mkdir(parents=True)
        self.copies = []
        for n in range(1, copies + 1):
            data = f"constructed packet {n}\n".encode()
            name = f"{sha(data)}.md"
            self.write(f"proposals/approved/{name}", data)
            self.write(f"outbox/{name}", data)
            self.copies.append(name)
        self.write("tests/test_constructed.py", SUITE.format(executable=sys.executable))
        if failing:
            self.write("tests/test_failing.py", FAILING)
        if siblings:
            for name in seal_draw.J1, seal_draw.J2:
                (self.root / name).mkdir(parents=True, exist_ok=True)

    def write(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))

    def sha(self, rel):
        return sha((self.root / rel).read_bytes())

    def run(self, *argv, bytecode_off=True, python=None):
        """(exit status, stdout, stderr) of verify, run from the project folder."""
        env = dict(os.environ)
        env.pop("PYTHONDONTWRITEBYTECODE", None)  # verify must turn bytecode off for its children itself
        env["TMPDIR"] = str(self.temp)
        command = [python or sys.executable, *(["-B"] if bytecode_off else []), str(self.root / "tools" / "verify.py"),
                   *argv]
        result = subprocess.run(command, cwd=str(self.root), env=env, capture_output=True, text=True, timeout=600)
        return result.returncode, result.stdout, result.stderr

    def tree(self):
        """Every folder and every file's SHA-256 under the project, hidden ones included (no git)."""
        found = {}
        for folder, dirs, files in os.walk(self.root):
            for name in dirs:
                found[(Path(folder) / name).relative_to(self.root).as_posix()] = "dir"
            for name in files:
                path = Path(folder) / name
                found[path.relative_to(self.root).as_posix()] = sha(path.read_bytes())
        return found


def checks(out):
    """{number: (name, status, summary, [detail lines])} from verify's output."""
    found, last = {}, None
    for line in out.splitlines():
        match = LINE.match(line)
        if match:
            last = int(match.group(1))
            found[last] = (match.group(2), match.group(3), match.group(4), [])
        elif line.startswith("      ") and last is not None:
            found[last][3].append(line.strip())
    return found


def statuses(out):
    return {number: check[1] for number, check in checks(out).items()}


NAMES = ["sealed ids hash", "labels hash", "seal re-derivation (tools/seal_draw.py verify)",
         "final report rebuild (tools/eval_final.py rebuild)",
         "final report rebuild from the corpus (tools/eval_final.py rebuild --from-corpus)",
         "pair report rebuild (tools/pair.py rebuild)", "approvals.tsv format", "outbox/receipts.tsv format",
         "approved copies (proposals/approved/)", "outbox copies (outbox/)", "tests (unittest, temporary copy)",
         "nothing written (the project tree before and after)"]


class VerifyCase(unittest.TestCase):
    def project(self, **kwargs):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Project(tmp.name, **kwargs)

    def assertNothingSealed(self, text):
        self.assertNotIn(SEALED_MARK, text)
        self.assertNotIn(REPLY_MARK, text)


class V1(VerifyCase):
    def test_V1_everything_passes(self):
        p = self.project()
        code, out, err = p.run()
        self.assertEqual((code, err), (0, ""), out)
        found = checks(out)
        self.assertEqual([found[n][0] for n in sorted(found)], NAMES)  # no check silently omitted
        self.assertEqual(set(statuses(out).values()), {"PASSED"})
        self.assertIn("vault/final_heldout_ids.tsv matches vault/final_heldout_ids.sha256", found[1][2])
        self.assertIn("vault/final_labels.tsv matches vault/final_labels.sha256", found[2][2])
        self.assertEqual(found[3][3], ["ok"])
        self.assertEqual(found[7][2], "7 lines, each with 9 columns")
        self.assertEqual(found[8][2], "5 lines, each with 9 columns")
        self.assertEqual(found[9][2], "3 approved copies, each hashing to its name")
        self.assertTrue(found[10][2].startswith("3 outbox copies"))
        self.assertTrue(found[11][2].startswith("3 tests, OK (Python "), found[11])
        self.assertTrue(out.endswith("summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.\n"))
        self.assertNothingSealed(out)
        # The counts come from the files, never from constants.
        code, out, _ = self.project(approvals=2, receipts=3, copies=1).run()
        self.assertEqual(code, 0, out)
        found = checks(out)
        self.assertEqual((found[7][2], found[8][2], found[9][2]),
                         ("2 lines, each with 9 columns", "3 lines, each with 9 columns",
                          "1 approved copies, each hashing to its name"))
        # Caught: a rebuild that differs, and one that exits 0 without saying identical, both fail.
        final = dict(EVAL_OK, rebuild=(1, "rebuild mode: plain (constructed stub)\ndiffers: eval/final/report.md\n"))
        code, out, _ = self.project(final=final, pair={"rebuild": (0, "")}).run()
        self.assertEqual(code, 1, out)
        found = checks(out)
        self.assertEqual((found[4][1], found[6][1]), ("FAILED", "FAILED"))
        self.assertIn("differs: eval/final/report.md", found[4][3])
        self.assertEqual(found[6][3], ["(no output)"])
        self.assertEqual(found[5][1], "PASSED")  # the other checks still ran
        self.assertIn("summary: 12 checks: 10 passed, 2 failed, 0 skipped. Verification failed. Full verification.",
                      out)
        # Caught: a sealed file that no longer matches its hash, named without its contents.
        for rel, hash_file in (("vault/final_heldout_ids.tsv", "vault/final_heldout_ids.sha256"),
                               ("vault/final_labels.tsv", "vault/final_labels.sha256")):
            with self.subTest(rel):
                p = self.project()
                with open(p.root / rel, "ab") as handle:
                    handle.write(b"x")
                code, out, _ = p.run()
                self.assertEqual(code, 1, out)
                number = 1 if "ids" in rel else 2
                self.assertEqual(checks(out)[number][1:3], ("FAILED", f"{rel} does not match {hash_file}"))
                self.assertNothingSealed(out)


class V2(VerifyCase):
    def test_V2_a_changed_approved_copy(self):
        p = self.project()
        name = p.copies[1]
        self.assertEqual(p.run()[0], 0)  # works: the unchanged copy passes
        with open(p.root / "proposals" / "approved" / name, "ab") as handle:
            handle.write(b"x")  # one byte appended, the name unchanged
        code, out, _ = p.run()
        self.assertEqual(code, 1, out)
        found = checks(out)
        self.assertEqual(found[9][1], "FAILED")
        self.assertEqual(found[9][3], [f"proposals/approved/{name}: does not hash to its name"])
        self.assertEqual(found[10][3], [f"outbox/{name}: differs from proposals/approved/{name}"])
        self.assertEqual(len(found), 12)  # the remaining independent checks still ran
        self.assertEqual({n for n, s in statuses(out).items() if s == "FAILED"}, {9, 10})


class V3(VerifyCase):
    def test_V3_a_malformed_receipt(self):
        p = self.project()
        self.assertEqual(statuses(p.run()[1])[8], "PASSED")  # works: line 2 with its nine columns
        receipts = p.root / "outbox" / "receipts.tsv"
        lines = receipts.read_text(encoding="utf-8").split("\n")
        self.assertNotEqual(lines[1].split("\t")[8], "")  # line 2 is the held receipt, its ninth column not empty
        lines[1] = lines[1].rsplit("\t", 1)[0]  # the ninth column and the tab before it removed
        receipts.write_text("\n".join(lines), encoding="utf-8")
        code, out, _ = p.run()
        self.assertEqual(code, 1, out)
        self.assertEqual(checks(out)[8][1:], ("FAILED", "1 of 5 lines without 9 columns",
                                              ["outbox/receipts.tsv, line 2: 8 columns, not 9"]))
        # V2 and V3 together: both failures in the same run.
        with open(p.root / "proposals" / "approved" / p.copies[0], "ab") as handle:
            handle.write(b"x")
        code, out, _ = p.run()
        self.assertEqual(code, 1)
        found = checks(out)
        self.assertEqual({n for n, c in found.items() if c[1] == "FAILED"}, {8, 9, 10})
        self.assertIn("outbox/receipts.tsv, line 2: 8 columns, not 9", found[8][3])
        self.assertIn(f"proposals/approved/{p.copies[0]}: does not hash to its name", found[9][3])
        self.assertIn("summary: 12 checks: 9 passed, 3 failed, 0 skipped. Verification failed.", out)


class V4(VerifyCase):
    def test_V4_without_the_sibling_folders(self):
        p = self.project(siblings=False)
        self.assertFalse((p.root / ".git").exists())
        if GIT:  # no enclosing repository either; git itself is still installed
            self.assertNotEqual(subprocess.run(["git", "-C", str(p.root), "rev-parse", "--git-dir"],
                                               capture_output=True).returncode, 0)
        code, out, err = p.run()
        self.assertEqual((code, err), (0, ""), out)
        found = checks(out)
        for n in (3, 5):
            self.assertEqual(f"{found[n][1]}: {found[n][2]}", SKIP_LINE)
        self.assertEqual({n for n, s in statuses(out).items() if s == "PASSED"}, set(range(1, 13)) - {3, 5})
        self.assertTrue(out.endswith("summary: 12 checks: 10 passed, 0 failed, 2 skipped. Partial verification: 2 "
                                     "checks skipped (sibling corpus folders not present); a skipped check did not "
                                     "run and is not counted as passed.\n"))
        self.assertNotIn("Full verification", out)
        # One sibling folder alone is not the corpus: still skipped, never run.
        (p.base / "js1-contract-and-watch").mkdir()
        self.assertEqual({n: s for n, s in statuses(p.run()[1]).items() if n in (3, 5)}, {3: "SKIPPED", 5: "SKIPPED"})
        # Caught: a local check still fails without the siblings, and the skips stay skips.
        (p.root / "approvals.tsv").write_text(approval_line(1) + "\textra\n", encoding="utf-8")
        code, out, _ = p.run()
        self.assertEqual(code, 1)
        self.assertEqual(statuses(out)[7], "FAILED")
        self.assertEqual((statuses(out)[3], statuses(out)[5]), ("SKIPPED", "SKIPPED"))


class V5(VerifyCase):
    FORCE = ("import runpy, sys; sys.version_info = {version!r}; sys.argv = ['tools/verify.py'{extra}]; "
             "runpy.run_path('tools/verify.py', run_name='__main__')")

    def forced(self, p, version, extra=""):
        result = subprocess.run([sys.executable, "-B", "-c", self.FORCE.format(version=version, extra=extra)],
                                cwd=str(p.root), capture_output=True, text=True, timeout=120)
        return result.returncode, result.stdout, result.stderr

    def test_V5_unsupported_python_version(self):
        ast.parse(VERIFY.read_text(encoding="utf-8"), feature_version=(3, 9))  # Python 3.9 can read the whole file
        p = self.project()
        before = p.tree()
        self.assertEqual(self.forced(p, (3, 9, 6, "final", 0)), (2, REFUSAL, ""))  # exactly one line, no checks
        self.assertEqual(self.forced(p, (3, 10, 14, "final", 0)), (2, REFUSAL, ""))
        self.assertEqual(p.tree(), before)
        # Works: 3.11 passes the version check (an argument shows it got as far as the next refusal).
        self.assertEqual(self.forced(p, (3, 11, 0, "final", 0), extra=", '--bogus'"),
                         (2, "refused: verify takes no arguments; nothing written.\n", ""))

    @unittest.skipUnless(SYSTEM_PYTHON.exists(), "no /usr/bin/python3 on this machine")
    def test_V5_the_system_python(self):
        version = subprocess.run([str(SYSTEM_PYTHON), "-c", "import sys; print(sys.version_info[:2] < (3, 11))"],
                                 capture_output=True, text=True).stdout.strip()
        if version != "True":
            self.skipTest("/usr/bin/python3 is 3.11 or newer here; the forced-version test covers the refusal")
        p = self.project()
        before = p.tree()
        self.assertEqual(p.run(python=str(SYSTEM_PYTHON)), (2, REFUSAL, ""))
        self.assertEqual(p.run(python=str(SYSTEM_PYTHON), bytecode_off=False), (2, REFUSAL, ""))
        self.assertEqual(p.tree(), before)


class V6(VerifyCase):
    def test_V6_verify_writes_nothing(self):
        p = self.project()
        for label in ("passing", "failing"):
            with self.subTest(label):
                if label == "failing":
                    with open(p.root / "proposals" / "approved" / p.copies[0], "ab") as handle:
                        handle.write(b"x")
                before = p.tree()
                code, out, _ = p.run(bytecode_off=False)  # no -B: verify turns bytecode off itself
                self.assertEqual(code, 0 if label == "passing" else 1, out)
                self.assertEqual(p.tree(), before)
                self.assertEqual(checks(out)[12][1], "PASSED")
                self.assertFalse(any("__pycache__" in rel for rel in p.tree()))
        # Caught: a tool that writes into the project is named by check 12.
        p = self.project(writes={"pair.py": "eval/stray.txt"}, pair=PAIR_OK)
        (p.root / "eval").mkdir(exist_ok=True)
        code, out, _ = p.run()
        self.assertEqual(code, 1, out)
        self.assertEqual(checks(out)[12][1:], ("FAILED", "1 changes in the project tree", ["created: eval/stray.txt"]))


class V7(VerifyCase):
    def test_V7_running_the_tests(self):
        p = self.project()
        before = p.tree()
        code, out, _ = p.run()
        self.assertEqual(code, 0, out)
        found = checks(out)
        version = ".".join(str(n) for n in sys.version_info[:3])
        self.assertEqual(found[11][2], f"3 tests, OK (Python {version}, in a temporary copy, now removed)")
        self.assertEqual(p.tree(), before)  # the suite's own write stayed in the copy
        self.assertEqual(os.listdir(p.temp), [])  # the temporary copy is gone
        # Caught: a failing test fails the check and the run.
        p = self.project(failing=True)
        code, out, _ = p.run()
        self.assertEqual(code, 1, out)
        found = checks(out)
        self.assertEqual(found[11][1], "FAILED")
        self.assertTrue(found[11][2].startswith("4 tests, FAILED (failures=1) (Python "), found[11])
        self.assertEqual(len(found[11][3]), 1, found[11])
        self.assertTrue(found[11][3][0].startswith("FAIL: test_fails "), found[11])  # the failing test is named
        self.assertEqual(os.listdir(p.temp), [])


# ---------------------------------------------------------------- V8-V10: tools/approve.py on packets

class V8(TP.PacketCase):
    def test_V8_the_fingerprint_prompt(self):
        path = self.built()
        code, out = self.command("approve", path, "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("Type the packet's full fingerprint (64 characters) to confirm: ", out)
        self.assertNotIn("proposal's", out)
        self.assertIn("mismatch: the typed confirmation does not name this packet's fingerprint", out)
        self.assertEqual((self.approvals_bytes(), self.copies()), (b"", []))  # nothing recorded
        code, out = self.command("refuse", path, "0" * 64)
        self.assertIn("Type the packet's full fingerprint", out)
        self.assertEqual(self.approvals_bytes(), b"")
        code, out = self.approve_packet(path)
        self.assertEqual(code, 0, out)
        code, out = self.command("withdraw", path, "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("Type the packet's full fingerprint", out)
        self.assertEqual(len(self.lines()), 1)  # only the approval
        # A proposal keeps its wording.
        proposal = self.constructed_proposal()
        code, out = self.command("approve", proposal, "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("Type the proposal's full fingerprint (64 characters) to confirm: ", out)
        self.assertIn("this proposal's fingerprint", out)
        self.assertNotIn("packet's", out)


class V9(unittest.TestCase):
    def test_V9_the_help_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, "-B", str(PROJECT / "tools" / "approve.py"), "--help"], cwd=tmp,
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(os.listdir(tmp), [])  # nothing written
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        text = " ".join(result.stdout.split())
        for needed in ("proposals", "packets", "approve", "check", "withdraw", "refuse", "APPROVAL.md v2.6",
                       "FINAL_CONTRACT.md §3", "proposals/<file>.md", "packets/<file>.md"):
            self.assertIn(needed, text)
        self.assertNotRegex(text, r"APPROVAL\.md v2\.[0-5]\b")  # caught: no older version named


class V10(TP.PacketCase):
    def test_V10_refusing_a_packet(self):
        path = self.built()
        code, out = self.command("refuse", path, self.fp(path), APPROVER, "", "", "a test refusal reason, as typed")
        self.assertEqual(code, 0, out)
        self.assertNotIn("The posting the refusal turns on", out)
        for prompt in ("The quote it turns on (blank: none): ", "The fact the persona does not hold (blank: none): ",
                       "Reason for the refusal: "):
            self.assertIn(prompt, out)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.proposal, line.fingerprint, line.detail),
                         ("refused", path.name, self.fp(path), {"reason": "a test refusal reason, as typed"}))
        self.assertEqual((self.copies(), (self.root / "outbox").exists()), ([], False))  # no approved or outbox copy
        code, out = self.command("refuse", path, self.fp(path), APPROVER, "a quote", "", "another reason")
        self.assertEqual(self.lines()[-1].detail, {"reason": "another reason", "quote": "a quote"})
        # Caught: an empty reason records nothing; a proposal is still asked for its posting.
        before = self.approvals_bytes()
        code, out = self.command("refuse", path, self.fp(path), APPROVER, "", "", "")
        self.assertEqual(code, 1)
        self.assertIn("no reason was typed; nothing recorded", out)
        self.assertEqual(self.approvals_bytes(), before)
        proposal = self.constructed_proposal()
        code, out = self.command("refuse", proposal, self.fp(proposal), APPROVER, "acme 1", "", "", "not for me")
        self.assertEqual(code, 0, out)
        self.assertIn("The posting the refusal turns on (board and id; blank: the whole proposal): ", out)
        self.assertEqual(self.lines()[-1].detail, {"reason": "not for me", "posting": "acme 1"})
        self.assertEqual(json.loads(json.dumps(self.lines()[-1].detail)), self.lines()[-1].detail)


if __name__ == "__main__":
    unittest.main()
