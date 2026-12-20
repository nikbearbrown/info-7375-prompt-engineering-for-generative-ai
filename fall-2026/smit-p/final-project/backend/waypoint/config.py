"""Load backend/.env (KEY=VALUE lines) into the environment without overriding real env vars."""
import os
from pathlib import Path

ENV = Path(__file__).resolve().parents[1] / ".env"


def load_env():
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def claude_available() -> bool:
    if os.environ.get("WAYPOINT_ENGINE") == "rules":
        return False
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
                or os.environ.get("WAYPOINT_ENGINE") == "claude")
