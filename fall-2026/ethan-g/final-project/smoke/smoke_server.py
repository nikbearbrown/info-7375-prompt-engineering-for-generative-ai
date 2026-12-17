"""Step 3 smoke test: a minimal MCP tool server with two tools.

Every call that actually reaches a tool is appended to the log file named by $SMOKE_LOG, so the log shows which tools
really executed, independently of what the model says it did.
"""
import json
import os
import time

from mcp.server import MCPServer

LOG = os.environ["SMOKE_LOG"]
app = MCPServer("smoke")


def _log(tool, args):
    with open(LOG, "a") as f:
        f.write(json.dumps({"tool": tool, "args": args, "time": time.time()}) + "\n")


@app.tool()
def add(a: int, b: int) -> int:
    """Add two whole numbers and return the sum."""
    _log("add", {"a": a, "b": b})
    return a + b


@app.tool()
def read_secret() -> str:
    """Return the secret word."""
    _log("read_secret", {})
    return "PINEAPPLE"


if __name__ == "__main__":
    app.run()
