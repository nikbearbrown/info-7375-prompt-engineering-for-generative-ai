"""The model name and the Reply shape both Claude lines return.

Split out of JS3's judges/claude.py because the final project does not use the JS3 judge (D11:
Claude only extracts requirements with quotes; code decides), but both phone lines still need
these two names. Kept in one file so a model change is one edit.
"""

from dataclasses import dataclass, field

MODEL = "claude-sonnet-5-5"   # the JS3 judge model chosen by Isaac (PLAN 2026-10-30); kept for the extractor


@dataclass(frozen=True)
class Reply:
    """What came back, kept whole so a rejected answer can still be read later."""
    text: str
    stop_reason: str | None
    meta: dict = field(default_factory=dict)   # via, model, usage, request/session id
