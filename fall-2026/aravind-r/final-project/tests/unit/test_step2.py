"""Unit tests for step 2: inputs, policy, grounding, ledger, attribution (Python 3.9, stdlib)."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from readback.attribution import agreement, check_edit, classify, clears, probe_order
from readback.canon import canonical
from readback.grounding import check_cites, quote_matches
from readback.inputs import InputError, Rubric, load_dataset
from readback.ledger import Ledger, LedgerError
from readback.policy import GuardedReader, GuardedWriter, PolicyDenied

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"


class Temp(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)


class InputsTests(Temp):
    def test_ami_dataset_loads(self):
        ds = load_dataset(DATA)
        self.assertEqual(ds.rubric.ids, ["C1", "C2", "C3", "C4", "C5"])
        self.assertEqual(ds.split_ids("dev"), ["ES2010b", "ES2007a", "IS1003c", "IS1005c"])
        self.assertEqual(ds.split_sha256, "67347a590ebff4b084693d90201c45b7051f7a22644bb03d3e052c70202ba85a")
        self.assertEqual(len(ds.items), 10)
        self.assertTrue(ds.rubric.clause("C4").text.startswith("**Unresolved stays unresolved.**"))

    def test_rubric_rejects_pipe_in_clause_and_duplicates(self):
        head = "| ID | Clause | Kind |\n|---|---|---|\n"
        with self.assertRaises(InputError):
            Rubric(head + "| C1 | a | b | c |\n")
        with self.assertRaises(InputError):
            Rubric(head + "| C1 | a | k |\n| C1 | b | k |\n")
        with self.assertRaises(InputError):
            Rubric("no table here\n")

    def _write(self, items, policy, split):
        (self.tmp / "rubric-v0.md").write_bytes((DATA / "rubric-v0.md").read_bytes())
        (self.tmp / "items.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items))
        (self.tmp / "policy.json").write_text(json.dumps(policy))
        (self.tmp / "split.json").write_text(json.dumps(split))

    def test_split_overlap_and_unknown_are_refused(self):
        items = [{"id": "a", "output": "x"}, {"id": "b", "output": "y"}]
        policy = {"default": ["output"], "clauses": {}}
        self._write(items, policy, {"dev": ["a"], "heldout": ["a"]})
        with self.assertRaises(InputError):
            load_dataset(self.tmp)
        self._write(items, policy, {"dev": ["a"], "heldout": ["zzz"]})
        with self.assertRaises(InputError):
            load_dataset(self.tmp)

    def test_duplicate_item_and_undeclared_source_are_refused(self):
        split = {"dev": ["a"], "heldout": []}
        self._write([{"id": "a", "output": "x"}, {"id": "a", "output": "y"}],
                    {"default": ["output"], "clauses": {}}, split)
        with self.assertRaises(InputError):
            load_dataset(self.tmp)
        self._write([{"id": "a", "output": "x"}],
                    {"contexts": {"output": ""}, "default": ["output"], "clauses": {"C1": ["summary"]}}, split)
        with self.assertRaises(InputError):
            load_dataset(self.tmp)


class PolicyTests(Temp):
    def test_ami_matrix(self):
        events = []
        r = GuardedReader(DATA, events.append)
        allowed = {"C1": {"output", "summary"}, "C2": {"output", "transcript"},
                   "C3": {"output", "transcript"}, "C4": {"output", "transcript"},
                   "C5": {"output"}, "C9": {"output"}}
        for clause, ok in allowed.items():
            for src in ("output", "transcript", "summary"):
                with self.subTest(clause=clause, src=src):
                    if src in ok:
                        self.assertIsInstance(r.read(clause, "ES2010b", src), str)
                    else:
                        with self.assertRaises(PolicyDenied):
                            r.read(clause, "ES2010b", src)
        denies = [e for e in events if e["type"] == "policy.deny"]
        self.assertEqual(len(denies), 8)  # C1-C4: 1 each; C5, C9: 2 each
        # A deny logs the request, never the content.
        self.assertNotIn("DECISIONS", json.dumps(denies))

    def test_cross_item_and_unknown_item_denied(self):
        (self.tmp / "a.txt").write_text("A")
        items = [{"id": "a", "output": "x", "context": {"transcript": "a.txt"}},
                 {"id": "b", "output": "y", "context": {"transcript": "a.txt"}}]
        policy = {"default": ["output", "transcript"], "clauses": {}}
        r = GuardedReader(self.tmp, items=items, policy=policy)
        for item in ("a", "b"):
            with self.assertRaises(PolicyDenied) as cm:
                r.read("C1", item, "transcript")
            self.assertEqual(cm.exception.reason, "cross_item")
        with self.assertRaises(PolicyDenied):
            r.read("C1", "nope", "output")

    def test_dotdot_escape_denied(self):
        inner = self.tmp / "data"
        inner.mkdir()
        (self.tmp / "secret.txt").write_text("s")
        items = [{"id": "a", "output": "x", "context": {"transcript": "../secret.txt"}}]
        r = GuardedReader(inner, items=items, policy={"default": ["output", "transcript"], "clauses": {}})
        with self.assertRaises(PolicyDenied) as cm:
            r.read("C1", "a", "transcript")
        self.assertEqual(cm.exception.reason, "path_escape")

    def test_writer_reserves_version_files(self):
        events = []
        w = GuardedWriter(self.tmp / "out", events.append)
        with self.assertRaises(PolicyDenied):
            w.write("run/rubric-v1.md", "x")
        self.assertFalse((self.tmp / "out" / "run" / "rubric-v1.md").exists())
        w.write("run/rubric-v1.md", "x", version=True)
        self.assertEqual((self.tmp / "out" / "run" / "rubric-v1.md").read_text(), "x")
        with self.assertRaises(PolicyDenied):
            w.write(".", "x")
        self.assertEqual([e["payload"]["reason"] for e in events], ["reserved_for_gate", "path_escape"])


class GroundingTests(unittest.TestCase):
    SRC = "[00:20:49] A (PM): I think so.\n[00:20:52] D (ME): Sure, yeah.\n[00:21:00] B (ID): It\u2019s \u201cfine\u201d."

    def test_prefix_whitespace_case_and_curly_quotes(self):
        self.assertTrue(quote_matches("i THINK so. sure,\u00a0 yeah.", self.SRC, "transcript"))
        self.assertTrue(quote_matches("It's \"fine\".", self.SRC, "transcript"))
        # A partial prefix (no timestamp) is not stripped, so it is not in the stripped source.
        self.assertFalse(quote_matches("D (ME): Sure, yeah.", self.SRC, "transcript"))

    def test_prefix_not_stripped_for_other_sources(self):
        self.assertFalse(quote_matches("[00:20:49] A (PM): I think so.", "I think so.", "output"))
        self.assertTrue(quote_matches("[00:20:49] A (PM): I think so.",
                                      "[00:20:49] A (PM): I think so.", "summary"))

    def test_empty_and_ellipsis(self):
        self.assertFalse(quote_matches("   ", self.SRC, "transcript"))
        self.assertFalse(quote_matches("[00:20:49] A (PM):", self.SRC, "transcript"))
        self.assertFalse(quote_matches("I think so ... yeah", self.SRC, "transcript"))

    def test_check_cites_uses_declared_source_only(self):
        reader = GuardedReader(DATA)
        res = check_cites(
            [{"source": "transcript", "quote": "welcome to our second meeting"},
             {"source": "summary", "quote": "The interface will contain larger buttons."},
             {"source": "transcript", "quote": "The moon approved it."}],
            lambda src: reader.read("C4", "ES2010b", src))
        self.assertEqual([r["ok"] for r in res], [True, False, False])
        self.assertEqual(res[1]["reason"], "policy:source_not_allowed")
        self.assertEqual(res[2]["reason"], "quote_not_found")


class LedgerTests(Temp):
    def test_chain_append_verify_resume(self):
        p = self.tmp / "run" / "ledger.jsonl"
        led = Ledger(p, "r1")
        e1 = led.append("judge.call", {"judge": "A", "note": "caf\u00e9"})
        led.append("stop", {"reason": "awaiting_human"})
        self.assertIsNone(e1["prev_sha256"])
        self.assertEqual(e1["seq"], 1)
        self.assertTrue(Ledger.verify(p))
        self.assertIn("caf\u00e9".encode("utf-8"), p.read_bytes())  # literal Unicode
        again = Ledger(p, "r1")
        self.assertEqual(again.append("stop", {"reason": "x"})["seq"], 3)
        self.assertTrue(Ledger.verify(p))
        with self.assertRaises(LedgerError):
            Ledger(p, "other-run")

    def test_verify_catches_reorder_deletion_and_torn_line(self):
        p = self.tmp / "l.jsonl"
        led = Ledger(p, "r")
        for i in range(3):
            led.append("probe", {"i": i})
        lines = p.read_bytes().splitlines()
        for bad in ([lines[1], lines[0], lines[2]], [lines[0], lines[2]]):
            p.write_bytes(b"\n".join(bad) + b"\n")
            self.assertFalse(Ledger.verify(p))
        p.write_bytes(b"\n".join(lines) + b"\n" + lines[0][:10])
        self.assertFalse(Ledger.verify(p))
        with self.assertRaises(LedgerError):
            Ledger(p, "r")
        p.write_bytes(b"\n".join(lines) + b"\n")
        self.assertTrue(Ledger.verify(p))

    def test_line_is_canonical(self):
        p = self.tmp / "l.jsonl"
        e = Ledger(p, "r").append("stop", {"b": 1, "a": 2})
        self.assertEqual(p.read_bytes(), canonical(e) + b"\n")


class AttributionTests(unittest.TestCase):
    def test_classify_fallthrough(self):
        base = dict(policy_denied=False, self_flip=False, same_test=True,
                    same_evidence=True, distinct_readings=True)
        self.assertEqual(classify(**base), "NOISE")
        with self.assertRaises(TypeError):
            classify(False, False, False, True, True)

    def test_check_edit_edges(self):
        self.assertFalse(check_edit("abc", "", "abc"))
        self.assertFalse(check_edit("abc", "b", "abc"))       # no change
        self.assertFalse(check_edit("abc", "b", "ac"))        # empty replacement
        self.assertFalse(check_edit("aaa", "aa", "aXa"))      # overlapping occurrences
        self.assertTrue(check_edit("a b c", "b", "a beta c"))

    def test_agreement_and_order(self):
        sched = ["i1", "i2", "i3", "i4"]
        full = agreement({i: ("pass", "pass") for i in sched}, sched)
        self.assertEqual((full["agreement"], full["coverage"]), (1.0, 1.0))
        self.assertTrue(clears(full, 0.8))
        split = agreement({"i1": ("pass", "fail"), "i2": ("pass", "pass"), "i3": ("fail", "fail"),
                           "i4": ("pass", "pass")}, sched)
        self.assertEqual((split["agreement"], split["splits"]), (0.75, ["i1"]))
        self.assertFalse(clears(split, 0.8))
        partial = agreement({"i1": ("pass", "pass"), "i2": ("pass", None)}, sched)
        self.assertEqual((partial["agreement"], partial["coverage"]), (0.25, 0.25))  # one valid pair of four
        self.assertFalse(clears(partial, 0.0))
        na = agreement({"i1": (None, "pass")}, sched)
        self.assertIsNone(na["agreement"])
        order = probe_order({"C1": full, "C2": split, "C3": na, "C4": split}, ["C1", "C2", "C3", "C4"])
        self.assertEqual(order, ["C3", "C2", "C4", "C1"])


if __name__ == "__main__":
    unittest.main()
