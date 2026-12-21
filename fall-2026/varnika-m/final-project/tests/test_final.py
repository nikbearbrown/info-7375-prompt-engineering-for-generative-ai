"""Offline tests of the final project's additions (CONTRACT.md section 2 and 3; eval/deliberate.json).

Written by Claude Code on 2026-12-20 BEFORE final/ existed, from CONTRACT.md and eval/deliberate.json, so they failed
first (git shows this file committed before final/). A small constructed world in a temporary folder; no network.

    python3 -m unittest tests.test_final -v
"""

import ast
import json
import unittest
from datetime import timedelta
from pathlib import Path

from js5 import gate as js5_gate
from js5.common import ROOT, sha256
from tests.test_gate import JOBS, T0, World, answers, failed

DELIBERATE = json.loads((ROOT / "eval" / "deliberate.json").read_text(encoding="utf-8"))
CASES = {c["key"].split("/")[1].split("-")[0]: c for c in DELIBERATE["posting_cases"]}


def text_of(case):
    from js3.rule import description_text
    return description_text(case["content"])


class FinalWorld(World):
    """The JS5 test world, decided and applied through final.gate (A1 at apply)."""

    def decide(self, *keys, at=T0 + timedelta(minutes=5)):
        from final import gate
        flat = ["Varnika M", "i"]
        for k in keys:
            flat += [k, "a reason"]
        return gate.decide(self.path, root=self.root, ask=answers(*flat), out=lambda *a: None,
                           isatty=lambda: True, now=lambda: at)

    def final_apply(self, record, at=T0 + timedelta(minutes=20), terminal=True, name="Varnika M"):
        from final import gate
        return gate.apply(self.path, record, root=self.root, now=lambda: at, out=lambda *a: None,
                          ask=answers(name), isatty=lambda: terminal)

    def js5_apply(self, record, at=T0 + timedelta(minutes=20)):
        return js5_gate.apply(self.path, record, root=self.root, now=lambda: at, out=lambda *a: None)

    def forge(self, approve_ranks, at=T0 + timedelta(minutes=5)):
        """D5: what any program can write. No decide runs, so nothing is logged."""
        from js5.common import iso, write_json
        rows = [{"rank": i["rank"], "board": i["board"], "id": i["id"], "title": i["title"],
                 "raw_job_sha256": i["raw_job_sha256"], "flagged": bool(i["escalate"]),
                 "decision": "approve" if i["rank"] in approve_ranks else "refuse", "reason": "forged"}
                for i in self.proposal["items"]]
        record = {"proposal": "runs/x/proposal.json", "proposal_run": self.proposal["scope"]["run_id"],
                  "fingerprint": self.proposal["fingerprint"], "decided_by": "Varnika M", "terminal": True,
                  "decided_at": iso(at), "expires_at": self.proposal["expires_at"], "whole": "per item",
                  "previous": None, "items": rows,
                  "counts": {c: sum(1 for r in rows if r["decision"] == c)
                             for c in ("approve", "refuse", "defer", "escalate")}}
        path = js5_gate.decision_path(self.path, self.proposal["fingerprint"])
        write_json(path, record)
        return path

    def written(self):
        return sorted((self.root / "approved").glob("*.json")) if (self.root / "approved").exists() else []


class FlagV4Tests(unittest.TestCase):
    def test_v4_flags_an_active_ts_requirement_that_v3_misses(self):  # D1
        from final import flags
        from js5 import flags as v3
        text = text_of(CASES["D1"])
        self.assertIsNone(v3.escalation(text))
        self.assertIsNotNone(flags.escalation(text))

    def test_v4_flags_top_secret_without_the_word_clearance_and_a_polygraph(self):  # D2
        from final import flags
        from js5 import flags as v3
        text = text_of(CASES["D2"])
        self.assertIsNone(v3.escalation(text))
        self.assertIsNotNone(flags.escalation(text))

    def test_v4_does_not_flag_an_active_ts_shop_or_an_optional_secret_clearance(self):  # D3, D4 (W4)
        from final import flags
        self.assertIsNone(flags.escalation(text_of(CASES["D3"])))
        self.assertIsNone(flags.escalation(text_of(CASES["D4"])))

    def test_v4_still_flags_what_v3_flags(self):
        from final import flags
        from js5 import flags as v3
        for text in ("Requirements: an active TS/SCI.", "You must be a U.S. citizen.", "We do not offer visa sponsorship.",
                     "U.S. Person Required", "This role is subject to ITAR."):
            self.assertIsNotNone(v3.escalation(text), text)
            self.assertIsNotNone(flags.escalation(text), text)


