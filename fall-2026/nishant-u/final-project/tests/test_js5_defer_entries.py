"""defer --entries (Nishant U's verdict on audit finding B3, 2026-12-12).

A defer used to record only the reviewed batch's keys, so it could not name the entries the attention
budget left unreviewed. Now:
  - `python -m agent5 defer ... --entries K1 K2 ...` stores those keys as the record's "entries";
  - every named key must be an entry of the proposal, or nothing is recorded;
  - without --entries a defer records exactly what it did before (no "entries" field);
  - a deferred key is NOT excluded from later proposals: only refusals exclude.
CONSTRUCTED proposals, SIMULATED decisions; every time is passed in (2099).
"""
import json
import unittest

from tests.js5_helpers import APPROVER, CREATED, gate, key, mod, proposal, read_lines, tmp
from tests.test_js5_cli import RUN_ID, Setup, cli


def attention():
    return mod("attention")


DEFER = {"condition": "review the unreviewed entries", "checker": "Nishant U", "by": "2099-01-05"}


def log(root):
    path = root / "approved" / "outcomes.jsonl"
    return read_lines(path) if path.exists() else []


class GateDeferEntries(unittest.TestCase):
    def setUp(self):
        self.root, self.p = tmp(self), proposal(10)
        self.unreviewed = attention().queue(self.p["entries"], 8)["deferred"]

    def test_the_fixture_leaves_two_unreviewed(self):
        self.assertEqual(len(self.unreviewed), 2)

    def test_defer_stores_the_named_entries(self):
        r = gate().record(self.root, "defer", self.p, CREATED, decided_by=APPROVER, entries=self.unreviewed, **DEFER)
        self.assertEqual(r["entries"], self.unreviewed)
        self.assertEqual(log(self.root)[-1]["entries"], self.unreviewed)
        self.assertEqual(len(r["batch_keys"]), 8)

    def test_a_key_not_in_the_proposal_is_not_recorded(self):
        with self.assertRaises(ValueError):
            gate().record(self.root, "defer", self.p, CREATED, decided_by=APPROVER,
                          entries=[self.unreviewed[0], "greenhouse:faire:1"], **DEFER)
        self.assertEqual(log(self.root), [])

    def test_entries_must_be_a_nonempty_list_of_strings(self):
        for bad in ([], "greenhouse:faire:9000000101", [1], [None]):
            with self.subTest(entries=bad), self.assertRaises(ValueError):
                gate().record(self.root, "defer", self.p, CREATED, decided_by=APPROVER, entries=bad, **DEFER)
        self.assertEqual(log(self.root), [])

    def test_a_defer_without_entries_is_unchanged(self):
        r = gate().record(self.root, "defer", self.p, CREATED, decided_by=APPROVER, **DEFER)
        self.assertNotIn("entries", r)


class CliDeferEntries(Setup):
    def write_proposal(self, n=10):
        path = self.root / "p10.json"
        p = proposal(n)
        path.write_text(json.dumps(p), encoding="utf-8")
        return path, p

    def defer(self, path, *entries):
        args = ["defer", "--proposal", str(path), "--condition", DEFER["condition"], "--checker", DEFER["checker"],
                "--by-date", DEFER["by"], "--by", APPROVER, "--now", CREATED.isoformat()]
        if entries:
            args += ["--entries", *entries]
        return cli(self.root, *args)

    def test_cli_defer_names_the_unreviewed_keys(self):
        path, p = self.write_proposal()
        unreviewed = attention().queue(p["entries"], 8)["deferred"]
        code, out, msg = self.defer(path, *unreviewed)
        self.assertEqual(code, 0, msg)
        self.assertEqual(out["entries"], unreviewed)
        self.assertEqual(out["decided_by"], APPROVER)

    def test_cli_defer_refuses_an_unknown_key(self):
        path, _ = self.write_proposal()
        code, _, msg = self.defer(path, "greenhouse:faire:1")
        self.assertNotEqual(code, 0)
        self.assertIn("not recorded", str(msg))

    def test_a_deferred_key_stays_in_later_proposals(self):
        code, _, msg = self.defer(self.proposal, key(1))
        self.assertEqual(code, 0, msg)
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID, "--created-at", "2099-01-01T13:00:00+00:00")
        self.assertEqual(code, 0, msg)
        self.assertEqual(out["excluded"], [])
        p = json.loads((self.root / out["proposal"]).read_text(encoding="utf-8"))
        self.assertIn(key(1), [e["key"] for e in p["entries"]])
