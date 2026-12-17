"""Permission policy, enforced in code (CONTRACT.md > Tools and the permission policy).

Every file read of data/faults and every file write goes through a Policy for a role:
  loop      reads dev data and dev faults; writes out/ and state/
  evaluate  reads everything in data/ and faults/; writes out/
  approve   writes approvals/ (the human's command)
  export    writes dbt_project/ (after the export checks pass)
  mcp       the MCP server: reads dev data, the fault files and the budget; writes out/ (CONTRACT.md > MCP server)
A failed check raises PolicyViolation.
"""

from __future__ import annotations

from pathlib import Path

HELDOUT_DATA = ("data/heldout_clean.parquet", "data/reserve_clean.parquet")
# v2 (review finding 4): role "loop" reads only these, compared after resolve(); a case variant such as
# data/HELDOUT_CLEAN.parquet is not on the list, so it is refused even on a case-insensitive filesystem.
# Held-out FAULTS are still filtered by sf.faults.catalogue(), not here: the catalogue is one file.
LOOP_READ = ("data/dev_clean.parquet", "faults/catalogue.json", "budget.json", "owners.json")
# The MCP role also reads the oracles (sf.mcp_tools filters them, and the catalogue, to dev faults).
MCP_READ = LOOP_READ + ("faults/oracles.json",)
READ_ALLOW = {"loop": LOOP_READ, "mcp": MCP_READ}
WRITABLE = {
    "loop": ("out", "state"),
    "evaluate": ("out",),
    "revise": ("out",),
    "approve": ("approvals",),
    "export": ("dbt_project",),
    "mcp": ("out",),
}
PROTECTED = ("budget.json", "owners.json", "faults", "data")


class PolicyViolation(Exception):
    def __init__(self, kind: str, target: str, reason: str):
        self.kind, self.target, self.reason = kind, target, reason
        super().__init__(f"{kind} blocked: {target} ({reason})")


class Policy:
    def __init__(self, root: Path | str, role: str):
        if role not in WRITABLE:
            raise ValueError(f"unknown role {role!r}")
        self.root = Path(root).resolve()
        self.role = role

    def _real(self, path) -> Path:
        p = Path(path)
        if not p.is_absolute():
            p = self.root / p
        return p.resolve()          # follows symlinks, collapses ..

    def sees_heldout(self) -> bool:
        return self.role not in READ_ALLOW

    def check_read(self, path) -> Path:
        real = self._real(path)
        if not real.is_relative_to(self.root):
            raise PolicyViolation("read", str(path), "outside the project folder")
        if not self.sees_heldout():
            allow = READ_ALLOW[self.role]
            if real not in {(self.root / p).resolve() for p in allow}:
                raise PolicyViolation("read", str(path), f"role {self.role!r} may read only {allow}")
        return real

    def check_write(self, path) -> Path:
        real = self._real(path)
        for p in PROTECTED:
            pr = (self.root / p).resolve()
            if real == pr or real.is_relative_to(pr):
                raise PolicyViolation("write", str(path), "protected file")
        for d in WRITABLE[self.role]:
            dr = (self.root / d).resolve()
            if real == dr or real.is_relative_to(dr):
                return real
        raise PolicyViolation("write", str(path), f"role {self.role!r} may write only {WRITABLE[self.role]}")


def guarded_write(policy: Policy, path, text: str) -> Path:
    real = policy.check_write(path)
    real.parent.mkdir(parents=True, exist_ok=True)
    real.write_text(text, encoding="utf-8")
    return real


def guarded_append(policy: Policy, path, line: str) -> Path:
    real = policy.check_write(path)
    real.parent.mkdir(parents=True, exist_ok=True)
    with real.open("a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")
    return real
