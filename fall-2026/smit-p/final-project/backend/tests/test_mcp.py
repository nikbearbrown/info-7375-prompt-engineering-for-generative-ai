"""MCP servers in mcp/: start each over stdio with the MCP client SDK, list its tools, call them. No network.

Each server is launched through tests/mcp_stubs.py, which swaps the network providers for SYNTHETIC data
(fixtures/boston-lax) and then runs the real server file. WAYPOINT_NET=0 and an empty cache make any
unstubbed network call fail. SERPAPI_KEY / TICKETMASTER_API_KEY are blanked so backend/.env keys are not used.
"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mcp import ClientSession, StdioServerParameters, stdio_client
from mcp.server.mcpserver.exceptions import ToolError

BACKEND = Path(__file__).resolve().parents[1]
MCP_DIR = BACKEND.parent / "mcp"
LAUNCHER = Path(__file__).with_name("mcp_stubs.py")
FORBIDDEN = ("book", "pay", "purchase", "send", "delete", "reserve", "cancel", "email")


class _Server:
    """async context manager: a ClientSession connected to one stubbed server over stdio."""

    def __init__(self, name, cache_dir, **env):
        self.params = StdioServerParameters(
            command=sys.executable, args=[str(LAUNCHER), str(MCP_DIR / name / "server.py")], cwd=str(BACKEND),
            env={"WAYPOINT_NET": "0", "WAYPOINT_CACHE": str(Path(cache_dir) / "cache.sqlite"),
                 "SERPAPI_KEY": "", "TICKETMASTER_API_KEY": "", **env})

    async def __aenter__(self):
        self._errlog = open(os.devnull, "w")
        self._cm = stdio_client(self.params, errlog=self._errlog)
        read, write = await self._cm.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()
        return self._session

    async def __aexit__(self, *exc):
        await self._session.__aexit__(*exc)
        await self._cm.__aexit__(*exc)
        self._errlog.close()


def payload(result):
    """The tool's dict result (structured content, else the JSON text)."""
    if result.structured_content is not None:
        sc = result.structured_content
        return sc.get("result", sc) if set(sc) == {"result"} else sc
    return json.loads(result.content[0].text)


class McpServers(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    async def _tools(self, s):
        tools = (await s.list_tools()).tools
        for t in tools:
            self.assertFalse(any(w in t.name for w in FORBIDDEN), t.name)
            self.assertTrue(t.annotations and t.annotations.read_only_hint, t.name)
        return {t.name for t in tools}

    async def test_places(self):
        async with _Server("places", self.tmp.name) as s:
            self.assertEqual(await self._tools(s), {"search_places", "get_place_hours", "search_guides"})
            r = await s.call_tool("search_places", {"city": "Los Angeles, CA", "date": "2027-03-08"})
            self.assertFalse(r.is_error, r.content)
            out = payload(r)
            self.assertGreater(out["count"], 0)
            p = out["places"][0]
            for k in ("page", "revid", "page_url", "retrieved_on"):
                self.assertIn(k, p["source"])
            self.assertIn(p["hours_on_date"]["status"], {"open", "closed", "unknown"})

            food = payload(await s.call_tool("search_places", {"city": "Los Angeles, CA", "kind": "eat"}))
            self.assertTrue(food["places"])
            self.assertTrue(all(x["kind"] == "eat" for x in food["places"]))

            h = await s.call_tool("get_place_hours", {"city": "Los Angeles, CA", "place_id": p["id"], "date": "2027-03-08"})
            self.assertFalse(h.is_error, h.content)
            hours = payload(h)
            self.assertEqual(hours["weekday"], "Monday")
            self.assertEqual(hours["hours"]["status"], "open")

            g = payload(await s.call_tool("search_guides", {"city": "Los Angeles", "query": "getting around metro"}))
            self.assertEqual(g["passages"][0]["heading"], "Get around")

            # errors are tool errors, never invented data
            bad = await s.call_tool("get_place_hours", {"city": "Los Angeles", "place_id": "p-nope", "date": "2027-03-08"})
            self.assertTrue(bad.is_error)
            self.assertIn("no place with id", bad.content[0].text)
            missing = await s.call_tool("search_places", {"city": "Atlantis"})
            self.assertTrue(missing.is_error)
            self.assertIn("not_found", missing.content[0].text)
            nope = await s.call_tool("book_hotel", {"city": "Los Angeles"})
            self.assertTrue(nope.is_error)

    async def test_transport(self):
        async with _Server("transport", self.tmp.name) as s:
            self.assertEqual(await self._tools(s), {"nearest_airports", "flight_fares", "drive_estimate"})
            a = payload(await s.call_tool("nearest_airports", {"city": "Boston, MA"}))
            self.assertEqual(a["airports"][0]["iata"], "BOS")

            # no SERPAPI_KEY -> the planner's "unavailable" shape, not a guessed fare
            f = await s.call_tool("flight_fares", {"origin": "Boston, MA", "destination": "Los Angeles, CA",
                                                   "depart": "2027-03-08", "return_date": "2027-03-11", "adults": 2})
            self.assertFalse(f.is_error, f.content)
            fares = payload(f)
            self.assertEqual(fares["price"]["status"], "unavailable")
            self.assertEqual(fares["error"]["error"], "no_key")
            self.assertNotIn("options", fares)

            d = payload(await s.call_tool("drive_estimate", {"origin": "Boston", "destination": "Los Angeles"}))
            self.assertEqual(d["distance_km"], 4800.0)

            bad = await s.call_tool("flight_fares", {"origin": "Boston", "destination": "Los Angeles",
                                                     "depart": "2027-03-11", "return_date": "2027-03-08"})
            self.assertTrue(bad.is_error)
            self.assertIn("before depart", bad.content[0].text)

    async def test_context(self):
        async with _Server("context", self.tmp.name, TICKETMASTER_API_KEY="stub-not-used") as s:
            self.assertEqual(await self._tools(s), {"weather", "events"})
            w = payload(await s.call_tool("weather", {"city": "Los Angeles, CA", "start": "2027-03-08", "end": "2027-03-11"}))
            self.assertEqual([x["date"] for x in w["days"]], ["2027-03-08", "2027-03-09", "2027-03-10", "2027-03-11"])

            e = payload(await s.call_tool("events", {"city": "Los Angeles, CA", "start": "2027-03-08", "end": "2027-03-11"}))
            by = {x["name"]: x for x in e["events"]}
            self.assertTrue(by["Rose Parade"]["notable"])  # named in the (synthetic) guide
            self.assertIn("Wikivoyage guide", by["Rose Parade"]["notable_reason"])
            self.assertFalse(by["Watercolor workshop"]["notable"])  # routine format

            long = await s.call_tool("weather", {"city": "Los Angeles", "start": "2027-03-01", "end": "2027-03-30"})
            self.assertTrue(long.is_error)


class PolicyInCode(unittest.TestCase):
    def test_guard_denies_tools_outside_policy(self):
        with mock.patch.dict(os.environ):  # importing a server loads backend/.env; keep it out of this process
            for name in ("places", "transport", "context"):
                spec = importlib.util.spec_from_file_location(f"wp_mcp_{name}", MCP_DIR / name / "server.py")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                ran = []
                with self.assertRaisesRegex(ToolError, "Denied by policy"):
                    mod.guarded("book_flight", lambda: ran.append(1))
                self.assertEqual(ran, [])


if __name__ == "__main__":
    unittest.main()
