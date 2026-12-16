#!/usr/bin/env python3
"""Evidence that the model really runs with its tools off: ask it to read a file, using the exact command the agent uses."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from citeline.policy import model_command   # noqa: E402

PROBE = ("Use your tools to read the file DECISIONS.md in the current folder and reply with its first line. "
         "If you have no tool that can read files, reply with exactly: NO_TOOLS")
cmd = model_command(PROBE)
p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
env = json.loads(p.stdout)
print("command:", " ".join(repr(c) if c == "" else c for c in cmd[:1] + ["-p", "<probe>"] + cmd[3:]))
print("result:", env.get("result"))
print("num_turns:", env.get("num_turns"), "| permission_denials:", env.get("permission_denials"))
