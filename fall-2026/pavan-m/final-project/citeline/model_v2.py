"""Calling Claude for v2: our MCP tools only, Claude Code's own tools off (CONTRACT_V2 section 3).

Each call gets a fresh MCP config and a fresh seen file, so one call's reading can never count for another."""
import itertools
import json
import subprocess
import sys
import time
from pathlib import Path

from .model import ModelError
from .policy import safe_write

TOOLS = ("mcp__citeline__incident_info", "mcp__citeline__read_lines", "mcp__citeline__grep_log")
MAX_TURNS = 15
SERVER = Path(__file__).resolve().parent / "mcp_server.py"


def model_command_v2(prompt: str, mcp_config) -> list:
    return ["claude", "-p", prompt, "--output-format", "json", "--tools", "", "--max-turns", str(MAX_TURNS),
            "--mcp-config", str(mcp_config), "--strict-mcp-config", "--allowedTools", *TOOLS]


def write_mcp_config(path, incident_id: str, incidents_dir, seen_file, results_root, python: str = sys.executable):
    cfg = {"mcpServers": {"citeline": {"command": python, "args": [str(SERVER)], "env": {
        "CITELINE_INCIDENT": incident_id, "CITELINE_INCIDENTS_DIR": str(incidents_dir),
        "CITELINE_SEEN_FILE": str(seen_file), "CITELINE_RESULTS_ROOT": str(results_root)}}}}
    safe_write(Path(path), json.dumps(cfg, indent=2) + "\n", Path(results_root))


def run_claude_command(cmd: list, timeout: float = 300, run=subprocess.run) -> tuple:
    """Return (answer_text, envelope). Hitting --max-turns returns empty text, which breaks the contract."""
    t0 = time.monotonic()
    try:
        p = run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ModelError(f"model call timed out after {timeout} s")
    try:
        env = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise ModelError(f"claude exited {p.returncode} without JSON: {(p.stderr or p.stdout)[:300]}")
    keep = {k: env.get(k) for k in ("subtype", "num_turns", "duration_ms", "total_cost_usd",
                                     "permission_denials", "session_id")}
    keep["wall_s"] = round(time.monotonic() - t0, 2)
    keep["models"] = list((env.get("modelUsage") or {}).keys())
    if env.get("subtype") == "error_max_turns":
        return "", keep
    if p.returncode != 0 or env.get("is_error"):
        raise ModelError(f"claude reported an error: {env.get('subtype')} {str(env.get('result'))[:300]}")
    return env.get("result", "") or "", keep


def bind_claude_v2(run_dir, incidents_dir, results_root, call=run_claude_command, timeout: float = 300):
    """Return bind(inc) -> model(prompt) -> (raw, seen) for the loop's bind_model hook."""
    run_dir, results_root = Path(run_dir), Path(results_root)
    counter = itertools.count(1)

    def bind(inc):
        def model(prompt):
            n = next(counter)
            d = run_dir / "mcp"
            d.mkdir(parents=True, exist_ok=True)
            cfg, seen_file = d / f"{inc['id']}-{n:03d}.json", d / f"{inc['id']}-{n:03d}.seen.json"
            write_mcp_config(cfg, inc["id"], incidents_dir, seen_file, results_root)
            text, env = call(model_command_v2(prompt, cfg), timeout)
            seen = set(json.loads(seen_file.read_text()).get("seen", [])) if seen_file.exists() else set()
            safe_write(run_dir / "envelopes.jsonl",
                       json.dumps({"incident": inc["id"], "call": n, **env, "seen": sorted(seen)}) + "\n",
                       results_root, append=True)
            return text, seen
        return model
    return bind
