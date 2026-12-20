"""Regression coverage for the December 14 review. No external calls."""
import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from tests.test_backend import FakeClient, GOOD_DAYS, MON, resp, synthetic_data, tool_use
from waypoint import api, net, trips
from waypoint.budget import compute
from waypoint.claude_agent import Agent
from waypoint.gate import open_gate
from waypoint.hours import parse_for_date
from waypoint.money import parse_price
from waypoint.planner import lodging_fact
from waypoint.providers import perdiem


class Review(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, WAYPOINT_PASSWORD="", WAYPOINT_NET="0")
        env.start()
        self.addCleanup(env.stop)
        self.c = TestClient(api.app)
        self.addCleanup(self.c.close)
        self.edit = {"day": 2, "request": "make day 2 more relaxed"}

    def plan(self):
        pid = self.c.post("/api/plan", json={}).json()["plan_id"]
        return pid, "/api/plan/" + pid

    def test_exhausted_and_invalid_offline_proposals(self):
        pid, url = self.plan()
        bad = copy.deepcopy(api.PLANS[pid]["plan"])
        bad["days"][0]["blocks"] = []
        for status in ("budget_exhausted", "done"):
            with patch.object(api, "edit_plan", return_value={"status": status, "proposal": bad}):
                result = self.c.post(url + "/edit", json=self.edit).json()
                self.assertNotIn("gate_id", result)
                self.assertEqual(result["status"], status if status != "done" else "rejected_by_checks")
        g = open_gate({"plan_id": pid, "base_version": 1, "plan": bad, **self.edit})
        api.GATES[g["gate_id"]] = g
        with patch.object(api, "_log"):
            result = self.c.post("/api/gate/" + g["gate_id"] + "/decide",
                                 json={"by": "test", "decision": "approve", "seen_sha256": g["sha256"]}).json()
        self.assertEqual(result["decision"]["status"], "blocked_by_checks")
        self.assertEqual(result["plan"]["version"], 1)

    def test_owner_digest_and_retry(self):
        pid, url = self.plan()
        r = self.c.post(url + "/edit", json=self.edit).json()
        endpoint = "/api/gate/" + r["gate_id"] + "/decide"
        decision = {"decision": "approve", "by": "test", "seen_sha256": r["sha256"]}
        with TestClient(api.app) as other:
            self.assertEqual(other.get(url).status_code, 404)
            self.assertEqual(other.post(endpoint, json=decision).status_code, 404)
        with patch.object(api, "_log"):
            stale = self.c.post(endpoint, json={**decision, "seen_sha256": "wrong"}).json()
            self.assertEqual(stale["decision"]["status"], "stale_view")
            self.assertIn("budget_after", api.GATES[r["gate_id"]]["proposal"])
            self.assertEqual(self.c.post(endpoint, json=decision).json()["plan"]["version"], 2)
            self.assertEqual(self.c.post(endpoint, json=decision).status_code, 404)

    def test_live_session_and_draft(self):
        data = synthetic_data()
        data.update(origin=None, destination={"match": "Testville"})
        data["trip"]["budget"]["amount"] = 1
        with patch.object(trips, "gather", return_value=data), patch.object(trips.before_you_go, "build", return_value={}):
            r = self.c.post("/api/trips", json={"origin": "A", "destination": "B", "engine": "rules"}).json()
            self.assertEqual(r["runs"][0]["status"], "draft_with_errors")
            path = "/api/trips/" + r["trip_id"]
            with TestClient(api.app) as other:
                self.assertEqual(other.get(path).status_code, 404)
            edit = self.c.post(path + "/edit", json={**self.edit, "engine": "rules"}).json()
            endpoint = "/api/trips/gate/" + edit["gate_id"] + "/decide"
            decision = {"decision": "refuse", "by": "test", "seen_sha256": edit["sha256"]}
            with TestClient(api.app) as other:
                self.assertEqual(other.post(endpoint, json=decision).status_code, 404)
            with patch.object(trips, "_log"):
                self.assertEqual(self.c.post(endpoint, json=decision).json()["decision"]["status"], "refused")

    def test_invalid_inputs(self):
        for key, value in (("mpg", 0), ("mpg", -1), ("budget", -1), ("budget", 1e25),
                           ("gas_usd_per_gal", -1), ("travelers", 0), ("mpg", "NaN")):
            r = self.c.post("/api/trips", json={"origin": "A", "destination": "B", key: value})
            self.assertEqual(r.status_code, 422)

    def test_password(self):
        with patch.dict(os.environ, WAYPOINT_PASSWORD="sample"):
            self.assertEqual(self.c.post("/api/plan", json={}).status_code, 401)
            self.assertEqual(self.c.post("/api/plan", json={}, auth=("waypoint", "sample")).status_code, 200)

    def test_lodging_and_tokens(self):
        client = FakeClient([resp(tool_use(i, "submit_plan", {"days": GOOD_DAYS, "lodging_id": place}))
                             for i, place in enumerate(["p-m1", "p-h"])])
        a = Agent(synthetic_data(), client=client)
        self.assertEqual(a.plan()["status"], "done")
        self.assertEqual(a.trace[0]["errors"][0]["code"], "invalid_lodging")
        a.usage["output_tokens"] = 32000
        self.assertEqual(a.plan()["status"], "budget_exhausted")
        self.assertEqual(len(client.calls), 2)

    def test_uncertain_listings(self):
        for currency in ("CAD", "ARS", "MXN"):
            self.assertIsNone(parse_price("$25", currency))
        self.assertEqual(parse_price("US$25", "CAD")["currency"], "USD")
        self.assertIsNone(parse_price("Free for children; adults $25", "USD"))
        for hours in ("5-11", "6-2"):
            self.assertEqual(parse_for_date(hours, MON)["status"], "unknown")

    def test_search_policy_and_redirects(self):
        for url in ("https://serpapi.com/search", "http://api.open-meteo.com/"):
            with self.assertRaises(net.ToolError) as error:
                net.fetch_json(url, {"engine": "unlisted"})
            self.assertEqual(error.exception.kind, "not_allowed")
        with self.assertRaises(net.ToolError):
            net.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.org/")

    def test_quota_is_shared_and_atomic(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(net, "CACHE", Path(tmp)/"quota.db"), patch.dict(
                os.environ, WAYPOINT_SERPAPI_DAILY="2", WAYPOINT_SERPAPI_SESSION_DAILY="1"):
            token = net.current_owner.set("one")
            try:
                net.reserve_call("serpapi")
                with self.assertRaises(net.ToolError):
                    net.reserve_call("serpapi")
                net.current_owner.set("two")
                net.reserve_call("serpapi")
                net.current_owner.set("three")
                with self.assertRaises(net.ToolError):
                    net.reserve_call("serpapi")
            finally:
                net.current_owner.reset(token)

    def test_ceiling_and_city(self):
        with patch.object(perdiem, "fetch_json", side_effect=ValueError) as fetch:
            with self.assertRaises(ValueError):
                perdiem.us_rates("A/B", "MA", 2027, 3)
            self.assertIn("/A%2FB/", fetch.call_args.args[0])
        fact = lodging_fact({"perdiem": dict(lodging_per_night=180, area="A", source="GSA",
                                            url="example", retrieved_on="2026-12-15")}, None, 1)
        budget = compute({"facts": {"f": fact}, "lodging": {"nightly_fact": "f", "nights": 2}},
                         synthetic_data()["trip"])
        self.assertTrue(budget["incomplete"])
        self.assertEqual(budget["total"], 0)
        self.assertEqual(budget["all_lines"][0]["status"], "estimate")
