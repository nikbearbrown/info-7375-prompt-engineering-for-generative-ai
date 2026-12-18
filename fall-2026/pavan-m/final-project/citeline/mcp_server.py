"""The v2 MCP server: three read-only tools for ONE incident, over stdio (CONTRACT_V2 sections 2-3).

Started by Claude Code from the config that model_v2.write_mcp_config writes; never by Claude's choice.
Environment: CITELINE_INCIDENT, CITELINE_INCIDENTS_DIR, CITELINE_SEEN_FILE, CITELINE_RESULTS_ROOT."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from citeline.policy import safe_write                    # noqa: E402
from citeline.tools_v2 import LogTools, ToolError          # noqa: E402


def _fail(msg):
    print(f"citeline mcp server refused to start: {msg}", file=sys.stderr)
    sys.exit(2)


def build():
    env = os.environ
    root = Path(env.get("CITELINE_RESULTS_ROOT", "")).resolve()
    seen_file = Path(env.get("CITELINE_SEEN_FILE", "")).resolve()
    if not env.get("CITELINE_RESULTS_ROOT") or root not in seen_file.parents:
        _fail("the seen file must be inside the results folder")
    try:
        tools = LogTools(env.get("CITELINE_INCIDENTS_DIR", ""), env.get("CITELINE_INCIDENT", ""))
    except ToolError as e:
        _fail(f"incident: {e}")

    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError as RefusedToClaude
    server = MCPServer("citeline")

    def record():
        safe_write(seen_file, tools.seen_record() + "\n", root)

    def guarded(fn, *args):
        """Run one tool call; a policy refusal goes back to Claude as a readable error. Seen is recorded every time."""
        try:
            return fn(*args)
        except ToolError as e:
            raise RefusedToClaude(str(e)) from e
        finally:
            record()

    @server.tool()
    def incident_info() -> dict:
        """How many lines the incident log has and which services appear in it. Returns no log text."""
        return guarded(tools.incident_info)

    @server.tool()
    def read_lines(start: int, end: int) -> list:
        """Return log lines start..end (1-based, inclusive) with their line numbers. At most 40 lines per call."""
        return guarded(tools.read_lines, start, end)

    @server.tool()
    def grep_log(pattern: str) -> dict:
        """Return up to 20 log lines matching a regular expression, with their line numbers."""
        return guarded(tools.grep_log, pattern)

    record()
    return server


if __name__ == "__main__":
    build().run("stdio")
