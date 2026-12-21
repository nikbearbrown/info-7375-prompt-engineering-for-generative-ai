"""Unit tests for step 5: shared evidence as overlapping located spans, and analyst caching."""
import json
import tempfile
import unittest
from pathlib import Path

from readback.grounding import locate, shared_evidence
from readback.inputs import load_dataset
from readback.ledger import Ledger
from readback.loop import Engine
from readback.policy import PolicyDenied

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"

TRANSCRIPT = (
    "[00:01:02] A (PM): Okay, so the remote should be easy to find if lost.\n"
    "[00:01:09] B (ID): I I think we can make a decision about that later.\n"
    "[00:01:15] C (UI): Sure, yeah.\n"
)
SOURCES = {"transcript": TRANSCRIPT, "output": "Unresolved: whether the remote should be easy to find if lost."}


def read(source):
    if source not in SOURCES:
        raise PolicyDenied("source_not_allowed")
    return SOURCES[source]


def cite(quote, source="transcript"):
    return {"source": source, "quote": quote}


class SharedEvidenceTests(unittest.TestCase):
    def test_identical(self):
        q = "we can make a decision about that later"
        self.assertTrue(shared_evidence([cite(q)], [cite(q)], read))

    def test_containment(self):
        # The smoke-run case: B's quote lies inside A's.
        a = cite("I I think we can make a decision about that later.")
        b = cite("I think we can make a decision about that later.")
        self.assertTrue(shared_evidence([a], [b], read))
        self.assertTrue(shared_evidence([b], [a], read))

    def test_partial_overlap(self):
        a = cite("the remote should be easy to find")
        b = cite("easy to find if lost")
        self.assertTrue(shared_evidence([a], [b], read))

    def test_adjacent_not_overlapping(self):
        a = cite("the remote should be easy to fi")
        b = cite("nd if lost")
        (a0, a1), = locate(a["quote"], TRANSCRIPT, "transcript")
        (b0, b1), = locate(b["quote"], TRANSCRIPT, "transcript")
        self.assertEqual(a1, b0)  # spans touch exactly; half-open, so no character is shared
        self.assertFalse(shared_evidence([a], [b], read))

    def test_different_lines(self):
        a = cite("easy to find if lost")
        b = cite("Sure, yeah.")
        self.assertFalse(shared_evidence([a], [b], read))

    def test_different_sources_not_shared(self):
        q = "easy to find if lost"
        self.assertFalse(shared_evidence([cite(q, "transcript")], [cite(q, "output")], read))

    def test_unlocatable_and_refused_not_shared(self):
        self.assertFalse(shared_evidence([cite("not in the meeting")], [cite("not in the meeting")], read))
        self.assertFalse(shared_evidence([cite("x", "summary")], [cite("x", "summary")], read))
        self.assertFalse(shared_evidence([cite("")], [cite("")], read))

    def test_any_pair_suffices(self):
        a = [cite("Sure, yeah."), cite("decision about that later")]
        b = [cite("easy to find if lost"), cite("make a decision about")]
        self.assertTrue(shared_evidence(a, b, read))


class StubProvider(object):
    name = "stub"

    def __init__(self):
        self.calls = 0

    def model(self, judge):
        return "stub-model"

    def analyst(self, clause, clause_text, item, reading_a, reading_b, prompt):
        self.calls += 1
        return json.dumps({"phrase": "didn't settle", "question": "Q?", "proposed_text": "had not agreed on",
                           "implements": "A"})


class AnalystCacheTests(unittest.TestCase):
    def test_cached_by_prompt_hash_and_attempt(self):
        with tempfile.TemporaryDirectory() as t:
            ds = load_dataset(DATA)
            prov = StubProvider()
            ledger = Ledger(Path(t) / "run" / "ledger.jsonl", "t")
            engine = Engine(ds, prov, ledger, None, 10, Path(t) / "cache")
            reading = {"judge": "A", "model": "m", "test": "t", "verdict": "pass", "cites": []}
            args = ("C4", "old text", "ES2010b", reading, dict(reading, judge="B", verdict="fail"))
            first, err, _ = engine.propose(*args)
            again, _, _ = engine.propose(*args)
            self.assertIsNone(err)
            self.assertEqual(first, again)
            self.assertEqual((prov.calls, engine.calls), (1, 1))
            engine.propose(*args, attempt=2)  # a retry is a fresh call, not the cached answer
            self.assertEqual((prov.calls, engine.calls), (2, 2))
            engine.propose("C4", "other text", "ES2010b", reading, args[4])  # new prompt, new call
            self.assertEqual(prov.calls, 3)
            types = [e["type"] for e in Ledger.read(ledger.path)]
            self.assertEqual(types, ["analyst.call", "analyst.reply", "analyst.cached", "analyst.reply",
                                     "analyst.call", "analyst.reply", "analyst.call", "analyst.reply"])
            # A resumed engine counts only real calls.
            self.assertEqual(Engine(ds, prov, ledger, None, 10, Path(t) / "cache").calls, 3)


if __name__ == "__main__":
    unittest.main()
