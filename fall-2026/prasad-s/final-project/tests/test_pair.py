"""Tests for the prefers/requires pair (tools/pair.py): one test per case in
tests/expected/prefers_requires_cases.md, R1 to R6, each with a case that works and a case that must
refuse or be caught.

Constructed data only. Each test builds a project folder in a temporary directory: the sealed sets and a
constructed corpus laid out by tests/test_label_view.py's Fixture, with a constructed development posting
(the pair's "row 31") in two corpus files, an older one the twin is built from and a later one; a
constructed twin file; a corpus manifest; the sealed set's hash; the persona and the judge prompt v2
(copies); a hand-verdict file; and a temporary git repository, since every step runs on committed files.
Replies are constructed text, never Claude output. No test reads the real vault, corpus or replies, uses
the clipboard, or opens a socket. Without git, every test skips and says why.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
if str(PROJECT / "tests") not in sys.path:
    sys.path.insert(0, str(PROJECT / "tests"))

from tools import eval_final, pair  # noqa: E402
import test_label_view as V  # noqa: E402  (a module, so its TestCases are not collected twice)

GIT = shutil.which("git")
NO_GIT = "git is not installed: every step of the pair runs on committed files"
GH = V.GH
ROW_ID = "650031"
TWIN_ID = "constructed-required-650031"
TWIN_REL = "eval/constructed/required-650031.json"
OLD, NEW = "corpus/gh_old.json", "corpus/gh_new.json"
TITLE, LOCATION = "Product Manager", "New York, NY"
MODEL, CHAT, COLLECTED = "Constructed model", "constructed by a test: no chat was run", "2026-12-16T12:00:00+00:00"
HAND = "name\tverdict\nrow31\tworth\ntwin-constructed\tnot_worth\n"
SEALED_IDS = [i for _, i in V.JS3_PRODUCT + V.JS3_OTHER + V.FINAL]


def content(word, extra=""):
    """A Greenhouse content field: escaped HTML, as the boards send it. The years sentence is under `word`."""
    return (f"&lt;p&gt;Python and SQL.&lt;/p&gt;&lt;h3&gt;{word} Qualifications&lt;/h3&gt;&lt;ul&gt;&lt;li&gt;"
            f"5+ years of product experience{extra}&lt;/li&gt;&lt;/ul&gt;&lt;p&gt;Hybrid, three days a week."
            f"&lt;/p&gt;")


ROW_TEXT, TWIN_TEXT = content("Preferred"), content("Required")


def reply(verdict):
    """A constructed judge-v2 reply (not Claude output)."""
    return (f"VERDICT: {verdict}\nRESUME_FIELD: target_titles=Product Manager\nRESUME_FIELD: max_years_required=3\n"
            f"POSTING_FIELD: title=Product Manager\nREASON: Constructed reply, not Claude output.\n").encode("utf-8")


INVALID_REPLY = b"```\nVERDICT: relevant\n```\n"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=Constructed", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                          check=True, capture_output=True, text=True)


def commit_all(root):
    if not (Path(root) / ".git").exists():
        git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "constructed")


_OPENED = None


def _audit(event, args):
    if event == "open" and _OPENED is not None and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _OPENED.append(os.fsdecode(args[0]))


sys.addaudithook(_audit)


@contextlib.contextmanager
def opened_files():
    """Every file path opened inside the block (the interpreter's audit event "open")."""
    global _OPENED
    _OPENED = []
    try:
        yield _OPENED
    finally:
        _OPENED = None


class World:
    """A constructed project folder holding the pair, its corpus and the sealed sets."""

    def __init__(self, tmp, row_id=ROW_ID, row_text=ROW_TEXT, twin_text=TWIN_TEXT, twin_id=TWIN_ID,
                 latest_text=None, twin_sha=None, hand=HAND):
        row = V.gh_job(row_id, title=TITLE, location={"name": LOCATION}, content=row_text)
        gh_ids = [i for _, i in V.JS3_PRODUCT + V.FINAL[:15] if i != row_id]
        files = [
            (GH, OLD, "2026-01-01T00:00:00Z", {"jobs": [V.gh_job(i) for i in gh_ids] + [row]}),
            (GH, NEW, "2026-02-01T00:00:00Z",
             {"jobs": [dict(row, content=latest_text if latest_text is not None else row_text)]}),
            (V.AB, "corpus/ab.json", "2026-01-01T00:00:00Z",
             {"jobs": [V.ab_job(i) for _, i in V.JS3_OTHER + V.FINAL[15:]]}),
        ]
        fx = V.Fixture(str(Path(tmp) / "project"), files=files)
        self.root, self.corpus = fx.root, fx.corpus
        manifest = ["path\tboard_key\tutc_time\tsha256\tjobs\tunique_ids\tsha256sums_check\tsidecar_check"]
        for board, rel, utc in self.corpus:
            manifest.append(f"{rel}\t{board}\t{utc}\t{self.sha(rel)}\t0\t0\tnot listed\tno sidecar")
        self.write("vault/corpus_manifest.tsv", "\n".join(manifest) + "\n")
        self.write("vault/final_heldout_ids.sha256", f"{self.sha('vault/final_heldout_ids.tsv')}  "
                                                     f"vault/final_heldout_ids.tsv\n")
        shutil.copy(PROJECT / "resume_persona.json", self.root / "resume_persona.json")
        self.write(eval_final.PROMPT_FILE, (PROJECT / eval_final.PROMPT_FILE).read_text(encoding="utf-8"))
        twin = {"constructed": {"change": "Preferred Qualifications -> Required Qualifications", "from": OLD,
                                "built": "2026-12-16"},
                "jobs": [dict(row, id=twin_id, content=twin_text)]}
        self.write(TWIN_REL, json.dumps(twin, indent=2) + "\n")
        if hand is not None:
            self.write(pair.HAND_FILE, hand)
        self.pair = pair.Pair(GH, row_id, OLD, TWIN_REL, twin_sha or self.sha(TWIN_REL))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))

    def sha(self, rel):
        return sha((self.root / rel).read_bytes())

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def exists(self, rel):
        return (self.root / rel).exists()

    def commit(self):
        commit_all(self.root)

    def run(self, *argv, copied=None):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(pair, "collected_now", lambda: COLLECTED):
            code = pair.main(list(argv), root=self.root, corpus=self.corpus, pair=self.pair,
                             copy=(copied.append if copied is not None else self._no_clipboard),
                             paste=self._no_clipboard, out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    @staticmethod
    def _no_clipboard(*_):
        raise AssertionError("a test must not reach the clipboard")

    def save(self, name, data, retry=False):
        path = self.root.parent / "reply.txt"
        path.write_bytes(data)
        return self.run("save", name, "--model", MODEL, "--chat", CHAT, "--from-file", str(path),
                        *(["--retry"] if retry else []))

    def through_rules(self):
        """Commit, check, commit, rules, commit: the state before the judge chats."""
        self.commit()
        for step in ("check", "rules"):
            code, _, err = self.run(step)
            assert code == 0, err
            self.commit()

    def tree(self):
        return {str(p.relative_to(self.root)): sha(p.read_bytes())
                for p in sorted(self.root.rglob("*")) if p.is_file() and ".git" not in p.parts}


def corpus_opened(paths):
    return [p for p in paths if "/corpus/" in p.replace(os.sep, "/")]


@unittest.skipUnless(GIT, NO_GIT)
class PairCases(unittest.TestCase):
    def test_R1_the_pair(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: one changed span, preferred -> required
            w = World(tmp)
            w.commit()
            code, out, err = w.run("check")
            self.assertEqual((code, err), (0, ""))
            self.assertIn("title: same\nlocation: same\ntext: 1 change\n", out)
            self.assertIn("  - row31: Preferred\n  + twin-constructed: Required\n", out)
            self.assertIn("change 1 at word 4:\n  before: Python and SQL.\n", out)
            self.assertIn("  after: Qualifications 5+ years of product experience Hybrid, three\n", out)  # 8 words
            text = w.read(pair.CHECK_FILE)
            self.assertIn(f"read from {OLD} (sha256 {w.sha(OLD)})", text)
            self.assertIn(f"read from {TWIN_REL} (sha256 {w.sha(TWIN_REL)})", text)
            self.assertIn("other job fields that differ (read by no verdict): id\n", text)
            self.assertIn(f"latest corpus copy of row31 ({NEW}): title, location and text the same as the copy "
                          f"used: yes\n", text)
            self.assertTrue(text.endswith("result: the twin differs from row 31 only in the years sentence: "
                                          "preferred in row 31, required in the twin\n"))
            self.assertEqual(out, text + f"written: {pair.CHECK_FILE}\n")
        with tempfile.TemporaryDirectory() as tmp:  # works: the older copy is used when the latest differs
            w = World(tmp, latest_text=content("Required"))
            w.commit()
            self.assertEqual(w.run("check")[0], 0)
            self.assertIn(f"({NEW}): title, location and text the same as the copy used: no\n", w.read(pair.CHECK_FILE))
            self.assertIn("text: 1 change", w.read(pair.CHECK_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # works: "prefer" and "requir" in any case
            w = World(tmp, row_text=content("preferred"), twin_text=content("REQUIRED"))
            w.commit()
            self.assertEqual(w.run("check")[0], 0)
        for kind in ("final", "js3", "twin"):  # refused: either member's id in a sealed set
            with self.subTest(sealed=kind), tempfile.TemporaryDirectory() as tmp:
                if kind == "twin":
                    w = World(tmp, twin_id=V.FINAL[1][1])
                else:
                    w = World(tmp, row_id=(V.FINAL[0] if kind == "final" else V.JS3_PRODUCT[0])[1])
                w.commit()
                with opened_files() as opened:
                    code, out, err = w.run("check")
                self.assertEqual((code, out, err), (1, "", pair.SEALED + "\n"))
                self.assertEqual(corpus_opened(opened), [])  # refused before any corpus file is read
                self.assertFalse(w.exists(pair.CHECK_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # refused: a second change; the diff shows both
            w = World(tmp, twin_text=content("Required", extra=" in a regulated field"))
            w.commit()
            code, out, err = w.run("check")
            self.assertEqual(code, 1)
            self.assertIn("text: 2 changes", out)
            self.assertIn("  + twin-constructed: in a regulated field\n", out)
            self.assertIn("result: refused: the texts differ in 2 places, not exactly one\n", out)
            self.assertIn("not matched apart from the years sentence", err)
            self.assertFalse(w.exists(pair.CHECK_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # refused: the one change is not preferred -> required
            w = World(tmp, twin_text=content("Desired"))
            w.commit()
            code, out, _ = w.run("check")
            self.assertEqual(code, 1)
            self.assertIn("the one change is not row31's \"prefer\" against the twin's \"requir\"", out)
            self.assertFalse(w.exists(pair.CHECK_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # refused: the twin is not the file eval_set.md hashed
            w = World(tmp, twin_sha="0" * 64)
            w.commit()
            with opened_files() as opened:
                code, out, err = w.run("check")
            self.assertEqual((code, out), (1, ""))
            self.assertIn("does not hash to the SHA-256", err)
            self.assertEqual(corpus_opened(opened), [])

    def test_R2_hand_verdicts_written_first(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: the report reads the committed hand file
            w = World(tmp)
            w.through_rules()
            w.save(pair.ROW, reply("relevant"))
            w.save(pair.TWIN, reply("not_relevant"))
            w.commit()
            self.assertEqual(w.run("report")[0], 0)
            report = w.read(pair.REPORT_FILE)
            self.assertIn(f"| row31: JS3 development row 31, {GH} {ROW_ID} | worth |", report)
            self.assertIn(f"| twin-constructed: constructed twin of row 31, {TWIN_REL} | not_worth |", report)
        with tempfile.TemporaryDirectory() as tmp:  # refused: the hand file not committed
            w = World(tmp, hand=None)
            w.commit()
            w.write(pair.HAND_FILE, HAND)
            code, _, err = w.run("check")
            self.assertEqual(code, 1)
            self.assertIn(f"refused: {pair.HAND_FILE} is not committed", err)
            self.assertFalse(w.exists(pair.CHECK_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # refused: changed after its commit, at a later step
            w = World(tmp)
            w.through_rules()
            w.write(pair.HAND_FILE, HAND.replace("row31\tworth", "row31\tnot_worth"))
            code, _, err = w.run("prep", pair.ROW, copied=[])
            self.assertEqual(code, 1)
            self.assertIn(f"refused: {pair.HAND_FILE} is not committed, or differs from its commit", err)
        bad = {"a missing name": ("name\tverdict\nrow31\tworth\n", "must give a verdict for both"),
               "a bad verdict": ("name\tverdict\nrow31\tworth\ntwin-constructed\tmaybe\n", "line 3 is not one of"),
               "no header": ("row31\tworth\ntwin-constructed\tnot_worth\n", "line 1 is not the header")}
        for label, (text, message) in bad.items():
            with self.subTest(hand=label), tempfile.TemporaryDirectory() as tmp:
                w = World(tmp, hand=text)
                w.commit()
                code, out, err = w.run("check")
                self.assertEqual((code, out), (1, ""))
                self.assertIn(message, err)
                self.assertFalse(w.exists(pair.CHECK_FILE))

    def test_R3_the_rules(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: FILTER v2 rejects both on C4
            w = World(tmp)
            w.through_rules()
            self.assertEqual(w.read(pair.RULES_FILE),
                             "name\tconstructed\tverdict\tmapped\tfailed\tmissing\n"
                             "row31\tno\tnot_relevant\tnot_worth\tC4\t-\n"
                             "twin-constructed\tyes\tnot_relevant\tnot_worth\tC4\t-\n")
        with tempfile.TemporaryDirectory() as tmp:  # refused: check.txt not committed
            w = World(tmp)
            w.commit()
            self.assertEqual(w.run("check")[0], 0)
            code, _, err = w.run("rules")
            self.assertEqual(code, 1)
            self.assertIn(f"refused: {pair.CHECK_FILE} is not committed", err)
            self.assertFalse(w.exists(pair.RULES_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # caught: the rules' text and label_view's disagree
            w = World(tmp)
            w.commit()
            self.assertEqual(w.run("check")[0], 0)
            w.commit()
            with mock.patch.object(pair.eval_final, "rules_fields", lambda posting: (TITLE, LOCATION, "other")):
                code, _, err = w.run("rules")
            self.assertEqual(code, 1)
            self.assertIn("for row31, the rules' cleaned text differs from label_view's", err)
            self.assertFalse(w.exists(pair.RULES_FILE))

    def test_R4_the_judge(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: a valid reply, saved byte for byte
            w = World(tmp)
            w.through_rules()
            copied = []
            code, out, err = w.run("prep", pair.ROW, copied=copied)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(out, f"name: row31\nset: pair\nprompt_version: judge-v2\n"
                                  f"characters copied: {len(copied[0])}\n")
            data = reply("relevant")
            code, out, err = w.save(pair.ROW, data)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(out, "saved: eval/pair/replies/row31.txt\nsaved: eval/pair/replies/row31.json\n"
                                  f"bytes: {len(data)}\nchecker: valid\n")
            self.assertEqual((w.root / "eval/pair/replies/row31.txt").read_bytes(), data)
            record = json.loads(w.read("eval/pair/replies/row31.json"))
            self.assertEqual(record, {
                "name": "row31", "constructed": False, "source": OLD, "source_sha256": w.sha(OLD), "attempt": 1,
                "file": "row31.txt", "model": MODEL, "prompt_version": "judge-v2",
                "prompt_sha256": w.sha(eval_final.PROMPT_FILE), "chat": CHAT, "collected": COLLECTED,
                "reply_sha256": sha(data), "checker": "valid", "checker_rule": "judge-v2, D6 (2026-12-15)",
                "verdict": "relevant", "problems": []})
            for argv in (("prep", pair.ROW), ("save", pair.ROW)):  # refused: no second chat, no overwrite
                code, _, err = w.run(*argv, copied=[]) if argv[0] == "prep" else w.save(pair.ROW, reply("relevant"))
                self.assertEqual(code, 1)
                self.assertIn("already has", err)
            self.assertEqual((w.root / "eval/pair/replies/row31.txt").read_bytes(), data)
            # works: the twin, invalid then a valid retry
            self.assertIn("next: one retry", w.save(pair.TWIN, INVALID_REPLY)[1])
            self.assertEqual(w.run("prep", pair.TWIN, copied=[])[0], 0)  # the retry's fresh chat
            code, out, _ = w.save(pair.TWIN, reply("not_relevant"), retry=True)
            self.assertEqual(code, 0)
            self.assertIn("saved: eval/pair/replies/twin-constructed_retry.txt", out)
            retry = json.loads(w.read("eval/pair/replies/twin-constructed_retry.json"))
            self.assertEqual((retry["attempt"], retry["constructed"], retry["source"], retry["verdict"]),
                             (2, True, TWIN_REL, "not_relevant"))
            self.assertEqual(pair.judge_result(w.root, pair.TWIN)[:3], ("valid", "not_relevant", 2))
        with tempfile.TemporaryDirectory() as tmp:  # works: two invalid replies abstain; no third attempt
            w = World(tmp)
            w.through_rules()
            w.save(pair.TWIN, INVALID_REPLY)
            code, out, _ = w.save(pair.TWIN, INVALID_REPLY, retry=True)
            self.assertEqual(code, 0)
            self.assertIn("saved: eval/pair/replies/twin-constructed_abstained.json\n", out)
            self.assertIn("abstained:", out)
            code, _, err = w.save(pair.TWIN, reply("not_relevant"), retry=True)
            self.assertEqual(code, 1)
            self.assertIn("no third attempt", err)
            code, _, err = w.run("prep", pair.TWIN, copied=[])
            self.assertEqual(code, 1)
            self.assertIn("recorded as abstained; no third attempt", err)
        with tempfile.TemporaryDirectory() as tmp:  # refused: the prompt pasted, a retry with no failure, and more
            w = World(tmp)
            w.through_rules()
            code, _, err = w.save(pair.ROW, b"PROMPT_VERSION: judge-v2\nTASK ...\n")
            self.assertEqual(code, 1)
            self.assertIn("this is the prompt", err)
            self.assertIn("no first reply", w.save(pair.ROW, reply("relevant"), retry=True)[2])
            self.assertIn("the reply is empty", w.save(pair.ROW, b" \n")[2])
            self.assertIn("the name must be row31 or twin-constructed", w.save("row32", reply("relevant"))[2])
            code, _, err = w.run("save", pair.ROW, "--model", MODEL, "--chat", CHAT, "--from-file", "/nonexistent")
            self.assertEqual((code, err), (1, "refused: cannot read --from-file (FileNotFoundError)\n"))
            self.assertFalse(w.exists(pair.REPLIES_DIR))
            w.write(eval_final.PROMPT_FILE, w.read(eval_final.PROMPT_FILE) + "\n")  # the prompt changed
            code, _, err = w.run("prep", pair.ROW, copied=[])
            self.assertEqual(code, 1)
            self.assertIn(f"refused: {eval_final.PROMPT_FILE} is not committed, or differs", err)
        with tempfile.TemporaryDirectory() as tmp:  # refused: no reply before the rules are committed
            w = World(tmp)
            w.commit()
            w.run("check")
            w.commit()
            code, _, err = w.save(pair.ROW, reply("relevant"))
            self.assertEqual(code, 1)
            self.assertIn(f"refused: {pair.RULES_FILE} is not committed", err)

    def test_R5_what_the_judge_sees(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: the same block apart from the one word
            w = World(tmp)
            w.through_rules()
            row, twin = [], []
            self.assertEqual(w.run("prep", pair.ROW, copied=row)[0], 0)
            self.assertEqual(w.run("prep", pair.TWIN, copied=twin)[0], 0)
            self.assertNotEqual(row[0], twin[0])
            self.assertEqual(twin[0].replace("Required Qualifications", "Preferred Qualifications"), row[0])
            self.assertNotIn("construct", twin[0].lower())
            for hidden in (ROW_ID, TWIN_ID, "example.com", "Dept-Zeta", "2026-01-05"):
                self.assertNotIn(hidden, twin[0])
            prompt = w.read(eval_final.PROMPT_FILE)
            block = ("TITLE: Product Manager\nLOCATION: New York, NY\nCONTENT: Python and SQL. Required "
                     "Qualifications 5+ years of product experience Hybrid, three days a week.")
            self.assertEqual(twin[0], eval_final.build_prompt(prompt, block))  # label_view's cleaning
        with tempfile.TemporaryDirectory() as tmp:  # caught: the twin's text carries "constructed"
            w = World(tmp, twin_text=content("Required (constructed)"))
            w.commit()
            code, out, err = w.run("check")
            self.assertEqual(code, 1)
            self.assertIn("text: 1 change", out)  # one span, so only the marker check catches it
            self.assertIn("holds \"construct\" (in any case) more often than row31's", out)
            self.assertFalse(w.exists(pair.CHECK_FILE))
            w.write(pair.CHECK_FILE, "constructed check file\n")  # prep checks again, even past a check.txt
            w.write(pair.RULES_FILE, "constructed rules file\n")
            w.commit()
            copied = []
            code, _, err = w.run("prep", pair.TWIN, copied=copied)
            self.assertEqual((code, copied), (1, []))
            self.assertIn("more often than row31's", err)
            self.assertIn("nothing copied", err)

    def test_R6_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:  # works: the table, the wording, and an identical rebuild
            w = World(tmp)
            w.through_rules()
            code, _, err = w.run("report")  # refused: no replies yet
            self.assertEqual(code, 1)
            self.assertIn("row31 has no valid reply and no recorded abstention; no report yet", err)
            w.save(pair.ROW, reply("relevant"))
            w.save(pair.TWIN, INVALID_REPLY)
            w.commit()
            code, _, err = w.run("report")  # refused: the twin's retry is still pending
            self.assertEqual(code, 1)
            self.assertIn("twin-constructed has no valid reply", err)
            w.save(pair.TWIN, reply("not_relevant"), retry=True)
            code, _, err = w.run("report")  # refused: the retry is not committed
            self.assertEqual(code, 1)
            self.assertIn("eval/pair/replies/twin-constructed_retry", err)
            w.commit()
            self.assertEqual(w.run("report"), (0, f"written: {pair.REPORT_FILE}\n", ""))
            report = w.read(pair.REPORT_FILE)
            self.assertIn("| posting | my verdict | rules (failed) | judge | full |\n|---|---|---|---|---|\n"
                          f"| row31: JS3 development row 31, {GH} {ROW_ID} | worth | not_worth (C4) | worth | worth |\n"
                          f"| twin-constructed: constructed twin of row 31, {TWIN_REL} | not_worth | not_worth (C4) "
                          "| not_worth (retry) | not_worth |\n", report)
            self.assertIn(pair.LIMITS, report)
            self.assertIn("- twin-constructed: attempt 2, model Constructed model, checker valid "
                          "(judge-v2, D6 (2026-12-15)), prompt judge-v2", report)
            self.assertIn(f"- `{pair.HAND_FILE}` {w.sha(pair.HAND_FILE)}", report)
            self.assertNotIn("2026-12-16T", report)  # no time: the bytes rebuild
            w.commit()
            before = w.tree()
            self.assertEqual(w.run("rebuild"), (0, f"identical: {pair.REPORT_FILE}\n", ""))
            self.assertEqual(w.tree(), before)  # writes nothing
            self.assertIn("already exists", w.run("report")[2])  # refused: no overwrite
            w.write(pair.REPORT_FILE, report.replace("| worth | worth |", "| worth | not_worth |"))
            self.assertEqual(w.run("rebuild")[:2], (1, f"differs: {pair.REPORT_FILE}\n"))
        with tempfile.TemporaryDirectory() as tmp:  # works: an abstention falls back to the rules
            w = World(tmp)
            w.through_rules()
            w.save(pair.ROW, INVALID_REPLY)
            w.save(pair.ROW, INVALID_REPLY, retry=True)
            w.save(pair.TWIN, reply("not_relevant"))
            w.commit()
            self.assertEqual(w.run("report")[0], 0)
            self.assertIn("| worth | not_worth (C4) | invalid (abstained) | not_worth |", w.read(pair.REPORT_FILE))
        with tempfile.TemporaryDirectory() as tmp:  # refused: rebuild with no report
            w = World(tmp)
            code, out, err = w.run("rebuild")
            self.assertEqual((code, out), (1, ""))
            self.assertIn(f"cannot read {pair.REPORT_FILE}", err)


if __name__ == "__main__":
    unittest.main()
