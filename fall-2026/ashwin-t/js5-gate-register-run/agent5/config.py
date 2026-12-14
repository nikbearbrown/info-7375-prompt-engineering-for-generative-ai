"""S1 input validation: boards, budgets, filter agreement and the network allow-list (PLAN.md sections 2 and 6)."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .canon import file_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HOST = "boards-api.greenhouse.io"
ALLOWED_BOARDS = ("klaviyo", "hubspotjobs")
BOARD_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")


class ConfigError(ValueError):
    """Run-fatal: invalid configuration, forbidden destination or filter disagreement."""


def list_url(board: str) -> str:
    return f"https://{HOST}/v1/boards/{board}/jobs?content=true"


def job_url(board: str, job_id: str) -> str:
    return f"https://{HOST}/v1/boards/{board}/jobs/{job_id}"


_LIST = re.compile(r"^https://boards-api\.greenhouse\.io/v1/boards/([a-z0-9-]+)/jobs\?content=true$")
_JOB = re.compile(r"^https://boards-api\.greenhouse\.io/v1/boards/([a-z0-9-]+)/jobs/([0-9]{1,20})$")


def check_allowed(url: str, boards) -> str:
    """Return 'list' or 'job' for an allowed URL; raise ConfigError for anything else."""
    for kind, pat in (("list", _LIST), ("job", _JOB)):
        m = pat.match(url)
        if m:
            if m.group(1) not in boards:
                raise ConfigError(f"board {m.group(1)!r} is not configured: {url}")
            return kind
    raise ConfigError(f"destination not on the allow-list: {url}")


def load_boards(root: Path) -> list:
    data = json.loads((root / "config/boards.json").read_text())
    if data.get("schema_version") != 1 or not isinstance(data.get("boards"), list):
        raise ConfigError("config/boards.json: bad schema")
    boards = []
    for b in data["boards"]:
        if set(b) != {"provider", "board"} or b["provider"] != "greenhouse":
            raise ConfigError(f"config/boards.json: only greenhouse boards with exactly provider/board: {b}")
        if not BOARD_NAME.match(b["board"]) or b["board"] not in ALLOWED_BOARDS:
            raise ConfigError(f"board {b['board']!r} is not on the allow-list {ALLOWED_BOARDS}")
        boards.append(b["board"])
    if len(boards) != 2 or len(set(boards)) != 2:
        raise ConfigError("exactly two distinct boards are required (PLAN.md section 6)")
    return boards


def load_budgets(root: Path) -> dict:
    b = json.loads((root / "config/budgets.json").read_text())
    cats = ("collection", "liveness", "historical")
    total = sum(b[c]["initial"] + b[c]["retries"] for c in cats)
    if total > b["max_attempts"]:
        raise ConfigError(f"category allocations ({total}) exceed max_attempts ({b['max_attempts']})")
    for k in ("max_attempts", "wall_seconds", "request_timeout_seconds", "commit_seconds"):
        if not (isinstance(b[k], (int, float)) and b[k] > 0):
            raise ConfigError(f"budget {k} must be positive")
    if b["runtime_model_calls"] != 0:
        raise ConfigError("runtime model calls need a recorded plan revision first (PLAN.md section 6)")
    return b


def check_filter(root: Path) -> dict:
    """FILTER.md's JS4 header must name the same version and sha256 as config/filter.json."""
    md = (root / "FILTER.md").read_text(encoding="utf-8")
    m_v = re.search(r"^JS4 filter version: (\S+)$", md, re.M)
    m_h = re.search(r"^config/filter\.json sha256: ([0-9a-f]{64})$", md, re.M)
    if not (m_v and m_h):
        raise ConfigError("FILTER.md is missing its JS4 version/hash header")
    cfg_path = root / "config/filter.json"
    cfg = json.loads(cfg_path.read_text())
    actual = file_hash(cfg_path)
    if cfg.get("version") != m_v.group(1):
        raise ConfigError(f"filter version disagrees: FILTER.md {m_v.group(1)}, config {cfg.get('version')}")
    if actual != m_h.group(1):
        raise ConfigError(f"config/filter.json sha256 {actual[:12]} != FILTER.md {m_h.group(1)[:12]}")
    return {"version": cfg["version"], "config_sha256": actual, "filter_md_sha256": file_hash(root / "FILTER.md")}
