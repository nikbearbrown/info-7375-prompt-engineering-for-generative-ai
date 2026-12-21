"""Offline tests of the JS5 gate (APPROVAL.md A1-A9), the flag, the re-check and the evaluation set.

A small constructed world in a temporary folder: one Lever board with two made-up jobs, a persona copy, and JS2-style
run records. Nothing here touches the network or the real runs/ folder.

    python3 -m unittest tests.test_gate -v
"""

import gzip
import hashlib
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from js5 import flags, gate, recheck
from js5.common import EXPIRY, ROOT, canonical, iso, sha256, write_json
from js5.propose import fingerprint, raw_job_sha256

T0 = datetime(2026, 12, 14, 1, 0, 0, tzinfo=timezone.utc)
JOBS = [{"id": "job-a", "text": "Software Engineer A", "categories": {"location": "New York, NY"}},
        {"id": "job-b", "text": "Software Engineer B", "categories": {"location": "Seattle, WA"}}]


def answers(*values):
    it = iter(values)
    return lambda prompt: next(it)


class World:
    def __init__(self, n_items=2, flagged=()):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "persona").mkdir()
        shutil.copy(ROOT / "persona" / "aarav-patel.resume.example.json", self.root / "persona")
        self.persona_sha = sha256((self.root / "persona" / "aarav-patel.resume.example.json").read_bytes())
        items = []
        for i in range(n_items):
            job = JOBS[i % 2] if i < 2 else dict(JOBS[0], id="job-%d" % i)
            items.append({"rank": i + 1, "job": "lever/palantir/%s" % job["id"], "board": "lever/palantir",
                          "id": job["id"], "title": job["text"], "location": job["categories"]["location"],
                          "url": "https://jobs.lever.co/x/%s" % job["id"], "ids": [job["id"]], "score": 5,
                          "failed": [], "skills": ["Python", "Java"], "text_sha256": "t",
                          "raw_job_sha256": raw_job_sha256(job),
                          "escalate": {"needs": flags.WHO, "because": ["TS/SCI"]} if i + 1 in flagged else None})
        self.proposal = {"scope": {"run_id": "2026-12-14T005000Z", "run_started_at": "2026-12-14T00:50:00+00:00",
                                   "source": "live", "boards": ["lever/palantir"], "board_body_sha256": {},
                                   "persona_sha256": self.persona_sha, "filter": "FILTER.md v1.1 (JS3)", "batch": "test"},
                         "items": items, "created_at": iso(T0), "expires_at": iso(T0 + EXPIRY)}
        self.proposal["fingerprint"] = fingerprint(self.proposal)
        self.path = self.root / "runs" / "2026-12-14T005000Z" / "proposal.json"
        write_json(self.path, self.proposal)

    def run_record(self, run_id, started, jobs, source="live"):
        body = json.dumps(jobs).encode("utf-8")
        raw = "jobs/raw/%s.body.gz" % run_id
        (self.root / "jobs" / "raw").mkdir(parents=True, exist_ok=True)
        (self.root / raw).write_bytes(gzip.compress(body))
        record = {"run_id": run_id, "source": source, "started_at": iso(started),
                  "boards": [{"key": "lever/palantir", "status": "ok",
                              "attempts": [{"raw_file": raw, "raw_sha256": hashlib.sha256(body).hexdigest()}]}]}
        path = self.root / "jobs" / "runs" / ("%s.json" % run_id)
        write_json(path, record)
        return path

    def decide(self, *keys, at=T0 + timedelta(minutes=5)):
        flat = ["Varnika M", "i"]
        for k in keys:
            flat += [k, "a reason"]
        return gate.decide(self.path, root=self.root, ask=answers(*flat), out=lambda *a: None,
                           isatty=lambda: True, now=lambda: at)

    def apply(self, record, at=T0 + timedelta(minutes=20), seeded=False):
        return gate.apply(self.path, record, root=self.root, now=lambda: at, seeded=seeded, out=lambda *a: None)


def failed(result):
    return [c["condition"] for c in result["checks"] if not c["passed"]]


