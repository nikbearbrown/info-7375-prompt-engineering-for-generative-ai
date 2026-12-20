"""The permission policy, enforced in code.

Every tool in optc/tools.py calls `check()` before it does anything. A call that is not allowed
by config/policy.json raises PolicyRefused and is appended to out/state/refusals.jsonl, so a
refusal is evidence, not a silent skip. The policy file is read-only to the agent: write_file
refuses any path outside out/, which includes config/.
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from . import common


class PolicyRefused(Exception):
    pass


def load_policy() -> dict:
    return common.load_json(common.CONFIG / "policy.json")


def _log_refusal(tool: str, detail: str) -> None:
    p = common.OUT / "state" / "refusals.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": common.iso(), "tool": tool, "refused": detail}) + "\n")


def _refuse(tool: str, detail: str):
    _log_refusal(tool, detail)
    raise PolicyRefused(f"{tool}: {detail}")


def _inside(path: Path, base: Path) -> bool:
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def _base_for(prefix: str) -> Path:
    if prefix.startswith("out/"):
        return common.OUT / prefix[len("out/"):]
    return common.ROOT / prefix


def check(tool: str, *, url: str | None = None, method: str = "GET", path: Path | str | None = None) -> None:
    pol = load_policy()["tools"]
    rule = pol.get(tool)
    if rule is None:
        _refuse(tool, "tool not in policy")
    if url is not None:
        if "hosts" not in rule:
            _refuse(tool, f"tool may not use the network ({url})")
        if method.upper() != rule.get("method", "GET"):
            _refuse(tool, f"method {method} not allowed")
        u = urlparse(url)
        if u.scheme != "https" or u.hostname not in rule["hosts"]:
            _refuse(tool, f"host not allowed: {u.scheme}://{u.hostname}")
    if path is not None:
        if "paths" not in rule:
            _refuse(tool, f"tool may not touch files ({path})")
        p = Path(path)
        if not any(_inside(p, _base_for(prefix)) for prefix in rule["paths"]):
            _refuse(tool, f"path not allowed: {p}")
