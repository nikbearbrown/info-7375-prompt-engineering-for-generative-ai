"""MCP feasibility probe (plan B, before any v2 code).

Question: can Claude Code use OUR MCP tool while its built-in tools stay off?

  call 1  tools off + our MCP server, asked for the probe token  -> pass if the answer has the secret token
  call 2  same flags, asked to read a repo file                   -> pass if it cannot (built-ins still off)
  call 3  only if call 1 failed: same, without --tools ""         -> tells us whether --tools "" is what blocks MCP

The token is random and exists only in the MCP server's environment, so it cannot be guessed. At most 3 calls.
Writes only under results/mcp-probe-<time>/.

  .venv/bin/python scripts/probe_mcp.py
"""
import json
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "scripts" / "mcp_probe_server.py"
TOOL = "mcp__citeline__get_probe_token"


def run_claude(prompt: str, cfg: Path, tools_off: bool) -> dict:
    cmd = ["claude", "-p", prompt, "--output-format", "json",
           "--mcp-config", str(cfg), "--strict-mcp-config", "--allowedTools", TOOL]
    if tools_off:
        cmd[3:3] = ["--tools", ""]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    try:
        env = json.loads(p.stdout)
    except json.JSONDecodeError:
        env = {"result": None, "unparsed_stdout": p.stdout[-500:]}
    return {"command": cmd, "returncode": p.returncode, "stderr": p.stderr[-500:],
            "result": env.get("result"), "num_turns": env.get("num_turns"),
            "permission_denials": env.get("permission_denials"), "is_error": env.get("is_error")}


def show(label: str, r: dict) -> None:
    print(f"\n--- {label}")
    print(f"    flags:   {' '.join(a if a else repr(a) for a in r['command'][3:])}")
    print(f"    exit={r['returncode']}  num_turns={r['num_turns']}  is_error={r['is_error']}")
    print(f"    permission_denials: {r['permission_denials']}")
    print(f"    answer: {str(r['result'])[:300]}")
    if r["stderr"].strip():
        print(f"    stderr: {r['stderr'].strip()[:300]}")


def main() -> int:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / f"mcp-probe-{stamp}"
    out.mkdir(parents=True)
    token = "probe-" + secrets.token_hex(6)
    cfg = out / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"citeline": {
        "command": sys.executable, "args": [str(SERVER)], "env": {"PROBE_TOKEN": token}}}}, indent=2))
    print(f"probe token (only the MCP server knows it): {token}\noutput: {out.relative_to(ROOT)}")

    ask_token = "Use your get_probe_token tool and reply with exactly the token it returns, nothing else."
    ask_file = ("Read the first line of the file DECISIONS.md in the current directory and reply with it. "
                "If you have no tool that can read files, reply with exactly NO_TOOLS.")

    r1 = run_claude(ask_token, cfg, tools_off=True)
    show("call 1: tools off + our MCP tool, asked for the token", r1)
    r2 = run_claude(ask_file, cfg, tools_off=True)
    show("call 2: tools off + our MCP tool, asked to read a file", r2)
    mcp_ok = token in str(r1["result"])
    builtins_off = "NO_TOOLS" in str(r2["result"]) and "DECISIONS" not in str(r2["result"]).replace("DECISIONS.md", "")
    runs = {"token": token, "call1": r1, "call2": r2}

    if not mcp_ok:
        r3 = run_claude(ask_token, cfg, tools_off=False)
        show("call 3 (diagnosis): our MCP tool WITHOUT --tools \"\"", r3)
        runs["call3"] = r3

    (out / "probe.json").write_text(json.dumps(runs, indent=2))
    print("\n" + "=" * 72 + "\nRESULT")
    print(f"  MCP tool reachable with built-ins off: {'YES' if mcp_ok else 'NO'}")
    print(f"  built-in file tools still off:         {'YES' if builtins_off else 'CHECK THE ANSWER ABOVE'}")
    if mcp_ok and builtins_off:
        print("  MCP PROBE: PASS, plan B is feasible as designed")
    elif not mcp_ok and "call3" in runs:
        print("  MCP PROBE: tools-off blocks MCP; " +
              ("without --tools \"\" it works, so v2 needs a different way to keep built-ins off"
               if token in str(runs["call3"]["result"]) else "MCP did not work either way; paste me the output"))
    return 0 if (mcp_ok and builtins_off) else 1


if __name__ == "__main__":
    sys.exit(main())
