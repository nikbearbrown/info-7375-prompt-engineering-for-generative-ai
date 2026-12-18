"""MCP feasibility probe: a one-tool MCP server over stdio.

The tool returns a random token that exists only in this server's environment, so if Claude's answer
contains it, Claude really called the tool. Started by scripts/probe_mcp.py, not by hand."""
import os

from mcp.server.mcpserver import MCPServer

server = MCPServer("citeline")


@server.tool()
def get_probe_token() -> str:
    """Return the probe token. Call this when asked for the probe token."""
    return os.environ.get("PROBE_TOKEN", "NO_TOKEN_SET")


if __name__ == "__main__":
    server.run("stdio")
