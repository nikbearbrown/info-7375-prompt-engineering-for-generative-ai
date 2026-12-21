"""The five exit codes of a Scout run (contract section 7)."""

from __future__ import annotations

from enum import Enum


class ExitCode(str, Enum):
    """Every run ends with exactly one of these."""

    EVIDENCE_SUFFICIENT = "EVIDENCE_SUFFICIENT"
    ABSTAIN_BUDGET = "ABSTAIN_BUDGET"
    ABSTAIN_NO_EVIDENCE = "ABSTAIN_NO_EVIDENCE"
    REFUSED = "REFUSED"
    ERROR = "ERROR"
