"""CONTRACT_V2 section 3: the Claude command for v2, its MCP config, and per-call seen files."""
import json
from pathlib import Path

import pytest

from citeline import model_v2
from citeline.model_v2 import TOOLS, MAX_TURNS, model_command_v2, write_mcp_config, bind_claude_v2

ROOT = Path(__file__).resolve().parents[1]


def test_allowed_tools_are_exactly_our_three():
    assert TOOLS == ("mcp__citeline__incident_info", "mcp__citeline__read_lines", "mcp__citeline__grep_log")


def test_command_turns_builtin_tools_off_and_allows_only_our_tools(tmp_path):
    cfg = tmp_path / "mcp.json"
    cmd = model_command_v2("PROMPT", cfg)
    assert cmd[0] == "claude" and cmd[cmd.index("-p") + 1] == "PROMPT"
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in cmd
    assert cmd[cmd.index("--mcp-config") + 1] == str(cfg)
    assert tuple(cmd[cmd.index("--allowedTools") + 1:]) == TOOLS, "allowedTools must be last and list only our tools"
    for forbidden in ("Bash", "Read", "Write", "Edit", "WebFetch", "--dangerously-skip-permissions"):
        assert not any(forbidden in a for a in cmd if a != "PROMPT")


def test_command_bounds_the_turns(tmp_path):
    cmd = model_command_v2("P", tmp_path / "mcp.json")
    turns = int(cmd[cmd.index("--max-turns") + 1])
    assert turns == MAX_TURNS and 12 <= turns <= 20


def test_mcp_config_fixes_the_incident_and_the_seen_file(tmp_path):
    results = tmp_path / "results"
    (results / "run").mkdir(parents=True)
    cfg = results / "run" / "mcp.json"
    write_mcp_config(cfg, "dev-02", ROOT / "incidents", results / "run" / "seen.json", results)
    server = json.loads(cfg.read_text())["mcpServers"]["citeline"]
    assert server["args"][-1].endswith("citeline/mcp_server.py")
    env = server["env"]
    assert env["CITELINE_INCIDENT"] == "dev-02"
    assert env["CITELINE_SEEN_FILE"] == str(results / "run" / "seen.json")
    assert env["CITELINE_RESULTS_ROOT"] == str(results)


def test_mcp_config_is_never_written_outside_results(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    with pytest.raises(Exception) as refused:
        write_mcp_config(tmp_path / "elsewhere.json", "dev-02", ROOT / "incidents", results / "seen.json", results)
    assert not isinstance(refused.value, NotImplementedError)
    assert not (tmp_path / "elsewhere.json").exists()


def test_bound_model_uses_a_fresh_seen_file_per_call_and_returns_what_was_seen(tmp_path):
    results = tmp_path / "results"
    run_dir = results / "run"
    run_dir.mkdir(parents=True)
    calls = []

    def fake_call(cmd, timeout):
        cfg = json.loads(Path(cmd[cmd.index("--mcp-config") + 1]).read_text())
        env = cfg["mcpServers"]["citeline"]["env"]
        calls.append(env)
        if len(calls) == 1:   # the first call "reads" lines 12-13; the second reads nothing
            Path(env["CITELINE_SEEN_FILE"]).write_text(json.dumps({"seen": [12, 13]}))
        return '{"cause": "db_slow", "cited_lines": [13], "reason": "r"}', {"num_turns": 3}

    model = bind_claude_v2(run_dir, ROOT / "incidents", results_root=results, call=fake_call)({"id": "dev-02"})
    raw1, seen1 = model("P")
    raw2, seen2 = model("P")
    assert seen1 == {12, 13} and seen2 == set()
    assert calls[0]["CITELINE_SEEN_FILE"] != calls[1]["CITELINE_SEEN_FILE"]
    assert all(c["CITELINE_INCIDENT"] == "dev-02" for c in calls)
    envelopes = [json.loads(l) for l in (run_dir / "envelopes.jsonl").read_text().splitlines()]
    assert len(envelopes) == 2 and envelopes[0]["incident"] == "dev-02" and envelopes[0]["seen"] == [12, 13]
