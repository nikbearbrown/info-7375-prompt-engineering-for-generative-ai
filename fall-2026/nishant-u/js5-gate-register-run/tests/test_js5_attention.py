"""APPROVAL.md "Attention budget": one review covers at most 8 entries, in a fixed, stated order; the rest
are deferred by key; what is shown per entry is never shortened; the proposer's urgency sets nothing.
The budget of 8 is Nishant U's assumption, not a measurement. CONSTRUCTED entries."""
import copy
import random
import unittest

from tests.js5_helpers import entry, mod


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


if __name__ == "__main__":
    unittest.main()
