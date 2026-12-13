"""Gate tests (APPROVAL.md §2-§7). Offline, fixture clock, SIMULATED decision records (not real approvals).

    python3 -m unittest discover -s tests -v
"""

import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from js5 import agent, gate

T0 = datetime(2026, 12, 12, 15, 0, 0, tzinfo=timezone.utc)


def item(i, score=7, sha=None):
    return {"board": "ashby:openai", "id": f"id{i}", "title": f"Data Engineer {i}", "location": "San Francisco",
            "url": f"https://example.invalid/{i}", "score": score, "content_sha256": sha or f"{i:064d}"}


def make(n=3, extra=0):
    kept = [item(i, score=10 - (i % 4)) for i in range(n + extra)]
    scope = {"boards": ["ashby:openai"], "date": "2026-12-12", "filter": "v1.1", "filter_sha256": "f" * 64}
    return gate.make_proposal("RUN", scope, kept, [], T0)


def decide(p, **over):
    d = {"decision_id": "d-1", "decision": "approve", "approver": "Riya Kapadnis", "fingerprint": gate.fingerprint(p),
         "decided_at": gate.iso(T0 + timedelta(minutes=30)), "items": {gate.item_key(i): "keep" for i in p["items"]}}
    d.update(over)
    return d


def rc(p, at=T0 + timedelta(minutes=40), change=None, gone=None, mode="live"):
    items = {gate.item_key(i): {"status": "listed", "content_sha256": i["content_sha256"]} for i in p["items"]}
    if change:
        items[change]["content_sha256"] = "c" * 64
    if gone:
        items[gone] = {"status": "not listed", "content_sha256": None}
    return {"proposal_fingerprint": gate.fingerprint(p), "checked_at": gate.iso(at), "mode": mode, "items": items}


NOW = T0 + timedelta(minutes=45)


class Fingerprint(unittest.TestCase):
    def test_key_order_does_not_matter(self):
        p = make()
        q = json.loads(json.dumps(p))
        q = dict(reversed(list(q.items())))
        self.assertEqual(gate.fingerprint(p), gate.fingerprint(q))

    def test_text_change_changes_fingerprint(self):
        """Wrong version 1: a fingerprint over ids only would not see this."""
        p = make()
        q = json.loads(json.dumps(p))
        q["items"][0]["content_sha256"] = "c" * 64
        self.assertNotEqual(gate.fingerprint(p), gate.fingerprint(q))

    def test_added_field_changes_fingerprint(self):
        p = make()
        q = dict(p, environment="production")
        self.assertNotEqual(gate.fingerprint(p), gate.fingerprint(q))


class Predicate(unittest.TestCase):
    def test_happy_path_approves(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p), NOW)["outcome"], "approve")

    def test_changed_posting_refuses_and_names_it(self):
        """The controlled-failure shape (APPROVAL.md §8), on a fixture."""
        p = make()
        k = gate.item_key(p["items"][1])
        res = gate.check(p, decide(p), rc(p, change=k), NOW)
        self.assertEqual(res["outcome"], "refuse")
        self.assertEqual([c["key"] for c in res["changed"]], [k])
        self.assertIn("text changed", res["reasons"][-1])

    def test_dead_item_refuses(self):
        p = make()
        k = gate.item_key(p["items"][0])
        res = gate.check(p, decide(p), rc(p, gone=k), NOW)
        self.assertEqual(res["outcome"], "refuse")
        self.assertIn("not live", res["reasons"][-1])

    def test_decision_must_be_exact_string(self):
        """Wrong version 2: truthiness. 'yes', True, 'no' must not approve."""
        p = make()
        for v in ("yes", True, "no", "Approve", 1):
            self.assertEqual(gate.check(p, decide(p, decision=v), rc(p), NOW)["outcome"], "refuse", v)

    def test_only_riya_approves(self):
        p = make()
        for who in ("", "claude", "riya kapadnis", "Riya Kapadnis ", None):
            self.assertEqual(gate.check(p, decide(p, approver=who), rc(p), NOW)["outcome"], "refuse", who)

    def test_silence_is_not_approval(self):
        p = make()
        self.assertEqual(gate.check(p, None, rc(p), NOW)["outcome"], "refuse")
        self.assertEqual(gate.check(p, {}, rc(p), NOW)["outcome"], "refuse")

    def test_refuse_and_defer_are_outcomes(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p, decision="refuse"), rc(p), NOW)["outcome"], "refuse")
        self.assertEqual(gate.check(p, decide(p, decision="defer"), rc(p), NOW)["outcome"], "defer")

    def test_expiry_boundary(self):
        """Wrong version 3: at exactly expires_at it is expired; one second before it is not."""
        p = make()
        exp = gate.parse_time(p["expires_at"])
        late = rc(p, at=exp - timedelta(seconds=2))
        self.assertEqual(gate.check(p, decide(p), late, exp - timedelta(seconds=1))["outcome"], "approve")
        self.assertEqual(gate.check(p, decide(p), late, exp)["outcome"], "refuse")

    def test_naive_time_is_refused(self):
        with self.assertRaises(gate.GateError):
            gate.iso(datetime(2026, 12, 12, 15, 0, 0))
        p = make()
        self.assertEqual(gate.check(p, decide(p, decided_at="2026-12-12T15:30:00"), rc(p), NOW)["outcome"], "refuse")

    def test_revoked_refuses(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p), NOW, revoked=["d-1"])["outcome"], "refuse")

    def test_old_recheck_refuses(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p, at=T0 - timedelta(minutes=1)), NOW)["outcome"], "refuse")
        self.assertEqual(gate.check(p, decide(p), {}, NOW)["outcome"], "refuse")

    def test_missing_item_verdict_refuses(self):
        p = make()
        d = decide(p)
        d["items"][gate.item_key(p["items"][0])] = None
        self.assertEqual(gate.check(p, d, rc(p), NOW)["outcome"], "refuse")


