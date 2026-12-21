"""Unit tests for step 8: the analyst's recorded reading and who wrote the text the gate applies."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readback.canon import sha256_hex
from readback.inputs import load_dataset
from readback.ledger import Ledger
from readback.loop import Engine, survey
from readback.policy import GuardedReader, GuardedWriter
from readback.providers import FixtureProvider

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"
COMMITTED_C2 = PROJECT / "out" / "planted-dev" / "vague-C2"  # the live SEEDED run holding r0-C2-1


def copy_pre_gate_c2(dest):
    """Copy the committed vague-C2 run as it stood before any gate decision: the ledger prefix up
    to the first gate.decision (a prefix of a hash chain still verifies), only card r0-C2-1, and
    no rubric-v1.md. The committed run was later gated (r0-C2-4 approved), so tests that need the
    ungated r0-C2-1 must not copy the folder whole."""
    shutil.copytree(str(COMMITTED_C2), str(dest))
    lines = (dest / "ledger.jsonl").read_bytes().split(b"\n")[:-1]
    keep = []
    for line in lines:
        if json.loads(line.decode("utf-8"))["type"] == "gate.decision":
            break
        keep.append(line)
    (dest / "ledger.jsonl").write_bytes(b"\n".join(keep) + b"\n")
    for f in (dest / "cards").glob("*.json"):
        if f.name != "r0-C2-1.json":
            f.unlink()
    for f in dest.glob("rubric-v[0-9]*.md"):  # version files only, never rubric-variant.md
        f.unlink()


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.out = self.tmp / "out"
        self.run_dir = self.out / "u"
        self.v0 = sha256_hex((DATA / "rubric-v0.md").read_bytes())

    def tearDown(self):
        self.assertEqual(sha256_hex((DATA / "rubric-v0.md").read_bytes()), self.v0)

    def cli(self, *args, expected=0):
        p = subprocess.run([sys.executable, "-m", "readback", *map(str, args)], cwd=PROJECT, text=True,
                           capture_output=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return p

    def events(self, kind=None, run=None):
        es = Ledger.read((run or self.run_dir) / "ledger.jsonl")
        return [e for e in es if kind is None or e["type"] == kind]

    def fixture_run(self):
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "fixture", "--out-root", self.out,
                 "--run-id", "u")
        return json.loads((self.run_dir / "cards" / "r0-C4-1.json").read_text())

    def gate(self, card, *action, expected=0, run=None):
        return self.cli("gate", "--run", run or self.run_dir, "--card", card["card_id"], "--sha",
                        card["card_sha256"], *action, expected=expected)

    def last_decision(self, run=None):
        return self.events("gate.decision", run)[-1]["payload"]


class AnalystReply(Base):
    def test_full_reply_is_logged_and_the_card_points_to_it(self):
        card = self.fixture_run()
        replies = self.events("analyst.reply")
        self.assertEqual(len(replies), 1)
        r = replies[0]
        p = r["payload"]
        self.assertEqual((p["clause"], p["item"], p["attempt"], p["ok"], p["cached"]), ("C4", "ES2010b", 1, True, False))
        self.assertEqual(p["reply_sha256"], sha256_hex(p["reply"]))
        self.assertEqual(json.loads(p["reply"])["implements"], "A")
        created = self.events("card.created")[-1]["payload"]
        self.assertEqual((created["provenance"], created["author"], created["analyst_reply_seq"]),
                         ("analyst", "analyst", r["seq"]))
        self.assertNotIn("implements", card)  # the reading is read from the ledger, not the card

    def test_reply_without_implements_is_malformed_retried_once_then_an_error(self):
        class NoReading(FixtureProvider):
            def analyst(self, *a):
                obj = json.loads(FixtureProvider.analyst(self, *a))
                del obj["implements"]
                return json.dumps(obj)

        ds = load_dataset(DATA)
        ledger = Ledger(self.run_dir / "ledger.jsonl", "u")
        writer = GuardedWriter(self.out, record=ledger.record)
        reader = GuardedReader(ds.root, ledger.record, items=ds.items, policy=ds.policy)
        engine = Engine(ds, NoReading("default"), ledger, reader, 150, self.out / "cache")
        reason, cards = survey(engine, writer, self.run_dir, "u", ds.rubric, ds.split_ids("dev"), 0)
        self.assertEqual((reason, cards), ("nothing_to_ask", []))
        replies = [e["payload"] for e in self.events("analyst.reply")]
        self.assertEqual([(p["attempt"], p["ok"]) for p in replies], [(1, False), (2, False)])
        self.assertIn("implements", replies[0]["error"])
        outcomes = [e["payload"].get("outcome") for e in self.events("probe") if e["payload"]["clause"] == "C4"]
        self.assertEqual(outcomes.count("analyst_malformed"), 2)
        err = self.events("analyst.error")
        self.assertEqual([(e["payload"]["clause"], e["payload"]["attempts"]) for e in err], [("C4", 2)])
        self.assertEqual(self.events("card.created"), [])
        cached = [f.read_text(encoding="utf-8") for f in (self.out / "cache").glob("*.json")]
        self.assertFalse(any("proposed_text" in c for c in cached))  # malformed replies are never cached


class AnalystCards(Base):
    def test_answer_matching_the_recorded_reading_is_applied(self):
        card = self.fixture_run()
        self.gate(card, "--approve", "--answer", "A")
        d = self.last_decision()
        self.assertEqual((d["result"], d["provenance"], d["implements"], d["answer"], d["declared_implements"]),
                         ("applied", "analyst", "A", "A", None))
        self.assertEqual(d["source_seq"], self.events("analyst.reply")[-1]["seq"])
        self.assertIn(card["proposed_text"], (self.run_dir / "rubric-v1.md").read_text(encoding="utf-8"))

    def test_answer_differing_from_the_recorded_reading_is_refused(self):
        card = self.fixture_run()
        p = self.gate(card, "--approve", "--answer", "B", expected=2)
        self.assertIn("refused_answer_mismatch", p.stdout)
        self.assertIn("--rewrite", p.stdout)
        d = self.last_decision()
        self.assertEqual((d["result"], d["implements"], d["answer"]), ("refused_answer_mismatch", "A", "B"))
        self.assertFalse((self.run_dir / "rubric-v1.md").exists())
        self.gate(card, "--approve", "--answer", "A")  # still the active card: the refusal changed nothing

    def test_card_without_a_recorded_reading_is_refused(self):
        # A copy of the committed live run holding r0-C2-1, which was drafted before readings were logged.
        committed_before = sha256_hex((COMMITTED_C2 / "ledger.jsonl").read_bytes())
        run = self.tmp / "planted-dev" / "vague-C2"
        copy_pre_gate_c2(run)
        pre_gate = len(Ledger.read(run / "ledger.jsonl"))
        card = json.loads((run / "cards" / "r0-C2-1.json").read_text())
        for answer in ("A", "B"):
            p = self.gate(card, "--approve", "--answer", answer, expected=2, run=run)
            self.assertIn("refused_reading_unrecorded", p.stdout)
            self.assertIn("--rewrite", p.stdout)
            self.assertEqual(self.last_decision(run)["result"], "refused_reading_unrecorded")
        self.assertFalse((run / "rubric-v1.md").exists())
        # Two refusals were appended to the copy; the committed run itself is untouched.
        self.assertEqual(len(Ledger.read(run / "ledger.jsonl")), pre_gate + 2)
        self.assertEqual(sha256_hex((COMMITTED_C2 / "ledger.jsonl").read_bytes()), committed_before)

    def test_card_file_swapped_with_a_self_consistent_hash_is_refused(self):
        from readback.canon import canonical
        from readback.loop import DISPLAY_KEYS

        card = self.fixture_run()
        forged = dict(card, proposed_text=card["old_text"].replace(card["phrase"], "were argued about", 1))
        forged["card_sha256"] = sha256_hex(canonical({k: forged[k] for k in DISPLAY_KEYS}))
        (self.run_dir / "cards" / "r0-C4-1.json").write_text(json.dumps(forged), encoding="utf-8")
        p = self.gate(forged, "--approve", "--answer", "A", expected=2)
        self.assertIn("refused_hash_mismatch", p.stdout)  # the ledger's card.created digest disagrees
        self.assertFalse((self.run_dir / "rubric-v1.md").exists())


class HumanRewrites(Base):
    def rewrite(self, card, text, *answer):
        p = self.gate(card, "--rewrite", text, *answer)
        created = self.events("card.created")[-1]["payload"]
        new = json.loads((self.run_dir / "cards" / ("%s.json" % created["card_id"])).read_text())
        return p, created, new

    def test_rewrite_with_answer_then_mismatched_approval_is_refused(self):
        card = self.fixture_run()
        text = card["old_text"].replace(card["phrase"], "were left open", 1)
        p, created, new = self.rewrite(card, text, "--answer", "B")
        self.assertIn("author: human · implements: B", p.stdout)
        self.assertEqual((created["provenance"], created["author"], created["implements"], created["supersedes"]),
                         ("human_rewrite", "human", "B", "r0-C4-1"))
        rw = self.events("gate.decision")[-1]
        self.assertEqual((rw["payload"]["result"], rw["payload"]["implements"], rw["payload"]["author"],
                          rw["payload"]["new_card_sha256"], created["rewrite_seq"]),
                         ("rewritten", "B", "human", new["card_sha256"], rw["seq"]))
        p = self.gate(new, "--approve", "--answer", "A", expected=2)
        self.assertIn("refused_answer_mismatch", p.stdout)
        self.assertFalse((self.run_dir / "rubric-v1.md").exists())
        self.gate(new, "--approve", "--answer", "B")
        d = self.last_decision()
        self.assertEqual((d["result"], d["provenance"], d["implements"], d["declared_implements"]),
                         ("applied", "human_rewrite", "B", None))
        self.assertIn(text, (self.run_dir / "rubric-v1.md").read_text(encoding="utf-8"))

    def test_rewrite_without_answer_then_approval_records_the_declaration(self):
        card = self.fixture_run()
        text = card["old_text"].replace(card["phrase"], "were left open", 1)
        p, created, new = self.rewrite(card, text)
        self.assertIn("not declared", p.stdout)
        self.assertEqual((created["provenance"], created["author"], created["implements"]),
                         ("human_rewrite", "human", None))
        self.gate(new, "--approve", "--answer", "B")
        d = self.last_decision()
        self.assertEqual((d["result"], d["provenance"], d["author"], d["implements"], d["declared_implements"],
                          d["answer"]), ("applied", "human_rewrite", "human", None, "B", "B"))
        self.assertIn(text, (self.run_dir / "rubric-v1.md").read_text(encoding="utf-8"))

    def test_answer_with_refuse_or_defer_is_refused(self):
        card = self.fixture_run()
        for action in ("--refuse", "--defer"):
            p = self.gate(card, action, "--answer", "A", expected=2)
            self.assertIn("--answer goes with --approve or --rewrite only", p.stdout)


if __name__ == "__main__":
    unittest.main()
