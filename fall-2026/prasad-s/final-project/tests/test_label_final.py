"""Tests for the final's labeling mode (tools/label_view.py --set final) and the seal check
(tools/seal_draw.py verify): one test per case in tests/expected/label_final_cases.md.

Constructed postings and constructed vault files only. Every file is built
inside a temporary folder; no test reads the real corpus or the real vault/.
The constructed folder comes from tests/test_label_view.py's Fixture, plus the
vault/final_heldout_ids.sha256 file final mode checks first.
"""

import hashlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools import label_view, seal_draw  # noqa: E402
import test_label_view as V  # noqa: E402  (a module, so its TestCases are not collected twice)

FINAL_ORDER = V.by_rank(V.FINAL)  # final-mode positions 1-20, rank order across both groups
SEALED = "vault/final_heldout_ids.tsv"
HASH_FILE = "vault/final_heldout_ids.sha256"
SECRET = "SECRET-QUOTE"


def write_hash(root, digest=None):
    data = (Path(root) / SEALED).read_bytes()
    digest = digest or hashlib.sha256(data).hexdigest()
    (Path(root) / HASH_FILE).write_text(f"{digest}  {SEALED}\n", encoding="utf-8")


def sealed_fixture(tmp, **kwargs):
    fx = V.Fixture(tmp, **kwargs)
    write_hash(fx.root)
    return fx


def run_final(fx, *argv):
    return fx.run("--set", "final", *argv)


def final_labels(rows=None):
    """A valid final labels file: one row per position 1-20, evidence carrying SECRET."""
    if rows is None:
        choices = [("worth", "-"), ("not_worth", "role,level"), ("unclear", "location"), ("not_worth", "level")]
        rows = []
        for p, (board, posting_id) in enumerate(FINAL_ORDER, start=1):
            verdict, parts = choices[p % len(choices)]
            rows.append([str(p), board, posting_id, verdict, parts, f"title: {SECRET} {p}"])
    return "\n".join(["\t".join(label_view.LABEL_HEADER)] + ["\t".join(row) for row in rows]) + "\n", rows


def write_labels(tmp, text):
    path = Path(tmp) / "elsewhere" / "labels.tsv"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def tree(root):
    """The folder's file list and every file's SHA-256 (directories listed too)."""
    return {str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir")
            for p in sorted(Path(root).rglob("*"))}


