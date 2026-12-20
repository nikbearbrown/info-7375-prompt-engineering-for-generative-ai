"""Shared helpers: paths, time, JSON, hashing. Standard library only."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # the final-project folder
CONFIG = ROOT / "config"
DATA = ROOT / "data"
EVAL = ROOT / "eval"
OUT = Path(os.environ.get("OPTC_OUT", ROOT / "out")).resolve()

# Every value the agent reports carries one of these source labels.
SRC_RECORD = "record"            # a public record: Greenhouse API response, H-1B extract
SRC_INPUT = "your-input"         # the student's own input or the builder's stated guess
SRC_MODEL = "model-judgment"     # anything a model proposed (none at run time in v1.0)


def utcnow() -> dt.datetime:
    fixed = os.environ.get("OPTC_NOW")                   # tests pin the clock
    if fixed:
        return dt.datetime.fromisoformat(fixed.replace("Z", "+00:00"))
    return dt.datetime.now(dt.timezone.utc)


def stamp(t: dt.datetime | None = None) -> str:
    return (t or utcnow()).strftime("%Y%m%dT%H%M%SZ")


def iso(t: dt.datetime | None = None) -> str:
    return (t or utcnow()).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def days_between(a: str, b: str) -> int:
    """Whole days from date a to date b (YYYY-MM-DD prefixes)."""
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def load_json(p: Path | str):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dumps(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_file(p: Path | str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
