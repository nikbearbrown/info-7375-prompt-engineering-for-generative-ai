"""A step: one actionable setup instruction found in a README."""
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Step:
    id: int
    readme_line: int
    text: str                       # the README text on that line, as written
    command: Optional[str]          # None when the instruction names no runnable command
    promised_output: Optional[str] = None   # text the README says will appear, if any
    independent: bool = False       # True only if marked at the gate; default: depends on the previous step

    def to_dict(self) -> dict:
        return asdict(self)