class LabelFinalCases(unittest.TestCase):
    def test_L1_final_show_prints_the_posting_and_nothing_about_it(self):
        gh_key = next(key for key in FINAL_ORDER if key[0] == V.GH)
        ab_key = next(key for key in FINAL_ORDER if key[0] == V.AB)
        with tempfile.TemporaryDirectory() as tmp:
            fx = sealed_fixture(tmp, gh_overrides={gh_key[1]: {"title": "  Constructed \n Analyst  "}},
                                ab_overrides={ab_key[1]: {"secondaryLocations": [{"location": " Second Town "}]}})
            for key, title, location, text in (
                    (gh_key, "Constructed Analyst", "Constructed City", "Constructed body text."),
                    (ab_key, f"Constructed Designer {ab_key[1]}", "Constructed Town; Second Town",
                     "Constructed plain body.")):
                with self.subTest(board=key[0]):
                    code, out, err = run_final(fx, "show", str(FINAL_ORDER.index(key) + 1))
                    self.assertEqual((code, err), (0, ""))
                    self.assertEqual(out, f"board_key: {key[0]}\nid: {key[1]}\ntitle: {title}\n"
                                          f"location: {location}\ntext:\n{text}\n")
                    for forbidden in ("https://", "example.com", "2026-01-05", "Dept-Zeta", "$999K", "product",
                                      "other", "worth", "relevant", "score", "verdict", "C1", "group",
                                      V.rank(*key)):
                        self.assertNotIn(forbidden, out)

    def test_L2_a_changed_sealed_file_stops_final_mode(self):
        fixed = f"error: {label_view.SEAL_MISMATCH}\n"
        with tempfile.TemporaryDirectory() as tmp:
            fx = sealed_fixture(tmp)
            labels = write_labels(tmp, final_labels()[0])
            sealed = Path(tmp) / SEALED
            original = sealed.read_bytes()
            # A trailing blank line passes every other guard (blank lines are skipped), so only the hash catches it.
            changes = {"one byte added to the sealed file": lambda: sealed.write_bytes(original + b"\n"),
                       "the recorded hash changed": lambda: write_hash(tmp, "0" * 64)}
            for name, change in changes.items():
                sealed.write_bytes(original)
                write_hash(tmp)
                change()
                for argv in (("list",), ("show", "1"), ("template",), ("check", str(labels))):
                    with self.subTest(change=name, command=argv[0]):
                        code, out, err = run_final(fx, *argv)
                        self.assertEqual(code, 1)
                        self.assertEqual(out, "")
                        self.assertEqual(err, fixed)
            # JS3 mode does not depend on the final's hash file.
            code, _, err = fx.run("list")
            self.assertEqual(code, 0, err)

    def test_L3_overlapping_sets_still_refuse_in_final_mode(self):
        js3_with_final = [V.FINAL[0]] + V.JS3_PRODUCT[1:]
        exposed_with_final = [V.FINAL[0]] + V.EXPOSED[1:22]
        overlaps = {
            "JS3's set and the final's set": dict(js3_tsv=V.seal_tsv([("product", js3_with_final),
                                                                       ("other", V.JS3_OTHER)])),
            "JS3's set and the exposed set": dict(exposed_tsv=V.seal_tsv([("product", V.JS3_PRODUCT[:1] +
                                                                           V.EXPOSED[1:22]),
                                                                          ("other", V.EXPOSED[22:])])),
            "the final's set and the exposed set": dict(exposed_tsv=V.seal_tsv([("product", exposed_with_final),
                                                                                ("other", V.EXPOSED[22:])])),
        }
        for name, kwargs in overlaps.items():
            with tempfile.TemporaryDirectory() as tmp:
                fx = sealed_fixture(tmp, **kwargs)
                labels = write_labels(tmp, final_labels()[0])
                for argv in (("list",), ("show", "1"), ("template",), ("check", str(labels))):
                    with self.subTest(overlap=name, command=argv[0]):
                        code, out, err = run_final(fx, *argv)
                        self.assertEqual((code, out), (1, ""))
                        self.assertIn("a posting is in both", err)
                        self.assertIn("refusing (SEAL.md §1, §8)", err)
                        self.assertEqual(V.leaked(err), [])

    def test_L4_checking_a_good_labels_file_reveals_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = sealed_fixture(tmp)
            path = write_labels(tmp, final_labels()[0])
            before = (path.read_bytes(), path.stat().st_mtime_ns)
            code, out, err = run_final(fx, "check", str(path))
            self.assertEqual((code, out, err), (0, "ok\n", ""))
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)  # never changed

    def test_L5_a_bad_labels_file_names_positions_not_contents(self):
        def move_posting(rows):  # position 5's row names the posting already labeled at position 3
            rows[4][1], rows[4][2] = rows[2][1], rows[2][2]
            return rows

        def foreign_id(rows):
            rows[8][2] = "123"
            return rows

        def bad_verdict(rows):
            rows[3][3], rows[3][4] = "Worth", "-"
            return rows

        cases = {
            "a missing row": (lambda rows: rows[:6] + rows[7:], ["position 7: no row"]),
            "a duplicate id": (move_posting, ["line 6 (position 5): this posting is already on line 4"]),
            "an id not in the set": (foreign_id, ["line 10 (position 9): board_key and id do not match the "
                                                  "final's set at this position"]),
            "a verdict outside FILTER.md §5": (bad_verdict, ["line 5 (position 4): verdict is not one of worth, "
                                                            "not_worth, unclear"]),
        }
        where = re.compile(r"(line \d+ \(position \d+\)|position \d+): ")
        for name, (mutate, needles) in cases.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                fx = sealed_fixture(tmp)
                _, rows = final_labels()
                text, _ = final_labels(mutate(rows))
                code, out, err = run_final(fx, "check", str(write_labels(tmp, text)))
                self.assertEqual((code, err), (1, ""))
                for needle in needles:
                    self.assertIn(needle, out)
                for line in out.splitlines():
                    self.assertRegex(line, where)  # every problem says where, by line and position
                self.assertNotIn(SECRET, out)
                self.assertNotIn("Worth", out)
                self.assertNotIn("123", out)
                self.assertEqual(V.leaked(out), [])

    def test_L6_js3_mode_is_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = V.Fixture(tmp)  # no final hash file: JS3 mode never needs one
            js3_labels = write_labels(tmp, "\n".join(
                ["\t".join(label_view.LABEL_HEADER)] +
                [f"{p}\t{b}\t{i}\tworth\t-\tconstructed" for p, (b, i) in
                 enumerate(V.by_rank(V.JS3_PRODUCT + V.JS3_OTHER), start=1)]) + "\n")
            commands = (("list",), ("show", "1"), ("show", "30"), ("template",), ("check", str(js3_labels)),
                        ("show", V.FINAL[0][1]), ("show", "31"))
            for argv in commands:
                with self.subTest(command=argv):
                    self.assertEqual(fx.run(*argv), fx.run("--set", "js3", *argv))
            code, out, _ = fx.run("list")
            self.assertEqual(code, 0)
            self.assertEqual([tuple(line.split("\t")[1:]) for line in out.splitlines()],
                             V.by_rank(V.JS3_PRODUCT + V.JS3_OTHER))
            self.assertEqual(fx.run("check", str(js3_labels))[:2], (0, "ok\n"))
            code, out, err = fx.run("show", V.FINAL[0][1])
            self.assertEqual((code, out), (1, ""))
            self.assertIn("never shown in JS3", err)
            self.assertEqual(fx.run("--set", "final", "list")[0], 1)  # no hash file: final mode refuses


