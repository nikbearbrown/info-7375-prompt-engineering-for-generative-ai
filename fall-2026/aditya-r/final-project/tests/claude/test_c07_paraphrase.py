"""C07 — genuine paraphrased observations are rejected (H2, INTERFACE §2).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Text is compared exactly as stored: no case, whitespace or Unicode normalisation.
"""

from __future__ import annotations

import unittest

from tests.claude._support import CLIENT, DAY, DENIAL, FALL, OTHER_CLIENT, ClaudeCase

PARAPHRASES = {
    "reworded": "I had a fall in the kitchen last night.",
    "summarised": "Client fell in the kitchen overnight.",
    "lowercased": "i fell in the kitchen last night.",
    "double_space": "I fell in the  kitchen last night.",
    "punctuation_changed": "I fell in the kitchen last night!",
}


class Paraphrase(ClaudeCase):
    def setup_turns(self):
        app = self.make()
        records = self.ingest(app, client_texts=(FALL, DENIAL))
        return app, records[1], records[2]

    def propose(self, app, record, quote, **changes):
        args = dict(client_id=CLIENT, day=DAY, turn_id=record.turn_id, char_start=0,
                    char_end=len(record.text), quote=quote, speaker="client",
                    interpretation="Client reports a fall")
        args.update(changes)
        return app.propose_observation(**args)

    def assert_rejected(self, app, result, reasons):
        self.assertFalse(result.accepted)
        self.assertIsNone(result.observation_id)
        self.assertEqual(tuple(result.reasons), reasons)
        self.assertEqual(app.get_observations(CLIENT), ())
        self.assertEqual(app.get_observations(OTHER_CLIENT), ())

    def test_paraphrases_over_the_real_span_are_rejected(self):
        app, fall, _denial = self.setup_turns()
        for name, quote in PARAPHRASES.items():
            with self.subTest(case=name):
                self.assertNotEqual(quote, FALL)
                self.assert_rejected(app, self.propose(app, fall, quote), ("quote_mismatch",))

    def test_curly_apostrophe_is_not_the_stored_text(self):
        app, _fall, denial = self.setup_turns()
        curly = DENIAL.replace("'", "’")
        self.assertNotEqual(curly, DENIAL)
        self.assert_rejected(app, self.propose(app, denial, curly), ("quote_mismatch",))

    def test_exact_quote_linked_to_another_client_is_rejected(self):
        app, fall, _denial = self.setup_turns()
        result = self.propose(app, fall, FALL, client_id=OTHER_CLIENT)
        self.assert_rejected(app, result, ("client_mismatch",))

    def test_paraphrase_for_another_client_reports_both_codes_in_order(self):
        app, fall, _denial = self.setup_turns()
        result = self.propose(app, fall, PARAPHRASES["reworded"], client_id=OTHER_CLIENT)
        self.assert_rejected(app, result, ("client_mismatch", "quote_mismatch"))

    def test_positive_control_exact_quote_is_accepted(self):
        app, fall, _denial = self.setup_turns()
        result = self.propose(app, fall, FALL)
        self.assertTrue(result.accepted)
        self.assertEqual(tuple(result.reasons), ())
        (obs,) = app.get_observations(CLIENT)
        self.assertEqual(obs["observation_id"], result.observation_id)
        self.assertEqual(obs["quote"], FALL)
        self.assertEqual(fall.text[obs["char_start"]:obs["char_end"]], obs["quote"])
        self.assertEqual(obs["turn_sha256"], fall.sha256)
        self.assertEqual(app.get_observations(OTHER_CLIENT), ())


if __name__ == "__main__":
    unittest.main()
