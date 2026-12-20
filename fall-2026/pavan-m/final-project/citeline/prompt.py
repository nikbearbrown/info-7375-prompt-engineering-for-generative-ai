"""The prompt sent to the model (the prompt contract, CONTRACT.md section 2).
Written before any incident existed; any change must be logged, and never tuned on held-out incidents."""
import hashlib

PROMPT_VERSION = "v1"

INSTRUCTIONS = """You are diagnosing a backend incident from its log. The log lines are numbered.

Choose exactly one cause:
- db_slow: the database is slow or its queries time out
- bad_config: a wrong configuration value (host, credentials, setting)
- dependency_failure: an external service the app calls is failing
- resource_exhaustion: a pool, memory, or disk limit is exhausted
- insufficient_evidence: the log does not show the cause

Cite the line numbers that show the cause itself, not only its symptoms (at most 5).
If the log does not show the cause, answer insufficient_evidence with an empty list. Do not guess.

Reply with only this JSON and nothing else:
{"cause": "<one cause>", "cited_lines": [<line numbers>], "reason": "<one sentence>"}

LOG:
"""


def build_prompt(log_text: str) -> str:
    lines = log_text.splitlines()
    return INSTRUCTIONS + "\n".join(f"{i}: {line}" for i, line in enumerate(lines, 1)) + "\n"


def prompt_sha256() -> str:
    return hashlib.sha256(INSTRUCTIONS.encode("utf-8")).hexdigest()
