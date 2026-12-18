"""CONTRACT_V2 sections 2-3: the real MCP server, spoken to over stdio by a real MCP client (mcp==2.3.0 field names)."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "citeline" / "mcp_server.py"


def env_for(tmp_path, incident="dev-02", seen=None):
    results = tmp_path / "results"
    results.mkdir(exist_ok=True)
    return {"CITELINE_INCIDENT": incident, "CITELINE_INCIDENTS_DIR": str(ROOT / "incidents"),
            "CITELINE_SEEN_FILE": str(seen or results / "seen.json"), "CITELINE_RESULTS_ROOT": str(results)}


async def session_calls(env, calls):
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env)
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            results = [await s.call_tool(name, args) for name, args in calls]
            return tools, results


def test_server_lists_exactly_three_tools_and_none_takes_a_path_or_incident(tmp_path):
    tools, _ = asyncio.run(session_calls(env_for(tmp_path), []))
    assert sorted(t.name for t in tools) == ["grep_log", "incident_info", "read_lines"]
    for t in tools:
        props = set((t.input_schema or {}).get("properties", {}))
        assert not props & {"incident", "incident_id", "path", "file", "filename"}, t.name


def test_read_lines_over_mcp_returns_the_log_line_and_records_it_as_seen(tmp_path):
    env = env_for(tmp_path)
    _, res = asyncio.run(session_calls(env, [("read_lines", {"start": 13, "end": 13})]))
    log13 = (ROOT / "incidents" / "dev-02" / "log.txt").read_text().splitlines()[12]
    assert not res[0].is_error and log13 in res[0].content[0].text
    assert json.loads(Path(env["CITELINE_SEEN_FILE"]).read_text())["seen"] == [13]


def test_eleventh_call_over_mcp_is_refused(tmp_path):
    env = env_for(tmp_path)
    _, res = asyncio.run(session_calls(env, [("incident_info", {})] * 11))
    assert not any(r.is_error for r in res[:10]) and res[10].is_error
    assert "limit" in res[10].content[0].text


def _start_and_expect_refusal(env):
    p = subprocess.run([sys.executable, str(SERVER)], env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=20)
    return p.returncode, p.stderr


def test_server_refuses_to_start_with_a_seen_file_outside_results(tmp_path):
    code, err = _start_and_expect_refusal(env_for(tmp_path, seen=tmp_path / "outside.json"))
    assert code != 0 and "results" in err


def test_server_refuses_to_start_with_a_bad_incident_id(tmp_path):
    code, err = _start_and_expect_refusal(env_for(tmp_path, incident="../dev-02"))
    assert code != 0 and "incident" in err