class RecheckV11(unittest.TestCase):
    """Review finding #1 (FINDINGS F9): the caller must not be able to pick an old, saved, or pre-decision re-check."""

    def test_saved_recheck_refused_for_real_run(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p, mode="saved bodies: x"), NOW)["outcome"], "refuse")

    def test_recheck_before_decision_refused(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p, at=T0 + timedelta(minutes=20)), NOW)["outcome"], "refuse")

    def test_stale_recheck_refused(self):
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p), T0 + timedelta(minutes=51))["outcome"], "refuse")
        self.assertEqual(gate.check(p, decide(p), rc(p), T0 + timedelta(minutes=50))["outcome"], "approve")

    def test_this_runs_real_write_shape_still_allowed_under_v11(self):
        """The real 22:18:47 write used a live re-check 3 min 51 s old taken after the decision: v1.1 still allows it.
        The 22:15:08 SEEDED re-check is not live: v1.1 refuses a real run against it."""
        p = make()
        self.assertEqual(gate.check(p, decide(p), rc(p, at=T0 + timedelta(minutes=41)), T0 + timedelta(minutes=44, seconds=51))["outcome"], "approve")


class Budget(unittest.TestCase):
    def test_queue_over_budget_defers_rest(self):
        p = make(n=10, extra=5)
        self.assertEqual(len(p["items"]), 10)
        self.assertEqual(len(p["deferred"]), 5)
        scores = [i["score"] for i in p["items"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_deferred_item_cannot_be_kept(self):
        """Wrong version 5: a 'keep' for an item beyond the budget must not ride along."""
        p = make(n=10, extra=2)
        d = decide(p)
        d["items"][gate.item_key(p["deferred"][0])] = "keep"
        self.assertEqual(gate.check(p, d, rc(p), NOW)["outcome"], "refuse")

    def test_over_budget_review_refuses(self):
        p = make(n=10)
        p["items"].append(item(99))
        d = decide(p)
        self.assertEqual(gate.check(p, d, rc(p), NOW)["outcome"], "refuse")


class SingleUse(unittest.TestCase):
    def test_second_use_refused(self):
        p = make()
        with tempfile.TemporaryDirectory() as tmp:
            first = gate.apply_decision(p, decide(p), rc(p), NOW, tmp)
            second = gate.apply_decision(p, decide(p), rc(p), NOW, tmp)
            self.assertEqual(first["outcome"], "approve")
            self.assertEqual(second["outcome"], "refuse")
            out = json.loads((Path(tmp) / first["written"]).read_text())
            self.assertEqual(len(out["apply_later"]), 3)

    def test_concurrent_use_only_one_wins(self):
        """Wrong version 4: check-then-mark in two steps lets two writers pass. O_EXCL makes it one step."""
        p = make()
        with tempfile.TemporaryDirectory() as tmp:
            results, barrier = [], threading.Barrier(8)

            def go():
                barrier.wait()
                results.append(gate.apply_decision(p, decide(p), rc(p), NOW, tmp)["outcome"])
            ts = [threading.Thread(target=go) for _ in range(8)]
            [t.start() for t in ts]
            [t.join() for t in ts]
            self.assertEqual(results.count("approve"), 1)

    def test_only_keep_items_written(self):
        p = make()
        d = decide(p)
        keys = [gate.item_key(i) for i in p["items"]]
        d["items"].update({keys[0]: "drop", keys[1]: "escalate"})
        with tempfile.TemporaryDirectory() as tmp:
            res = gate.apply_decision(p, d, rc(p), NOW, tmp)
            out = json.loads((Path(tmp) / res["written"]).read_text())
            self.assertEqual([gate.item_key(i) for i in out["apply_later"]], [keys[2]])
            self.assertEqual([gate.item_key(i) for i in out["held_for_ogs"]], [keys[1]])

    def test_refusal_writes_nothing(self):
        p = make()
        with tempfile.TemporaryDirectory() as tmp:
            gate.apply_decision(p, decide(p), rc(p, change=gate.item_key(p["items"][0])), NOW, tmp)
            self.assertFalse((Path(tmp) / "approved").exists())
            self.assertEqual(list((Path(tmp) / "used").iterdir()), [])


class Authorization(unittest.TestCase):
    @unittest.expectedFailure
    def test_contradictory_escalates(self):
        """KNOWN GAP, found 2026-12-11 by this test before the eval ran: JS4's no-sponsorship phrases miss
        'without the need for visa sponsorship'. Left unfixed on purpose so the eval measures the unchanged agent;
        any fix is a logged amendment after the eval (see FINDINGS.md)."""
        t = ("Visa sponsorship is available for this role. Applicants must be authorized to work in the United "
             "States without the need for visa sponsorship.")
        self.assertEqual(agent.authorization(t)[0], "contradictory")

    def test_plain_no(self):
        self.assertEqual(agent.authorization("We do not offer visa sponsorship.")[0], "no_sponsorship")

    def test_business_sponsorship_is_not_visa(self):
        self.assertNotEqual(agent.authorization("Build executive sponsorship with CIOs.")[0], "no_sponsorship")


if __name__ == "__main__":
    unittest.main()
