"""A receipt: what actually happened when one README step ran."""
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Receipt:
    command: str
    readme_line: Optional[int]
    exit_code: int
    stdout: str
    stderr: str
    duration_s: float
    timed_out: bool
    output_truncated: bool

    @property
    def output(self) -> str:
        return self.stdout + "\n" + self.stderr

    def to_dict(self) -> dict:
        return asdict(self)
