"""C01 — the client's own fall, a negated fall and a neighbour's fall in ONE check-in.

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Professor's acceptance check: the true fall surfaces with its context, the other two are not
attributed to the client, and the coordinator can inspect the evidence before deciding.
"""

from __future__ import annotations

import unittest

from daythread.api import Turn
from daythread.testing import ConstantChecker, load_trained_checker_or_skip
from tests.claude._support import (ACTION_TYPE, AUTO_INTERPRETATION, CLIENT, DAY, DENIAL,
                                   FALL, GREETING, NEIGHBOUR, TARGET, THANKS, ClaudeCase,
                                   turn_dict)

ASK_MORE = "Did anything else happen?"
ASK_NEIGHBOUR = "And how is your neighbour?"


class CombinedConversation(ClaudeCase):
    def run_combined(self, checker):
        app = self.make(checker)
        records = app.ingest_session(CLIENT, "s1", DAY, [
            Turn("assistant", GREETING), Turn("client", FALL),
            Turn("assistant", ASK_MORE), Turn("client", DENIAL),
            Turn("assistant", ASK_NEIGHBOUR), Turn("client", NEIGHBOUR),
            Turn("assistant", THANKS),
        ])
        return app, records, app.run_checks("s1")

    def assert_cases_separated(self, app, records, report):
        fall, denial, neighbour = records[1], records[3], records[5]
        self.assertEqual(report.status, "complete")
        self.assertEqual(tuple(report.reasons), ())
        rows = {row.turn_id: row for row in report.sentences}
        # every client sentence is reported, and only client sentences
        self.assertEqual(len(report.sentences), 3)
        self.assertEqual(set(rows), {fall.turn_id, denial.turn_id, neighbour.turn_id})
        for record in (fall, denial, neighbour):
            row = rows[record.turn_id]
            self.assertEqual(row.sentence, record.text)
            self.assertEqual((row.char_start, row.char_end), (0, len(record.text)))
        self.assertEqual(rows[fall.turn_id].final, "concern")
        for record in (denial, neighbour):
            self.assertEqual(rows[record.turn_id].final, "no_concern")
            self.assertTrue(rows[record.turn_id].rule_reasons)
        # exactly one review item and one pending proposal
        self.assertEqual(len(report.review_item_ids), 1)
        (rid,) = report.review_item_ids
        (proposal,) = app.list_proposals()
        self.assertEqual(proposal["review_item_id"], rid)
        self.assertEqual(proposal["status"], "pending")
        # the evidence is the client's own fall, with its exact words and context
        snap = app.review_snapshot(rid)
        evidence = snap.content["evidence"]
        self.assertEqual([e["turn_id"] for e in evidence], [fall.turn_id])
        (obs,) = evidence
        self.assertEqual(obs["quote"], FALL)
        self.assertEqual(FALL[obs["char_start"]:obs["char_end"]], obs["quote"])
        self.assertEqual((obs["client_id"], obs["day"], obs["speaker"]), (CLIENT, DAY, "client"))
        self.assertEqual(obs["turn_sha256"], fall.sha256)
        self.assertEqual(obs["interpretation"], AUTO_INTERPRETATION)
        self.assertEqual(obs["context"]["before"], [turn_dict(records[0])])
        self.assertEqual(obs["context"]["after"], [turn_dict(records[2]), turn_dict(records[3])])
        fall_checks = [c for c in snap.content["checks"] if c["turn_id"] == fall.turn_id]
        self.assertTrue(fall_checks)
        self.assertEqual(fall_checks[0]["final"], "concern")
        action = snap.content["proposed_action"]
        self.assertEqual((action["type"], action["target"]), (ACTION_TYPE, TARGET))
        self.assertEqual(action["payload"]["client_id"], CLIENT)
        self.assertEqual(action["payload"]["concern_type"], "fall")
        self.assertEqual(action["payload"]["observation_ids"], [obs["observation_id"]])
        # the only stored observation is the automatic one; nothing has executed
        self.assertEqual([o["observation_id"] for o in app.get_observations(CLIENT)],
                         [obs["observation_id"]])
        self.assertEqual(app.inspect_session("s1"), report)
        self.assertEqual(app.execute(proposal["proposal_id"]).reason, "no_decision")
        self.assertNoReceipts(app)
        return rows

    def test_rules_separate_cases_when_the_model_flags_everything(self):
        # Every sentence scores 0.95, so only the deterministic rules can suppress the
        # negated and the other-person fall. The model's own flags stay visible.
        app, records, report = self.run_combined(ConstantChecker(0.95))
        rows = self.assert_cases_separated(app, records, report)
        for row in rows.values():
            self.assertEqual(row.model_score, 0.95)
            self.assertIs(row.model_flag, True)

    def test_trained_checker_separates_cases(self):
        app, records, report = self.run_combined(load_trained_checker_or_skip(self))
        self.assert_cases_separated(app, records, report)


if __name__ == "__main__":
    unittest.main()
