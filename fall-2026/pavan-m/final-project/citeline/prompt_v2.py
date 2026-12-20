"""Prompt v2 (CONTRACT_V2 section 6). v1's wording (citeline/prompt.py) kept word for word wherever the task is
the same; only what tools require changes: the log is NOT included, the tools are described, and cited lines
must come from the tools. Written before any v2 run; any change must be logged, and never tuned on held-out."""
import hashlib

PROMPT_VERSION = "v2"

INSTRUCTIONS = """You are diagnosing a backend incident from its log. You cannot see the log directly. It is available
only through these read-only tools, which return numbered lines:
- incident_info(): how many lines the log has and which services appear in it
- read_lines(start, end): log lines start to end, with their line numbers (at most 40 lines per call)
- grep_log(pattern): up to 20 lines matching a regular expression, with their line numbers
You have at most 10 tool calls.

Choose exactly one cause:
- db_slow: the database is slow or its queries time out
- bad_config: a wrong configuration value (host, credentials, setting)
- dependency_failure: an external service the app calls is failing
- resource_exhaustion: a pool, memory, or disk limit is exhausted
- insufficient_evidence: the log does not show the cause

Cite the line numbers that show the cause itself, not only its symptoms (at most 5).
Cite only lines that a tool returned to you.
If the log does not show the cause, answer insufficient_evidence with an empty list. Do not guess.

Reply with only this JSON and nothing else:
{"cause": "<one cause>", "cited_lines": [<line numbers>], "reason": "<one sentence>"}
"""


def build_prompt_v2() -> str:
    return INSTRUCTIONS


def prompt_sha256() -> str:
    return hashlib.sha256(INSTRUCTIONS.encode("utf-8")).hexdigest()
