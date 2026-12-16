"""Prompt contract: parse and validate a model answer (CONTRACT.md section 2)."""
import json

CATEGORIES = ("db_slow", "bad_config", "dependency_failure", "resource_exhaustion", "insufficient_evidence")
ABSTAIN = "insufficient_evidence"
MAX_CITED = 5
KEYS = {"cause", "cited_lines", "reason"}


class ContractError(ValueError):
    """The answer breaks the prompt contract."""


def _strip_one_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```") and t.endswith("```") and t.count("```") == 2:
        t = t[3:-3]
        first, _, rest = t.partition("\n")
        t = rest if first.strip() in ("", "json") else t
    return t.strip()


def parse_answer(text: str) -> dict:
    """Return {"cause", "cited_lines", "reason"} or raise ContractError."""
    try:
        obj = json.loads(_strip_one_fence(text))
    except (json.JSONDecodeError, TypeError) as e:
        raise ContractError(f"not JSON: {e}")
    if not isinstance(obj, dict):
        raise ContractError("not a JSON object")
    if set(obj) != KEYS:
        raise ContractError(f"keys must be exactly {sorted(KEYS)}, got {sorted(obj)}")
    cause, lines, reason = obj["cause"], obj["cited_lines"], obj["reason"]
    if cause not in CATEGORIES:
        raise ContractError(f"unknown cause {cause!r}")
    if not isinstance(lines, list) or not all(type(n) is int for n in lines):
        raise ContractError("cited_lines must be a list of whole numbers")
    if len(lines) > MAX_CITED:
        raise ContractError(f"more than {MAX_CITED} cited lines")
    if not lines and cause != ABSTAIN:
        raise ContractError("a real cause must cite at least one line")
    if not isinstance(reason, str) or not reason.strip():
        raise ContractError("reason must be a non-empty string")
    return {"cause": cause, "cited_lines": lines, "reason": reason}
