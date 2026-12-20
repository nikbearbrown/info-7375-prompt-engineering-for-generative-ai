"""Settings from environment variables. The API key and AGENT_TOKEN are never printed."""

import os
from dataclasses import dataclass, field

DEFAULT_API_URL = "https://api-production-3e0814a7.up.railway.app"


@dataclass(frozen=True)
class Config:
    api_url: str = DEFAULT_API_URL
    http_timeout_s: float = 10.0
    model: str = "claude-haiku-5-5"
    # Agent service (server.py) only.
    agent_token: str = field(default="", repr=False)  # shared secret with the Go API; never printed
    daily_budget_usd: float = 0.50
    host: str = "::"
    port: int = 8000
    # Price alerts (CLI and `alerts` command only). The token is never printed.
    telegram_bot_token: str = field(default="", repr=False)
    telegram_chat_id: str = ""
    telegram_allowed_chat_ids: tuple[str, ...] = ()
    state_dir: str = ""


AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(AGENT_DIR, ".env")
DEFAULT_STATE_DIR = os.path.join(AGENT_DIR, "state")
ENV_FILE_KEYS = ("ANTHROPIC_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_ALLOWED_CHAT_IDS")


def load_env_file(path: str = ENV_FILE) -> None:
    """Put the keys in ENV_FILE_KEYS from agent/.env into the environment, if they are not set.

    The values are never printed or logged. Git ignores .env files.
    """
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            key, sep, value = line.strip().partition("=")
            key = key.strip()
            if sep and key in ENV_FILE_KEYS and not os.environ.get(key):
                os.environ[key] = value.strip().strip("'\"")


def load() -> Config:
    load_env_file()
    return Config(
        api_url=os.environ.get("REMINX_API_URL", DEFAULT_API_URL).rstrip("/"),
        http_timeout_s=float(os.environ.get("REMINX_HTTP_TIMEOUT_S", "10")),
        model=os.environ.get("REMINX_AGENT_MODEL", "claude-haiku-5-5"),
        agent_token=os.environ.get("AGENT_TOKEN", ""),
        daily_budget_usd=float(os.environ.get("AGENT_DAILY_BUDGET_USD", "0.50")),
        host=os.environ.get("HOST", "::"),
        port=int(os.environ.get("PORT", "8000")),
        telegram_bot_token=os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.environ.get("TELEGRAM_CHAT_ID", "").strip(),
        telegram_allowed_chat_ids=tuple(c.strip() for c in os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",")
                                        if c.strip()),
        state_dir=os.environ.get("REMINX_STATE_DIR", DEFAULT_STATE_DIR),
    )
