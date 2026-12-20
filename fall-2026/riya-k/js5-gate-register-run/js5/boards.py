"""Read board bodies (saved or live) into the JS3 posting shape. Live = public GET through JS4's allow-list policy."""

import gzip
import json
from pathlib import Path

from . import paths
from js3 import ats as ats3  # noqa: E402
from js4 import ats as ats4  # noqa: E402
from js4.policy import Policy  # noqa: E402


def load_boards(path=None):
    cfg = json.loads(Path(path or paths.ROOT / "boards.json").read_text())
    return [(b["system"], b["board"]) for b in cfg["boards"]]


def parse(system, board, body):
    items = ats3.SYSTEMS[system][1](body.decode("utf-8") if isinstance(body, bytes) else body, board)
    for p in items:
        p["board"] = f"{system}:{board}"
    return items


def read_saved(raw_dir, system, board):
    """A saved body: <raw_dir>/<system>-<board>.json.gz (JS4 run layout) or .json."""
    raw_dir = Path(raw_dir)
    gz, plain = raw_dir / f"{system}-{board}.json.gz", raw_dir / f"{system}-{board}.json"
    if gz.exists():
        return gzip.open(gz).read()
    return plain.read_bytes()


def fetch_live(system, board, out_dir, get):
    """One GET of the board list, checked by JS4's policy first (https, GET, allow-listed host)."""
    pol = Policy(out_dir, [paths.ROOT])
    url = ats4.SYSTEMS[system][0](board)
    pol.check_request("GET", url)
    status, body = get(url, 30)
    if status != 200:
        raise RuntimeError(f"{system}:{board}: HTTP {status}")
    return body, url
