"""APPROVAL.md attention budget: one review covers at most 8 entries, in a fixed, stated order; the rest
are deferred by key; what is shown per entry is never shortened; the proposer's urgency sets nothing.
The budget of 8 is Nishant U's assumption, not a measurement. CONSTRUCTED entries.

Amendment 2026-12-12 (Nishant U, after the gate was built, before any approval): the order is
round-robin across boards (faire, instacart, poshmark), then by key within each board; and an approval
covers only the reviewed batch of at most 8 entries, built by attention.batch(proposal, budget=8)."""
import copy
import random
import unittest

from tests.js5_helpers import BEFORE_EXPIRY, changed, decision, entry, gate, mod, proposal, tmp


def entries(n=24):
    es = [entry(i) for i in range(1, n + 1)]
    es[min(5, n - 1)]["claims"].append({"claim": "note", "value": "x" * 5000, "verdict": "verified",
                            "evidence": {"kind": "quote", "field": "content", "quote": "y" * 5000}})
    return es


def q(es, **kw):
    return mod("attention").queue(es, **kw)


class AttentionBudget(unittest.TestCase):
    def test_24_entries_show_8_and_defer_16(self):
        r = q(entries())
        self.assertEqual(len(r["shown"]), 8)
        self.assertEqual(len(r["deferred"]), 16)

    def test_shown_and_deferred_partition_the_queue(self):
        es = entries()
        r = q(es)
        shown = {e["key"] for e in r["shown"]}
        self.assertEqual(shown & set(r["deferred"]), set())
        self.assertEqual(shown | set(r["deferred"]), {e["key"] for e in es})

    def test_deferred_are_listed_by_key(self):
        r = q(entries())
        self.assertEqual(r["deferred"], sorted(r["deferred"]))

    def test_the_order_is_stated(self):
        r = q(entries())
        self.assertIsInstance(r["order"], str)
        self.assertTrue(r["order"].strip())

    def test_the_order_is_fixed_whatever_the_arrival_order(self):
        es = entries()
        first = q(copy.deepcopy(es))
        for seed in range(5):
            shuffled = copy.deepcopy(es)
            random.Random(seed).shuffle(shuffled)
            with self.subTest(seed=seed):
                again = q(shuffled)
                self.assertEqual([e["key"] for e in again["shown"]], [e["key"] for e in first["shown"]])
                self.assertEqual(again["deferred"], first["deferred"])

    def test_the_proposers_urgency_does_not_set_the_order(self):
        es = entries()
        base = q(copy.deepcopy(es))
        late = base["deferred"][-1]
        urgent = copy.deepcopy(es)
        for e in urgent:
            if e["key"] == late:
                e["urgency"] = "URGENT: review first"
                e["priority"] = 0
        r = q(urgent)
        self.assertIn(late, r["deferred"])
        self.assertEqual([e["key"] for e in r["shown"]], [e["key"] for e in base["shown"]])

    def test_shown_entries_are_never_shortened(self):
        es = entries(8)
        r = q(copy.deepcopy(es))
        by_key = {e["key"]: e for e in es}
        for e in r["shown"]:
            with self.subTest(key=e["key"]):
                self.assertEqual(e, by_key[e["key"]])

    def test_a_queue_within_budget_is_shown_whole(self):
        r = q(entries(5))
        self.assertEqual(len(r["shown"]), 5)
        self.assertEqual(r["deferred"], [])

    def test_the_default_budget_is_8(self):
        self.assertEqual(len(q(entries(9))["shown"]), 8)


def board_entries(faire, instacart, poshmark):
    """CONSTRUCTED entries on three boards; keys sort within each board by their number."""
    out = []
    for board, n in (("greenhouse:faire", faire), ("greenhouse:instacart", instacart), ("ashby:poshmark", poshmark)):
        for i in range(1, n + 1):
            e = entry(i)
            e["key"] = f"{board}:{900 + i}"
            out.append(e)
    return out


class RoundRobinOrder(unittest.TestCase):
    def test_the_order_cycles_faire_instacart_poshmark_then_by_key(self):
        es = board_entries(4, 4, 1)
        random.Random(7).shuffle(es)
        shown = [e["key"] for e in q(es)["shown"]]
        self.assertEqual(shown, [
            "greenhouse:faire:901", "greenhouse:instacart:901", "ashby:poshmark:901",
            "greenhouse:faire:902", "greenhouse:instacart:902",
            "greenhouse:faire:903", "greenhouse:instacart:903",
            "greenhouse:faire:904",
        ])

    def test_no_board_is_starved(self):
        r = q(board_entries(17, 6, 1))     # the real shortlist's shape: 17 faire, 6 instacart, 1 poshmark
        boards = {e["key"].rsplit(":", 1)[0] for e in r["shown"]}
        self.assertEqual(boards, {"greenhouse:faire", "greenhouse:instacart", "ashby:poshmark"})
        self.assertEqual(len(r["deferred"]), 16)
        self.assertEqual(r["deferred"], sorted(r["deferred"]))

    def test_the_stated_order_says_round_robin(self):
        self.assertIn("round-robin", q(board_entries(2, 2, 1))["order"])


class ApprovalCoversTheBatch(unittest.TestCase):
    def setUp(self):
        self.p = proposal(3)
        self.p["entries"] = board_entries(9, 3, 1)          # 13 entries: 8 in the batch, 5 deferred
        self.b = mod("attention").batch(self.p)
        self.batch_keys = [e["key"] for e in self.b["entries"]]
        self.deferred = [e["key"] for e in self.p["entries"] if e["key"] not in self.batch_keys]

    def test_the_batch_is_the_shown_entries_in_review_order(self):
        self.assertEqual(self.batch_keys, [e["key"] for e in q(self.p["entries"])["shown"]])
        self.assertEqual(len(self.deferred), 5)

    def test_the_batch_keeps_run_scope_and_times(self):
        for field in ("run_id", "scope", "created_at", "expires_at"):
            with self.subTest(field=field):
                self.assertEqual(self.b[field], self.p[field])

    def test_a_change_to_a_deferred_entry_does_not_touch_the_batch(self):
        k = self.deferred[0]
        p2 = changed(self.p, lambda x: [e.update(status="gone") for e in x["entries"] if e["key"] == k])
        self.assertEqual(gate().fingerprint(mod("attention").batch(p2)), gate().fingerprint(self.b))

    def test_a_change_to_a_batch_entry_changes_the_batch(self):
        k = self.batch_keys[-1]
        p2 = changed(self.p, lambda x: [e.update(last_seen="2099-01-02T00:00:00+00:00") for e in x["entries"] if e["key"] == k])
        self.assertNotEqual(gate().fingerprint(mod("attention").batch(p2)), gate().fingerprint(self.b))

    def test_the_approved_file_lists_only_the_batch(self):
        root = tmp(self)
        path = gate().write_approved(root, self.b, decision(self.b), BEFORE_EXPIRY)
        text = path.read_text(encoding="utf-8")
        for k in self.batch_keys:
            self.assertIn(k, text)
        for k in self.deferred:
            self.assertNotIn(k, text)

    def test_a_yes_to_the_batch_is_not_a_yes_to_the_whole_proposal(self):
        root = tmp(self)
        with self.assertRaises(gate().GateRefused) as cm:
            gate().write_approved(root, self.p, decision(self.b), BEFORE_EXPIRY)
        self.assertIn("fingerprint", cm.exception.reasons)


if __name__ == "__main__":
    unittest.main()
