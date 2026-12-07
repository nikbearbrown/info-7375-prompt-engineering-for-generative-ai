"""Capabilities and budgets: the one door a step is supposed to use.

PLAN.md section 3 says what this is and, more importantly, what it is not. It
is a declaration checked at the intended door. A step that calls `open()` or
`subprocess.run()` directly walks straight past it, and Python offers no way
to stop that from inside the process. `tests/test_steps_use_caps.py` greps
for that, and premortem P8 predicts the first version of that grep will have
false negatives.

Paths are strings relative to the JS4 folder. A leading `../` is allowed one
level, so a step can read JS2's and JS3's folders; two levels up is refused,
so nothing in this plan can reach the rest of the repository.
"""

from __future__ import annotations

import fnmatch
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PermissionDenied(Exception):
    """A step reached for something it did not declare. Refusal code R-CAP."""


class BudgetExceeded(Exception):
    """A budget in PLAN.md section 4 was passed. Refusal code R-BUDGET."""


# --------------------------------------------------------------------------
# path normalisation and glob matching
# --------------------------------------------------------------------------

def norm(rel: str) -> str:
    """Normalise a declared or requested path, or refuse it.

    Refused: absolute paths, and anything that climbs more than one level out
    of the JS4 folder.
    """
    if os.path.isabs(rel):
        raise PermissionDenied(f"absolute paths are not declarable: {rel}")
    p = os.path.normpath(rel).replace(os.sep, "/")
    if p == ".." or p.startswith("../../"):
        raise PermissionDenied(f"path climbs out of the sibling folders: {rel}")
    return p


def match(rel: str, pattern: str) -> bool:
    """Segment-wise glob. `*` does NOT cross a `/`; `**` matches any segments.

    fnmatch on the whole string would let `evidence/*` match
    `evidence/a/b/c`, which would make the declarations in plan.json wider
    than they read. So the matching is done one segment at a time.
    """
    return _segments(norm(rel).split("/"), pattern.split("/"))


def _segments(parts: list[str], pat: list[str]) -> bool:
    if not pat:
        return not parts
    if pat[0] == "**":
        if len(pat) == 1:
            return True
        return any(_segments(parts[i:], pat[1:]) for i in range(len(parts) + 1))
    if not parts:
        return False
    if not fnmatch.fnmatchcase(parts[0], pat[0]):
        return False
    return _segments(parts[1:], pat[1:])


# --------------------------------------------------------------------------
# budgets
# --------------------------------------------------------------------------

@dataclass
class Budget:
    """The limits from PLAN.md section 4, and what the run actually spent."""

    limits: dict[str, int]
    observed: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    peaks: dict[str, float] = field(default_factory=dict)

    def spend(self, key: str, amount: int, where: str) -> None:
        self.observed[key] += amount
        limit = self.limits.get(key)
        if limit is not None and self.observed[key] > limit:
            raise BudgetExceeded(
                f"{key}: {self.observed[key]} > {limit}, reached in {where}"
            )

    def record_peak(self, key: str, value: float, where: str) -> None:
        if value > self.peaks.get(key, -1.0):
            self.peaks[key] = value
        limit = self.limits.get(key)
        if limit is not None and value > limit:
            raise BudgetExceeded(f"{key}: {value:.1f} > {limit}, in {where}")

    def report(self) -> list[dict]:
        rows = []
        for key, limit in self.limits.items():
            if key in self.peaks:
                observed: float = round(self.peaks[key], 2)
            else:
                observed = self.observed.get(key, 0)
            rows.append({
                "budget": key,
                "limit": limit,
                "observed": observed,
                "binding": bool(limit) and observed >= 0.8 * limit,
            })
        return rows


# --------------------------------------------------------------------------
# capabilities
# --------------------------------------------------------------------------

@dataclass
class Caps:
    """What one step may touch. Created by the runner from plan.json."""

    step: str
    reads: tuple[str, ...] = ()
    writes: tuple[str, ...] = ()
    spawns: tuple[str, ...] = ()
    budget: Budget | None = None
    root: Path = ROOT

    # -- resolution -------------------------------------------------------

    def _allow(self, rel: str, patterns: tuple[str, ...], verb: str) -> Path:
        r = norm(rel)
        if not any(match(r, p) for p in patterns):
            raise PermissionDenied(
                f"step {self.step} may not {verb} {r}\n"
                f"  declared {verb}: {list(patterns) or '(none)'}"
            )
        return Path(os.path.normpath(self.root / r))

    def read_path(self, rel: str) -> Path:
        """A path a step is allowed to read, for the rare case it needs one."""
        return self._allow(rel, self.reads, "read")

    def write_path(self, rel: str) -> Path:
        return self._allow(rel, self.writes, "write")

    # -- reading ----------------------------------------------------------

    def read_bytes(self, rel: str) -> bytes:
        p = self._allow(rel, self.reads, "read")
        data = p.read_bytes()
        if self.budget:
            self.budget.spend("bytes_read", len(data), self.step)
        return data

    def read_text(self, rel: str) -> str:
        return self.read_bytes(rel).decode("utf-8")

    def read_json(self, rel: str):
        return json.loads(self.read_text(rel))

    def exists(self, rel: str) -> bool:
        return self._allow(rel, self.reads, "read").exists()

    # -- writing ----------------------------------------------------------

    def write_text(self, rel: str, text: str) -> Path:
        p = self._allow(rel, self.writes, "write")
        p.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        p.write_bytes(data)
        if self.budget:
            self.budget.spend("bytes_written", len(data), self.step)
        return p

    def write_json(self, rel: str, obj, indent: int = 1) -> Path:
        return self.write_text(rel, json.dumps(obj, indent=indent, default=str) + "\n")

    def append_text(self, rel: str, text: str) -> Path:
        """Append, for the append-only memory log and the shared notes file."""
        p = self._allow(rel, self.writes, "write")
        p.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, data)
        finally:
            os.close(fd)
        if self.budget:
            self.budget.spend("bytes_written", len(data), self.step)
        return p

    # -- subprocesses -----------------------------------------------------

    def spawn(self, module: str, args: list[str] | None = None) -> subprocess.Popen:
        if module not in self.spawns:
            raise PermissionDenied(
                f"step {self.step} may not spawn {module}\n"
                f"  declared spawns: {list(self.spawns) or '(none)'}"
            )
        if self.budget:
            self.budget.spend("subprocesses", 1, self.step)
        # The child needs JS3 on its import path for the same reason this
        # process does: `toolserver` lives in the sibling folder and nothing
        # is copied. js3path.py explains why.
        import js3path

        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(self.root), str(js3path.JS3_ROOT)]
            + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
        )
        return subprocess.Popen(
            [sys.executable, "-m", module, *(args or [])],
            cwd=str(self.root),
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def tool_call(self, n: int = 1) -> None:
        """Count a JSON-RPC tools/call against the budget in PLAN.md 4."""
        if self.budget:
            self.budget.spend("tool_calls", n, self.step)


def reader(name: str, budget: Budget | None = None) -> Caps:
    """A read-everything, write-nothing Caps for the runner's own conditions.

    Edge conditions belong to the runner, not to a step, so they are not
    constrained by a step's declaration -- but they still go through the same
    door, so their reads are counted against the same byte budget.
    """
    return Caps(step=name, reads=("**",), budget=budget)