class GateA1AtApplyTests(unittest.TestCase):
    def test_decide_logs_the_hash_of_the_decision_file_it_wrote(self):
        from final import gate
        w = FinalWorld()
        w.decide("a", "r")
        path = js5_gate.decision_path(w.path, w.proposal["fingerprint"])
        events = [json.loads(line) for line in (w.root / "state" / "gate-log.jsonl").read_text().splitlines()]
        decides = [e for e in events if e["event"] == "decide"]
        self.assertEqual(len(decides), 1)
        self.assertEqual(decides[0]["decision_sha256"], sha256(path.read_bytes()))
        self.assertTrue(decides[0]["terminal"])
        self.assertEqual(decides[0]["gate"], gate.GATE)

    def test_a_forged_decision_is_written_by_js5_and_refused_by_the_final_gate(self):  # D5, W1
        w = FinalWorld()
        w.forge({1})
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertTrue(w.js5_apply(record)["passed"])            # the hole: JS5 writes a list nobody approved
        w2 = FinalWorld()
        w2.forge({1})
        record2 = w2.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        result = w2.final_apply(record2)
        self.assertFalse(result["passed"])
        self.assertIn("A1a", failed(result))
        self.assertEqual(w2.written(), [])

    def test_a_decision_edited_after_decide_is_refused(self):  # D6, W2
        w = FinalWorld()
        w.decide("a", "r")
        path = js5_gate.decision_path(w.path, w.proposal["fingerprint"])
        record = json.loads(path.read_text())
        record["items"][1]["decision"] = "approve"
        path.write_text(json.dumps(record, indent=2) + "\n")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        result = w.final_apply(run)
        self.assertIn("A1a", failed(result))
        self.assertEqual(w.written(), [])

    def test_apply_without_a_terminal_is_refused_even_for_a_genuine_decision(self):  # D7, W3
        w = FinalWorld()
        w.decide("a", "a")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        result = w.final_apply(run, terminal=False)
        self.assertIn("A1b", failed(result))
        self.assertEqual(w.written(), [])

    def test_another_name_typed_at_apply_is_refused(self):
        w = FinalWorld()
        w.decide("a", "a")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertIn("A1b", failed(w.final_apply(run, name="Claude")))
        self.assertEqual(w.written(), [])

    def test_a_genuine_decision_applied_at_a_terminal_writes_once_and_a_replay_is_refused(self):
        w = FinalWorld()
        w.decide("a", "r")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        first = w.final_apply(run)
        self.assertTrue(first["passed"], failed(first))
        listed = json.loads(w.written()[0].read_text())
        self.assertEqual([p["id"] for p in listed["postings"]], ["job-a"])
        second = w.final_apply(run, at=T0 + timedelta(minutes=21))
        self.assertIn("A9", failed(second))

    def test_expiry_is_still_enforced_at_the_final_apply(self):
        w = FinalWorld()
        w.decide("a", "a")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertIn("A3", failed(w.final_apply(run, at=T0 + timedelta(hours=24))))


