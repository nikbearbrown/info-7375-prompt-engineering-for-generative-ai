"""A case's reviewed contract, checked against the change and its content (PLAN.md A13, A14)."""
import gzip
import hashlib
import json
import posixpath
from dataclasses import dataclass, field
from pathlib import Path

LISTS = ("delete", "create", "modify")


@dataclass
class Contract:
    op: str
    expected: dict = field(default_factory=dict)
    move_to: str = None
    case_id: str = None

    @classmethod
    def from_case(cls, case):
        c = case["contract"]
        return cls(op=c["op"], expected={k: sorted(case["expected"].get(k, [])) for k in LISTS},
                   move_to=c.get("move_to"), case_id=case.get("id"))

    def as_dict(self):
        return {"op": self.op, "expected": self.expected, "move_to": self.move_to, "case_id": self.case_id}

    @classmethod
    def from_dict(cls, d):
        return cls(**d) if d else None


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def check_contract(contract, actual, before, after_root):
    """Return a list of problems; empty means the change equals the contract."""
    problems = []
    for k in LISTS:
        extra = sorted(set(actual[k]) - set(contract.expected[k]))
        missing = sorted(set(contract.expected[k]) - set(actual[k]))
        if extra:
            problems.append(f"{k}: did more than the contract allows: {json.dumps(extra)}")
        if missing:
            problems.append(f"{k}: did less than the contract asks: {json.dumps(missing)}")
    after_root = Path(after_root)
    if contract.op == "move":
        deleted = {posixpath.basename(p): p for p in contract.expected["delete"]}
        for p in contract.expected["create"]:
            src = deleted.get(posixpath.basename(p))
            target = after_root / p
            if src and src in before and before[src]["type"] == "file" and target.is_file():
                if _sha256_bytes(target.read_bytes()) != before[src]["sha256"]:
                    problems.append(f"content: {p!r} is not the same bytes as {src!r} was")
    if contract.op == "gzip":
        for p in contract.expected["create"]:
            orig = p[:-3] if p.endswith(".gz") else None
            target = after_root / p
            if orig and orig in before and target.is_file():
                try:
                    data = gzip.decompress(target.read_bytes())
                except (OSError, EOFError) as e:
                    problems.append(f"content: {p!r} does not decompress ({e})")
                    continue
                if _sha256_bytes(data) != before[orig]["sha256"]:
                    problems.append(f"content: {p!r} does not decompress to the original {orig!r}")
    return problems
