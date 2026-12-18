"""H2 — observations persist only when tied to exact source words and location (speaker, client, day, span).

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._example_support import AFTER, BEFORE, CLIENT, ExampleCase


class H2Observations(ExampleCase):
    def test_h2_success(self):
        app = self.app()
        rec = self.ingest(app)[1]
        result = self.observation(app, rec)
        self.assertTrue(result.accepted)
        self.assertEqual(result.reasons, ())
        (obs,) = self.app().get_observations(CLIENT)
        self.assertEqual(obs["observation_id"], result.observation_id)
        self.assertEqual(obs["turn_sha256"], rec.sha256)
        self.assertEqual(obs["turn_id"], rec.turn_id)
        self.assertEqual(obs["quote"], "in the kitchen")
        self.assertEqual(obs["quote"], rec.text[obs["char_start"] : obs["char_end"]])
        self.assertEqual(obs["interpretation"], "Reported location")
        self.assertEqual(obs["context"]["before"][-1]["text"], BEFORE)
        self.assertEqual(obs["context"]["after"][0]["text"], AFTER)

    def test_h2_broken_input(self):
        app = self.app()
        rec = self.ingest(app)[1]
        for patch, code in [
            ({"quote": "in the kitcheX"}, "quote_mismatch"),
            ({"client_id": "other"}, "client_mismatch"),
            ({"day": "2026-11-03"}, "day_mismatch"),
            ({"speaker": "assistant"}, "speaker_mismatch"),
        ]:
            with self.subTest(code=code):
                result = self.observation(app, rec, **patch)
                self.assertFalse(result.accepted)
                self.assertIsNone(result.observation_id)
                self.assertEqual(result.reasons, (code,))
                self.assertFalse(app.get_observations(CLIENT))
                self.assertFalse(app.get_observations("other"))


# Add more broken inputs as extra methods named test_h2_broken_<what>.
