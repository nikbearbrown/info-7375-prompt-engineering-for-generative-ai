"""JS4 permission policy (PLAN.md §1 permissions, review C6). Enforced in code; refusals raise PolicyError.

Reused from JS2's policy.py (exact-host allow-list, GET only, https, no redirects, symlinks resolved),
with the JS4 changes the review asked for, each named:
- writes: runs/<run-id>/** as before, plus EXACTLY the shared state files (memory, notes, their
  versions, the rejection log, the lock). JS2's "state/seen-ids.json only with approval == run id" is
  replaced by the version rule (PLAN §9, a decision reopened from JS2).
- reads: config, persona, state, runs, plus ONE extra read-only root: the JS3 run that day 1 replays.
"""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"})
ALLOWED_METHODS = frozenset({"GET"})
READ_ROOTS = ("config", "persona", "state", "runs", "tests/fixtures")
REPLAY_ROOT = "../js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content"
STATE_FILES = ("state/memory.json", "state/notes.json", "state/rejections.jsonl", "state/.lock")
STATE_DIRS = ("state/versions",)


class PolicyError(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def check_url(url: str, method: str = "GET") -> str:
    if method.upper() not in ALLOWED_METHODS:
        raise PolicyError("method-not-allowed", method)
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise PolicyError("scheme-not-https", url)
    if parts.username or parts.password or parts.port not in (None, 443):
        raise PolicyError("host-not-allowed", url)
    if (parts.hostname or "") not in ALLOWED_HOSTS:   # exact match, never a suffix
        raise PolicyError("host-not-allowed", parts.hostname or url)
    return url


def _resolve(root: Path, target) -> Path:
    return Path(os.path.join(root, target)).resolve()


def _inside(path: Path, base: Path) -> bool:
    return path == base or path.is_relative_to(base)


def authorize(root, target, mode: str, *, run_id: str | None = None) -> Path:
    root = Path(os.path.abspath(root))
    path = _resolve(root, target)
    if mode == "read":
        roots = [*READ_ROOTS, REPLAY_ROOT]
        if any(_inside(path, _resolve(root, r)) for r in roots):
            return path
        raise PolicyError("outside-read-roots", str(target))
    if mode != "write":
        raise PolicyError("mode-not-allowed", mode)
    if _inside(path, _resolve(root, REPLAY_ROOT)):
        raise PolicyError("replay-is-read-only", str(target))
    if any(path == _resolve(root, f) for f in STATE_FILES):
        return path
    if any(_inside(path, _resolve(root, d)) and path != _resolve(root, d) for d in STATE_DIRS):
        return path
    if run_id and _inside(path, _resolve(root, Path("runs") / run_id)):
        return path
    raise PolicyError("outside-write-root", str(target))


def write_bytes(root, target, data: bytes, **kw) -> Path:
    path = authorize(root, target, "write", **kw)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)   # atomic on one filesystem: a reader sees the old file or the new one, never half
    return path


def write_text(root, target, text: str, **kw) -> Path:
    return write_bytes(root, target, text.encode("utf-8"), **kw)


def append_line(root, target, line: str, **kw) -> Path:
    path = authorize(root, target, "write", **kw)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")
    return path


def read_bytes(root, target) -> bytes:
    return authorize(root, target, "read").read_bytes()
