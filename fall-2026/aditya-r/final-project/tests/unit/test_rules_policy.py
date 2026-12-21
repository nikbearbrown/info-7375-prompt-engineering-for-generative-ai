"""Deterministic rules, routing, sentence spans and the action policy (Claude, Opus 5.5, 2026-12-18).

Sentences here are written for these tests (not training, development or held-out rows). They pin
the rules' documented behaviour, including what they deliberately do not do.
"""

import unittest

from daythread import api, policy
from daythread.rules import evaluate, route, split_sentences


def fired(text):
    return {name for name, hit in evaluate(text)[0].items() if hit}


class Rules(unittest.TestCase):
    def test_clear_self_reports_fire_no_rule(self):
        for text in ("I fell on the landing on Tuesday night.",
                     "I forgot to take my tablets this morning.",
                     "I didn't take my heart pills yesterday.",          # negated action IS the concern
                     "I didn't eat anything at lunch today.",
                     "I'm not hurt, but I fell over in the porch yesterday.",   # unrelated denial
                     "I got so muddled at the shops that I couldn't find the way out."):
            with self.subTest(text=text):
                self.assertEqual(fired(text), set())

    def test_each_suppression_rule(self):
        cases = {"negation": "I haven't fallen once this week.",
                 "other_person": "My brother fell off a ladder on Sunday.",
                 "other_sense": "I fell behind with my letters yesterday.",
                 "remote_history": "I fell down the stairs years ago.",
                 "hypothetical": "If I ever fell, I would press my pendant.",
                 "near_miss": "I almost tripped on the rug but caught myself in time."}
        for rule, text in cases.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, fired(text))

    def test_recent_time_overrides_remote_history(self):
        self.assertNotIn("remote_history", fired("I fell years ago and again last night."))

    def test_reasons_follow_fixed_rule_order(self):
        results, reasons = evaluate("My sister didn't fall.")
        self.assertEqual(list(results), ["negation", "other_person", "other_sense", "remote_history",
                                         "hypothetical", "near_miss"])
        self.assertTrue(all(r.split(":")[0] in results for r in reasons))

    def test_routing(self):
        self.assertEqual(route("I fell on the landing."), "fall")
        self.assertEqual(route("It slipped my mind to take my tablets."), "medication")
        self.assertEqual(route("I watered the plants."), None)

    def test_sentence_spans_are_exact(self):
        text = "Dr. Lee rang.  I fell!  Then I sat"
        spans = split_sentences(text)
        self.assertEqual([s for _, _, s in spans], ["Dr. Lee rang.", "I fell!", "Then I sat"])
        for a, b, s in spans:
            self.assertEqual(text[a:b], s)


class Policy(unittest.TestCase):
    def test_constants_match_the_interface(self):
        self.assertEqual(policy.ALLOWED_TARGETS, api.ALLOWED_TARGETS)
        self.assertEqual(policy.ALLOWED_ACTION_TYPES, api.ALLOWED_ACTION_TYPES)
        self.assertEqual(policy.PAYLOAD_KEYS, api.PAYLOAD_KEYS)

    def test_message_rules(self):
        self.assertIsNone(policy.message_problem("Follow up on 2026-11-02 about room 12."))
        for bad in ("call 07700 900123", "x@y", "see www.a.b", "Tel:1", "", " ", "a\nb", "x" * 281):
            with self.subTest(bad=bad):
                self.assertIsNotNone(policy.message_problem(bad))


if __name__ == "__main__":
    unittest.main()