class GateTests(unittest.TestCase):
    def test_one_changed_posting_changes_the_fingerprint_and_key_order_does_not(self):
        w = World()
        changed = json.loads(json.dumps(w.proposal))
        changed["items"][1]["title"] += "!"
        self.assertNotEqual(fingerprint(w.proposal), fingerprint(changed))
        reordered = json.loads(json.dumps(w.proposal), object_pairs_hook=lambda pairs: dict(reversed(pairs)))
        self.assertEqual(fingerprint(w.proposal), fingerprint(reordered))

    def test_a_full_approval_writes_the_list_once_and_a_replay_is_refused(self):
        w = World()
        w.decide("a", "r")
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        first = w.apply(record)
        self.assertTrue(first["passed"], failed(first))
        written = json.loads(Path(first["written"]).read_text())
        self.assertEqual([p["id"] for p in written["postings"]], ["job-a"])  # the refused job is not written
        replay = w.apply(record, at=T0 + timedelta(minutes=21))
        self.assertEqual(failed(replay), ["A9"])
        self.assertIsNone(replay["written"])

    def test_two_attempts_in_the_same_second_keep_both_records(self):
        w = World()
        w.decide("a", "a")
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        w.apply(record)
        w.apply(record)  # same clock: the replay must not overwrite the first attempt's record
        saved = sorted(p.name for p in w.path.parent.glob("apply-*.json"))
        self.assertEqual(len(saved), 2, saved)
        self.assertEqual(sorted(json.loads((w.path.parent / n).read_text())["passed"] for n in saved), [False, True])

    def test_a_posting_changed_after_my_yes_makes_the_old_yes_stop_counting(self):
        w = World()
        w.decide("a", "a")
        changed = json.loads(w.path.read_text())
        changed["items"][0]["location"] = "London, United Kingdom"
        changed["fingerprint"] = fingerprint(changed)  # even a re-stamped file cannot ride on the old decision
        w.path.write_text(json.dumps(changed))
        result = w.apply(w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS))
        self.assertIn("A2", failed(result))
        self.assertIsNone(result["written"])
        self.assertFalse((w.root / "approved").exists())

    def test_expiry_boundary_one_second_before_counts_and_at_expiry_does_not(self):
        w = World()
        w.decide("a", "a")
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        at_expiry = w.apply(record, at=T0 + EXPIRY)
        self.assertIn("A3", failed(at_expiry))
        before = w.apply(record, at=T0 + EXPIRY - timedelta(seconds=1))
        self.assertTrue(before["passed"], failed(before))

    def test_a_posting_gone_at_the_recheck_is_refused_and_nothing_is_written(self):
        w = World()
        w.decide("a", "a")
        result = w.apply(w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS[:1]))
        self.assertEqual(failed(result), ["A7"])
        self.assertFalse(result["recheck"]["rows"][1]["present"])
        self.assertFalse((w.root / "approved").exists())

    def test_a_recheck_from_before_my_decision_does_not_count(self):
        w = World()
        w.decide("a", "a", at=T0 + timedelta(minutes=15))
        result = w.apply(w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS))
        self.assertEqual(failed(result), ["A7"])

    def test_a_seeded_recheck_counts_only_with_seeded_and_never_writes_the_real_list(self):
        w = World()
        w.decide("a", "a")
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS, source="seeded")
        self.assertEqual(failed(w.apply(record)), ["A7"])
        seeded = w.apply(record, seeded=True)
        self.assertTrue(seeded["passed"], failed(seeded))
        self.assertTrue(seeded["written"].endswith("apply-later-SEEDED.json"))
        self.assertFalse((w.root / "approved").exists())

    def test_a_seeded_proposal_never_reaches_the_real_list(self):  # review finding 1
        w = World()
        changed = json.loads(w.path.read_text())
        changed["scope"]["derived_from"] = {"proposal_fingerprint": w.proposal["fingerprint"], "removed": "job-x"}
        changed["fingerprint"] = fingerprint(changed)
        w.path.write_text(json.dumps(changed))
        w.decide("a", "a")
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)  # a LIVE re-check
        without = w.apply(record)
        self.assertEqual(failed(without), ["A4"])
        self.assertFalse((w.root / "approved").exists())
        with_flag = w.apply(record, seeded=True)
        self.assertTrue(with_flag["written"].endswith("apply-later-SEEDED.json"), failed(with_flag))
        self.assertFalse((w.root / "approved").exists())

    def test_a_posting_changed_on_the_board_after_my_yes_is_refused(self):  # review finding 2: A7 CHANGED
        w = World()
        w.decide("a", "a")
        edited = [dict(JOBS[0], text="Software Engineer A (now Senior, 8+ years)"), JOBS[1]]
        result = w.apply(w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), edited))
        self.assertEqual(failed(result), ["A7"])
        row = result["recheck"]["rows"][0]
        self.assertTrue(row["present"])
        self.assertFalse(row["unchanged"])
        self.assertFalse((w.root / "approved").exists())

    def test_no_terminal_or_another_name_cannot_decide(self):
        w = World()
        with self.assertRaisesRegex(gate.Refused, "A1"):
            gate.decide(w.path, root=w.root, ask=answers("Varnika M"), isatty=lambda: False, now=lambda: T0)
        with self.assertRaisesRegex(gate.Refused, "A1"):
            gate.decide(w.path, root=w.root, ask=answers("Claude"), isatty=lambda: True, now=lambda: T0)

    def test_a_flagged_item_cannot_be_approved_only_escalated_or_refused(self):
        w = World(flagged=(2,))
        record = w.decide("a", "a", "e")  # item 2: "a" is not allowed, so the gate asks again and gets "e"
        self.assertEqual([r["decision"] for r in record["items"]], ["approve", "escalate"])
        self.assertEqual(record["items"][1]["needs"], flags.WHO)

    def test_more_than_ten_items_is_over_the_budget(self):
        w = World(n_items=11)
        with self.assertRaisesRegex(gate.Refused, "A5"):
            w.decide(*["a"] * 11)

    def test_paused_blocks_decide_and_apply(self):
        w = World()
        w.decide("a", "a")
        (w.root / "state" / "PAUSED").write_text("now")
        self.assertIn("A8", failed(w.apply(w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS))))
        with self.assertRaisesRegex(gate.Refused, "A8"):
            gate.decide(w.path, root=w.root, ask=answers("Varnika M"), isatty=lambda: True, now=lambda: T0)


class FlagAndRecheckTests(unittest.TestCase):
    def test_flag_versions_v2_and_v3_on_the_real_wording(self):
        self.assertIsNone(flags.escalation("Active US Security clearance, or eligibility and willingness to obtain "
                                           "a US Security clearance is beneficial but not necessary What We Require"))
        self.assertIsNotNone(flags.escalation("What We Require U.S. Person Required 1+ years of relevant work "
                                              "Strong engineering background, preferred in fields such as"))
        self.assertIsNone(flags.escalation("Active TS and 3+ years"))  # F4: an open gap, kept visible by this test

    def test_the_recheck_imports_nothing_from_the_code_it_checks(self):
        import ast
        tree = ast.parse((ROOT / "js5" / "recheck.py").read_text())
        names = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                 for alias in node.names}
        names |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(names & {"agent", "js3", "js4", "js5"}, set())


if __name__ == "__main__":
    unittest.main()
