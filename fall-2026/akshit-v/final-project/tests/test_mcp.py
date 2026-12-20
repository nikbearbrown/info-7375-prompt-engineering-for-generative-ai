"""TC-59, TC-60: the read-only MCP server. CONTRACT §6 says it is built after the evaluation, so these are skipped
until sponsorscout/mcp_server.py exists (or until an amendment cuts it)."""
import importlib.util
import unittest

HAS_MCP = importlib.util.find_spec("sponsorscout.mcp_server") is not None


@unittest.skipUnless(HAS_MCP, "MCP server is built after the evaluation (CONTRACT §6)")
class MCP(unittest.TestCase):
    def test_TC59_four_read_only_tools(self):
        self.fail("write when the MCP server is built")

    def test_TC60_traversal_and_unknown_tool_refused(self):
        self.fail("write when the MCP server is built")


if __name__ == "__main__":
    unittest.main()
