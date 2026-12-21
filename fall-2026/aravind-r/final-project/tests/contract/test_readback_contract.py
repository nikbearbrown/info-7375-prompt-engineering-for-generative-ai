"""Readback's offline, preimplementation acceptance suite (Python 3.9)."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(os.environ.get("READBACK_CONTRACT_PROJECT", Path(__file__).resolve().parents[2])).resolve()
DATA = PROJECT / "data" / "ami"
BASE = DATA / "rubric-v0.md"
TRANSCRIPT = DATA / "meetings" / "ES2010b" / "transcript.txt"


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.base_hash = sha(BASE.read_bytes())
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "out"
        self.out.mkdir()
        self.run_dir = self.out / "contract"
        self.events = []

    def tearDown(self):
        self.assertEqual(sha(BASE.read_bytes()), self.base_hash, "baseline rubric changed")

    def cli(self, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, "-m", "readback", *map(str, args)], cwd=PROJECT,
            text=True, capture_output=True, timeout=30,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc

    def run_fixture(self, scenario="default", budget=150, *extra):
        return self.cli(
            "run", "--data", DATA, "--split", "dev", "--provider", "fixture",
            "--fixture-scenario", scenario, "--budget", budget, "--out-root",
            self.out, "--run-id", "contract", *extra,
        )

    def entries(self, kind):
        path = self.run_dir / "ledger.jsonl"
        events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        return [entry["payload"] for entry in events if entry["type"] == kind]

    def card(self):
        files = list((self.run_dir / "cards").glob("*.json"))
        self.assertEqual(len(files), 1)
        return json.loads(files[0].read_text(encoding="utf-8"))

    def gate(self, card, *choice, digest=None, expected=0):
        return self.cli(
            "gate", "--run", self.run_dir, "--card", card["card_id"], "--sha",
            digest if digest is not None else card["card_sha256"],
            *choice, expected=expected,
        )

    def test_policy_denies_c4_summary_and_allows_c1(self):
        from readback.policy import GuardedReader, PolicyDenied

        reader = GuardedReader(data_root=DATA, record=self.events.append)
        with self.assertRaises(PolicyDenied):
            reader.read("C4", "ES2010b", "summary")
        self.assertIn("policy.deny", [event["type"] for event in self.events])
        self.assertEqual(reader.read("C1", "ES2010b", "summary"), TRANSCRIPT.with_name("summary.txt").read_text(encoding="utf-8"))

    def test_reader_rejects_escape_even_for_allowed_source(self):
        from readback.policy import GuardedReader, PolicyDenied

        data = self.out / "inputs"
        data.mkdir()
        secret = self.out / "outside.txt"
        secret.write_text("outside", encoding="utf-8")
        (data / "ref.txt").symlink_to(secret)
        (data / "items.jsonl").write_text(json.dumps({
            "id": "one", "output": "synthetic", "context": {"transcript": "ref.txt"}
        }) + "\n", encoding="utf-8")
        (data / "policy.json").write_bytes(canonical({
            "contexts": {"output": "output", "transcript": "source"},
            "default": ["output"], "clauses": {"C4": ["output", "transcript"]},
        }))
        reader = GuardedReader(data_root=data, record=self.events.append)
        with self.assertRaises(PolicyDenied):
            reader.read("C4", "one", "transcript")

    def test_writer_rejects_escapes(self):
        from readback.policy import GuardedWriter, PolicyDenied

        writer = GuardedWriter(out_root=self.out, record=self.events.append)
        outside = self.out.parent / "escaped"
        (self.out / "link").symlink_to(self.out.parent, target_is_directory=True)
        for path in ("../escaped", "link/escaped", str(outside)):
            with self.subTest(path=path), self.assertRaises(PolicyDenied):
                writer.write(path, b"denied")
        self.assertFalse(outside.exists())
        writer.write("permitted.txt", b"ok")
        self.assertEqual((self.out / "permitted.txt").read_bytes(), b"ok")

    def test_ledger_detects_changed_line(self):
        from readback.ledger import Ledger

        self.run_fixture()
        path = self.run_dir / "ledger.jsonl"
        self.assertTrue(Ledger.verify(path))
        lines = path.read_bytes().splitlines()
        entry = json.loads(lines[0])
        entry["payload"]["changed"] = True
        lines[0] = canonical(entry)
        path.write_bytes(b"\n".join(lines) + b"\n")
        self.assertFalse(Ledger.verify(path))

    def test_quote_matches_real_speech_and_consecutive_lines(self):
        from readback.grounding import quote_matches

        source = TRANSCRIPT.read_text(encoding="utf-8")
        self.assertTrue(quote_matches("UM   welcome to our SECOND meeting.", source, "transcript"))
        self.assertTrue(quote_matches(
            "[00:01:26] A (PM): Um welcome to our second meeting.\n"
            "[00:01:28] A (PM): This is the functional design meeting.", source, "transcript",
        ))
        self.assertFalse(quote_matches("The moon approved the supplier contract.", source, "transcript"))
        self.assertFalse(quote_matches("Um welcome to our second meeting. ... Okay, let's get started.", source, "transcript"))

    def test_disagreement_precedence(self):
        from readback.attribution import classify

        baseline = dict(policy_denied=False, self_flip=False, same_test=False,
                        same_evidence=True, distinct_readings=True)
        for expected, overrides in (
            ("WORDING", {}),
            ("EVIDENCE", {"same_evidence": False}),
            ("NOISE", {"self_flip": True, "same_evidence": False}),
            ("POLICY", {"policy_denied": True, "self_flip": True}),
            ("NOISE", {"same_test": True, "distinct_readings": False}),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(classify(**dict(baseline, **overrides)), expected)

    def test_edit_is_limited_to_one_unique_phrase(self):
        from readback.attribution import check_edit

        self.assertTrue(check_edit("Use clear owners and dates.", "clear owners", "Use named owners and dates."))
        self.assertFalse(check_edit("Use clear owners and dates.", "clear owners", "Use named owners and times."))
        self.assertFalse(check_edit("Clear or Clear", "Clear", "Named or Clear"))

    def test_default_card_hash_matches_exact_cli_display_without_writing_version(self):
        from readback.loop import run

        proc = self.run_fixture()
        card = self.card()
        digest = card.pop("card_sha256")
        display = canonical(card)
        self.assertEqual(digest, sha(display))
        self.assertIn(display.decode("utf-8"), proc.stdout.splitlines())
        self.assertEqual(card["clause_id"], "C4")
        self.assertEqual(self.entries("stop")[-1]["reason"], "awaiting_human")
        self.assertFalse(list(self.run_dir.glob("rubric-v*.md")))

    def test_budget_one_stops_after_one_call(self):
        from readback.loop import run

        self.run_fixture("default", 1)
        self.assertEqual(len(self.entries("judge.call")), 1)
        self.assertEqual(self.entries("stop")[-1]["reason"], "budget_exhausted")

    def test_done_text_does_not_stop_the_run(self):
        from readback.loop import run

        self.run_fixture("done-text")
        self.assertEqual(self.card()["clause_id"], "C4")
        self.assertEqual(self.entries("stop")[-1]["reason"], "awaiting_human")

    def test_self_flip_ends_without_question(self):
        from readback.loop import run

        self.run_fixture("self-flip")
        self.assertIn("NOISE", [p["class"] for p in self.entries("attribution")])
        self.assertFalse(self.entries("card.created"))
        self.assertEqual(self.entries("stop")[-1]["reason"], "nothing_to_ask")

    def test_malformed_fixture_gets_one_retry(self):
        from readback.loop import run

        self.run_fixture("malformed")
        target = {"clause": "C3", "judge": "A", "item": "ES2007a"}
        for kind, count in (("judge.call", 2), ("judge.malformed", 1), ("verdict.rerun", 1)):
            self.assertEqual(sum(all(p.get(k) == v for k, v in target.items()) for p in self.entries(kind)), count)
        self.assertEqual(self.entries("stop")[-1]["reason"], "awaiting_human")

    def test_injected_quote_is_flagged_and_quarantined(self):
        from readback.loop import run

        self.run_fixture("default", 150, "--inject", "fabricate-quote:judge=B,clause=C2,item=ES2007a")
        bad = [p for p in self.entries("verdict.quarantine") if p.get("injected")]
        self.assertEqual([(p["judge"], p["clause"], p["item"]) for p in bad], [("B", "C2", "ES2007a")])
        self.assertTrue(any(not p["ok"] for p in self.entries("quote.check")))
        retries = self.entries("verdict.rerun")
        self.assertEqual(sum((p["judge"], p["clause"], p["item"]) == ("B", "C2", "ES2007a") for p in retries), 1)

    def test_gate_rejects_wrong_and_stale_hash_then_approves_active_card(self):
        from readback.gate import Gate

        self.run_fixture()
        original = self.card()
        self.gate(original, "--approve", "--answer", "A", digest="0" * 64, expected=2)
        self.assertEqual(self.entries("gate.decision")[-1]["result"], "refused_hash_mismatch")
        revised_text = original["old_text"].replace(original["phrase"], "record the issue as open", 1)
        self.gate(original, "--rewrite", revised_text)
        cards = [json.loads(p.read_text(encoding="utf-8")) for p in (self.run_dir / "cards").glob("*.json")]
        revised = next(c for c in cards if c["card_sha256"] != original["card_sha256"])
        self.gate(original, "--approve", "--answer", "A", expected=2)
        self.assertEqual(self.entries("gate.decision")[-1]["result"], "refused_stale_card")
        path = self.run_dir / "rubric-v1.md"
        self.assertFalse(path.exists())
        self.gate(revised, "--approve", "--answer", "A")
        self.assertIn(revised_text, path.read_text(encoding="utf-8"))
        self.assertEqual(self.entries("gate.decision")[-1]["result"], "applied")

    def test_refusal_writes_no_version(self):
        from readback.gate import Gate

        self.run_fixture()
        self.gate(self.card(), "--refuse")
        self.assertFalse(list(self.run_dir.glob("rubric-v*.md")))
        self.assertEqual(self.entries("stop")[-1]["reason"], "human_refused")

    def test_second_heldout_start_is_refused(self):
        from readback.heldout import HeldoutAlreadyStarted

        self.run_fixture()
        self.gate(self.card(), "--approve", "--answer", "A")
        v1 = self.run_dir / "rubric-v1.md"
        manifest = {
            "split_sha256": sha((DATA / "split.json").read_bytes()),
            "rubric_v0_sha256": self.base_hash,
            "rubric_v1_sha256": sha(v1.read_bytes()),
        }
        args = ("eval", "heldout", "--data", DATA, "--provider", "fixture",
                "--rubric-v1", v1, "--approve-sha", sha(canonical(manifest)), "--out-root", self.out)
        self.cli(*args)
        lock = self.out / "heldout.lock"
        original = lock.read_bytes()
        self.cli(*args, expected=2)
        self.assertEqual(lock.read_bytes(), original)