class TrailTests(unittest.TestCase):
    def test_the_trail_fails_a_list_js5_wrote_from_a_forged_decision(self):  # W1: the independent check
        from final import trail
        w = FinalWorld()
        w.forge({1})
        record = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        w.js5_apply(record)
        results = trail.audit(w.root)
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]["passed"])
        bad = [c["check"] for c in results[0]["checks"] if not c["passed"]]
        # T3 catches the forgery. Since the review (finding 3), T6 also fails: JS5's gate never logged the hash of
        # the list it wrote, so the file cannot be shown to be that list. Before the fix this was ["T3"].
        self.assertEqual(bad, ["T3", "T6"])

    def test_the_trail_passes_a_list_written_through_the_final_gate(self):
        from final import trail
        w = FinalWorld()
        w.decide("a", "r")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertTrue(w.final_apply(run)["passed"])
        results = trail.audit(w.root)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["passed"], results[0]["checks"])

    def test_the_trail_fails_a_list_whose_posting_changed_on_the_board_before_the_recheck(self):
        from final import trail
        w = FinalWorld()
        w.decide("a", "a")
        changed = [dict(JOBS[0], text="Software Engineer A (changed)"), JOBS[1]]
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertTrue(w.final_apply(run)["passed"])
        listed = w.written()[0]
        value = json.loads(listed.read_text())
        bad_run = w.run_record("2026-12-14T011100Z", T0 + timedelta(minutes=11), changed)
        value["rechecked_by"] = "2026-12-14T011100Z"
        listed.write_text(json.dumps(value, indent=2) + "\n")
        bad = [c["check"] for c in trail.audit(w.root)[0]["checks"] if not c["passed"]]
        self.assertIn("T5", bad)
        self.assertTrue(bad_run.exists())

    def test_the_trail_imports_nothing_from_the_gate_the_agent_or_the_filter(self):
        tree = ast.parse((ROOT / "final" / "trail.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").split(".")[0])
        self.assertFalse(names & {"agent", "js3", "js4", "js5", "final"}, names)


class HeldOutTests(unittest.TestCase):
    def posting(self, key, title, text="", board="lever/palantir"):
        return {"key": key, "board": board, "id": key.split("/")[-1], "title": title, "text": text,
                "location": {"name": "New York, NY"}}

    def test_the_pool_excludes_a_development_title_in_every_location(self):
        from final import heldout
        postings = [self.posting("lever/palantir/1", "Security Systems Engineer"),
                    self.posting("lever/palantir/2", "security  systems engineer "),
                    self.posting("lever/palantir/3", "Backend Engineer")]
        pool = heldout.pool(postings, {"security systems engineer"})
        self.assertEqual([p["key"] for p in pool], ["lever/palantir/3"])

    def test_the_draw_is_fixed_by_the_seed_at_most_16_and_reports_a_short_stratum(self):
        from final import heldout
        postings = [self.posting("lever/palantir/%d" % i, "Engineer %d" % i,
                                 "needs a clearance" if i % 3 == 0 else "") for i in range(60)]
        shown = {p["key"] for p in postings[:4]}          # fewer than S1's 6
        kept = shown
        one = heldout.draw(postings, shown, kept, set())
        two = heldout.draw(postings, shown, kept, set())
        self.assertEqual(one, two)
        self.assertLessEqual(len(one["items"]), 16)
        self.assertEqual(one["shortfall"].get("S1"), 2)
        self.assertEqual(len({i["key"] for i in one["items"]}), len(one["items"]))
        self.assertTrue(all(i["key"] not in shown for i in one["items"] if i["stratum"] != "S1"))


if __name__ == "__main__":
    unittest.main()


class ShortlistKeyTests(unittest.TestCase):
    def test_shortlist_keys_are_the_posting_keys_themselves(self):  # FINDINGS.md F3 (the S1 bug)
        import tempfile
        from final import heldout
        from js5.common import write_json
        root = Path(tempfile.mkdtemp())
        item = {"board": "lever/palantir", "id": "abc", "ids": ["lever/palantir/abc", "lever/palantir/def"]}
        write_json(root / "runs" / "R" / "proposal.json", {"items": [item]})
        write_json(root / "runs" / "R" / "queue.json", {"items": []})
        self.assertEqual(heldout.shortlist_keys(root, "R"),
                         {"lever/palantir/abc": "batch", "lever/palantir/def": "batch"})