class SealVerifyCases(unittest.TestCase):
    """seal_draw verify on a constructed corpus, drawn with the same commands SEAL.md §6 and §8 record."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        product = [str(500000 + i) for i in range(80)]
        other = [f"c-int-{i:02d}" for i in range(25)]
        self.ids = product + other
        self.corpus = []
        for board, rel, body in (
                (V.GH, "corpus/gh.json", {"jobs": [V.gh_job(i, title=f"Product Constructed {i}") for i in product]}),
                (V.AB, "corpus/ab.json", {"jobs": [V.ab_job(i, title=f"Designer Constructed {i}") for i in other]})):
            V.write(self.root, rel, body)
            self.corpus.append((board, rel, "2026-01-01T00:00:00Z"))
        self.assertEqual(self.seal("draw", "--final", "15", "5", "--js3", "22", "8")[0], 0)
        self.assertEqual(self.seal("replace-js3", "--final", "15", "5", "--exposed", "22", "8",
                                   "--js3", "22", "8")[0], 0)

    def tearDown(self):
        self._tmp.cleanup()

    def seal(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = seal_draw.main(list(argv), root=self.root, corpus=self.corpus, sources=(), named=(), sums_dirs=(),
                              out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def assert_no_ids(self, text):
        self.assertEqual([i for i in self.ids if i in text], [])

    def test_S1_verify_says_ok_or_names_the_one_file(self):
        self.assertEqual(self.seal("verify"), (0, "ok\n", ""))
        for name in (seal_draw.FINAL_FILE, seal_draw.JS3_FILE, seal_draw.JS3_V2_FILE):
            path = self.root / "vault" / name
            original = path.read_bytes()
            changed = bytearray(original)
            changed[len(changed) // 2] ^= 0x01  # one byte, in the middle of the file
            for label, change in (("one byte changed", lambda: path.write_bytes(bytes(changed))),
                                  ("file missing", path.unlink)):
                with self.subTest(file=name, change=label):
                    change()
                    code, out, err = self.seal("verify")
                    self.assertEqual((code, out, err), (1, f"vault/{name}\n", ""))
                    self.assert_no_ids(out + err)
                    path.write_bytes(original)
        self.assertEqual(self.seal("verify"), (0, "ok\n", ""))

    def test_S2_verify_writes_nothing(self):
        before = tree(self.root)
        self.assertEqual(self.seal("verify")[:2], (0, "ok\n"))
        self.assertEqual(tree(self.root), before)
        path = self.root / "vault" / seal_draw.JS3_V2_FILE
        path.write_bytes(path.read_bytes() + b"\n")  # a failing verify writes nothing either
        before = tree(self.root)
        self.assertEqual(self.seal("verify")[0], 1)
        self.assertEqual(tree(self.root), before)


if __name__ == "__main__":
    unittest.main()
