"""P7, liveness at the moment of adding (APPROVAL.md section 3). The network is a FAKE: no request leaves the machine."""
import unittest

import helpers as H
import approve as AP
import fingerprint as FP
import gate as G
import json

BATCH1 = [f"anthropic:{100 + i}" for i in range(8)] + ["openai:o0", "openai:o1"]


class P7(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root()
        fp = FP.proposal_fingerprint(json.loads((self.root / "proposals" / "prop-r.json").read_text()))
        AP.record_decisions("prop-r", H.APPROVER, fp[:12], {k: "approve" for k in BATCH1}, self.root, now=H.at(1))

    def tearDown(self):
        self.tmp.cleanup()

    def run_apply(self, net):
        return G.apply("prop-r", net.get, self.root, now=H.at(2), sleep=net.sleep)

    def test_listed_items_are_added(self):
        s = self.run_apply(H.FakeNet(range(100, 108), ["o0", "o1", "o2", "o3"]))
        self.assertTrue(all(s["states"][k][0] == "added" for k in BATCH1))

    def test_an_anthropic_404_is_confirmed_removed_and_refused(self):
        net = H.FakeNet([i for i in range(100, 108) if i != 103], ["o0", "o1", "o2", "o3"],
                        lookups={"103": {"status": 404, "body": b"{}"}})
        s = self.run_apply(net)
        self.assertEqual(s["states"]["anthropic:103"][0], "refused")
        self.assertIn("404", s["states"]["anthropic:103"][1])

    def test_an_anthropic_item_missing_from_the_listing_but_answering_200_is_live(self):
        net = H.FakeNet([i for i in range(100, 108) if i != 104], ["o0", "o1", "o2", "o3"],
                        lookups={"104": {"status": 200, "body": b"{}"}})
        self.assertEqual(self.run_apply(net)["states"]["anthropic:104"][0], "added")

    def test_a_timeout_is_retried_once_then_deferred_never_reported_removed(self):
        t = {"status": None, "error": "timeout"}
        net = H.FakeNet(range(100, 108), ["o0", "o1"], listing_status={"openai": [t, t]})
        s = self.run_apply(net)
        self.assertEqual(net.slept, [G.RETRY_WAIT])
        for k in ("openai:o0", "openai:o1"):
            self.assertEqual(s["states"][k][0], "deferred")
            self.assertIn("liveness unknown", s["states"][k][1])
            self.assertNotIn("removed", s["states"][k][1])

    def test_a_429_is_not_retried_and_defers(self):
        net = H.FakeNet(range(100, 108), ["o0", "o1"], listing_status={"openai": [{"status": 429, "body": b""}]})
        s = self.run_apply(net)
        self.assertEqual(sum(1 for u in net.calls if "ashbyhq" in u), 1)
        self.assertEqual(s["states"]["openai:o0"][0], "deferred")

    def test_an_openai_item_missing_from_its_listing_is_deferred_not_removed(self):
        s = self.run_apply(H.FakeNet(range(100, 108), ["o1", "o2", "o3"]))
        self.assertEqual(s["states"]["openai:o0"][0], "deferred")
        self.assertIn("no lookup endpoint", s["states"]["openai:o0"][1])

    def test_a_suspicious_drop_makes_the_listing_inconclusive(self):
        net = H.FakeNet([100], ["o0", "o1", "o2", "o3"],
                        lookups={str(i): {"status": None, "error": "timeout"} for i in range(100, 108)})
        s = self.run_apply(net)
        self.assertTrue(all(s["states"][f"anthropic:{i}"][0] == "deferred" for i in range(100, 108)))

    def test_never_more_than_fourteen_requests(self):
        net = H.FakeNet([], ["o0", "o1"], lookups={str(i): {"status": 200, "body": b"{}"} for i in range(100, 108)},
                        listing_status={"anthropic": [{"status": None, "error": "timeout"}, {"status": None, "error": "timeout"}]})
        s = self.run_apply(net)
        self.assertLessEqual(len(net.calls), G.REQUEST_BUDGET)
        self.assertLessEqual(sum(1 for u in net.calls if "/jobs/" in u and "?" not in u), G.LOOKUP_BUDGET)
        self.assertEqual(s["requests_used"], len(net.calls))


class Budget(unittest.TestCase):
    def test_lookups_stop_at_the_budget_and_the_rest_are_deferred(self):
        tmp, root, prop = H.make_root(n_anthropic=12, n_openai=0)
        try:
            items = prop["items"]
            net = H.FakeNet([], [], lookups={str(100 + i): {"status": 200, "body": b"{}"} for i in range(12)})
            out, used = G.check_liveness(items, prop, net.get, net.sleep)
            self.assertLessEqual(used, G.REQUEST_BUDGET)
            self.assertEqual(sum(1 for r, _ in out.values() if r == "live"), G.LOOKUP_BUDGET)
            self.assertTrue(all("budget" in d for r, d in out.values() if r == "inconclusive"))
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
