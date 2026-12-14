"""Paths, budgets, times and hashes shared by every JS4 step."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from agent import config as js3_config
from agent.policy import Policy

ROOT = js3_config.ROOT
CONFIG = ROOT / "config"
MEMORY = ROOT / "memory"
RUNS = ROOT / "runs"
RAW = ROOT / "evidence" / "raw"
PROMPTS = ROOT / "prompts"
PERSONA = ROOT / "data" / "rohan-mehta.resume.json"
FILTER = ROOT / "filters" / "v1.1.json"

# PLAN.md section 4, stop R2: the agent writes only here. config/ stays an approval path (JS3 policy), so the agent
# cannot change its own budgets.
WRITE_DIRS = ("runs", "evidence", "memory")
SYSTEM_OF = {"greenhouse": "greenhouse", "lever": "lever", "ashby": "ashby"}
EXPECTED_FAILURES = {"lever:no-such-board"}  # fails on purpose every run (PLAN.md section 1)


def policy(root=ROOT):
    return Policy(root=root, write_dirs=WRITE_DIRS)


def load_config(name):
    return json.loads((CONFIG / f"{name}.json").read_text(encoding="utf-8"))


def now_iso(dt=None):
    dt = dt or datetime.now(timezone.utc)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stamp(dt=None):
    return (dt or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_text(text):
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def write_json(pol, path, obj):
    return pol.write_text(path, dumps(obj))


def board_key(system, name):
    return f"{system}:{name}"


def posting_key(board, job_id):
    return f"{board}:{job_id}"


def fact(value, source_url, fetched_at, method):
    """One remembered fact and where it came from (PLAN.md section 7)."""
    return {"value": value, "source_url": source_url, "fetched_at": fetched_at, "method": method}
