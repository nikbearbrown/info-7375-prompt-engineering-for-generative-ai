"""Gate v2 tests, from the independent audit (2026-12-13), findings Aditya judged genuine: 1, 3, 4, 6, 10.
Written before the v2 code."""
import datetime as dt
import unittest

import gate
from test_gate import T0, approval, item, proposal


class EscalationBinds(unittest.TestCase):  # finding 1
    def test_escalated_item_cannot_be_approved(self):
        p = proposal()
        p["items"][1]["checks"]["triage"] = "escalate"
        p["fingerprint"] = gate.fingerprint(p["scope"], p["items"])
        r = gate.verify(p, approval(p), now=T0, live_ids={i["id"] for i in p["items"]})
        self.assertNotIn("greenhouse/stripe:1", r["approved_items"])
        self.assertEqual(r["per_item"]["greenhouse/stripe:1"], "escalate")
        self.assertTrue(any("escalat" in x for x in r["notes"]))

    def test_all_escalated_means_nothing_approvable(self):
        p = proposal()
        for it in p["items"]:
            it["checks"]["triage"] = "escalate"
        p["fingerprint"] = gate.fingerprint(p["scope"], p["items"])
        r = gate.verify(p, approval(p), now=T0, live_ids={i["id"] for i in p["items"]})
        self.assertEqual(r["answer"], "refuse")
        self.assertEqual(r["approved_items"], [])


class MixedSponsorship(unittest.TestCase):  # finding 3
    def test_yes_then_but_not_for_every_role_is_unclear(self):
        t = ("We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every "
             "candidate. You will own billing.")
        self.assertEqual(gate.sponsorship(t)[0], "mixed")
        post = {"title": "Product Manager", "location_name": "NY", "us_office": True, "text": t}
        self.assertEqual(gate.triage(post, live=True)["answer"], "escalate")

    def test_plain_yes_and_plain_no_still_work(self):
        self.assertEqual(gate.sponsorship("We do sponsor visas for this role.")[0], "yes")
        self.assertEqual(gate.sponsorship("We aren't able to sponsor visas.")[0], "no")


class FailedBoardIsUnknownNotDead(unittest.TestCase):  # finding 4
    def test_missing_board_defers_instead_of_dead(self):
        p = proposal()
        r = gate.verify(p, approval(p), now=T0, live_ids=set(), failed_boards={"greenhouse/stripe"})
        self.assertEqual(r["answer"], "defer")
        self.assertEqual(r["dead"], [])
        self.assertTrue(any("not collected" in x for x in r["reasons"]))


class ApprovalTiming(unittest.TestCase):  # finding 6 (the part code can check)
    def test_approval_before_proposal_or_in_future_refused(self):
        p = proposal()
        for at in (T0 - dt.timedelta(minutes=1), T0 + dt.timedelta(hours=2)):
            with self.subTest(at=at):
                r = gate.verify(p, approval(p, at=at), now=T0 + dt.timedelta(hours=1), live_ids={i["id"] for i in p["items"]})
                self.assertEqual(r["answer"], "refuse")


class PauseEverywhere(unittest.TestCase):  # finding 10
    def test_record_checks_pause(self):
        import inspect
        self.assertIn("check_pause", inspect.getsource(gate.record))
        import controlled_failure_src
        self.assertIn("check_pause", controlled_failure_src.SOURCE)


if __name__ == "__main__":
    unittest.main()
