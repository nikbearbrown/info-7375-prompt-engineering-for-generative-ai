"""Prompt contract: parse and validate a model answer (CONTRACT.md section 2). STUB."""
CATEGORIES = ("db_slow", "bad_config", "dependency_failure", "resource_exhaustion", "insufficient_evidence")
ABSTAIN = "insufficient_evidence"
MAX_CITED = 5


class ContractError(ValueError):
    """The answer breaks the prompt contract."""


def parse_answer(text: str) -> dict:
    """Return {"cause", "cited_lines", "reason"} or raise ContractError."""
    raise NotImplementedError
