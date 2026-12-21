"""The permission policy, enforced in code (packet/action-surface-map.md).

A run's file reads, its record writes in runs/<id>/ and every network call go through a Policy
check first. A refused action raises Refused before anything is read, written or sent; the caller
records it. Not every write is checked (review #7, Dec 20): model.py saves each live answer to
replay/ and its cost to spend.json, gates.py writes the run's state.json, and cli.py writes eval
results, all without a Policy check.
Adapted from JS5's jsagent/policy.py.
"""
from __future__ import annotations

from pathlib import Path

from . import ROOT

ALLOWED_HOSTS = frozenset({"api.anthropic.com"})
READ_ONLY = (ROOT / "data", ROOT / "replay", ROOT / "bills")


class Refused(Exception):
    """An action the policy does not allow. Raised before the action happens."""


class Policy:
    def __init__(self, run_dir: Path, inputs: tuple[Path, ...] = (), eval_mode: bool = False):
        self.run_dir = Path(run_dir).resolve()
        self.inputs = tuple(Path(p).resolve() for p in inputs)
        self.eval_mode = eval_mode
        self.refusals: list[str] = []

    def _refuse(self, why: str):
        self.refusals.append(why)
        raise Refused(why)

    @staticmethod
    def _inside(path: Path, root: Path) -> bool:
        try:
            path.resolve().relative_to(root.resolve())
            return True
        except ValueError:
            return False

    def check_read(self, path: Path) -> Path:
        p = Path(path).resolve()
        if p in self.inputs or self._inside(p, self.run_dir) or any(self._inside(p, r) for r in READ_ONLY):
            return p
        self._refuse(f"read outside allowed roots: {p}")

    def check_write(self, path: Path) -> Path:
        p = Path(path).resolve()
        if not self._inside(p, self.run_dir):
            self._refuse(f"write outside runs/<id>/: {p}")
        return p

    def check_host(self, host: str) -> str:
        if host not in ALLOWED_HOSTS:
            self._refuse(f"network host not allowed: {host}")
        return host

    def check_accept_as_read(self) -> None:
        """'Accept as read' replaces a person at the gates; it exists only for evaluation."""
        if not self.eval_mode:
            self._refuse("'accept as read' is allowed only in evaluation mode")
