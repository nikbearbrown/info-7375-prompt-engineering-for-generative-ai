"""MCP server for Seeded Faults (CONTRACT.md > MCP server). Run: python -m sf.mcp_server

stdio transport. Exposes exactly four dev-only tools from sf.mcp_tools; there is no approve,
export, revise or held-out tool, so an MCP client can draft and score suites but never ship one.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp.server import MCPServer

from sf import mcp_tools as T


def build_server(root) -> MCPServer:
    root = Path(root).resolve()
    srv = MCPServer("seeded-faults", instructions=(
        "Seeded Faults: score data-test suites against known faults planted in NYC taxi data. "
        "Dev data only. You can list faults, score a suite, explain a fault and propose a suite; "
        "only a person can approve or export, at the command line."))

    @srv.tool(description="List the dev faults planted in the dev slice (held-out faults are never shown).")
    def list_faults() -> dict:
        return T.list_faults(root)

    @srv.tool(description="Score a test suite (JSON text: a list of specs or {\"tests\": [...]}) on the dev slice: "
                          "clean failing rows per test, dev faults caught, noisy tests. Dev only.")
    def score_suite(suite_json: str) -> dict:
        return T.score_suite(root, suite_json)

    @srv.tool(description="Show one clean row, the same row after a dev fault, and whether that fault is detectable.")
    def explain_fault(fault_id: str) -> dict:
        return T.explain_fault(root, fault_id)

    @srv.tool(description="Run the heuristic loop on dev data into out/mcp-<run_name> and build a proposal. "
                          "It returns the command a person must run to approve; this tool cannot approve.")
    def propose_suite(run_name: str) -> dict:
        return T.propose_suite(root, run_name)

    return srv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.mcp_server")
    ap.add_argument("--root", default=".", help="the final-project folder (default: current folder)")
    a = ap.parse_args(argv)
    build_server(a.root).run("stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
