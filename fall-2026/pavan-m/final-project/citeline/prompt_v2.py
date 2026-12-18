"""Prompt v2 (CONTRACT_V2 section 6): same task and answer format as v1, but the log is NOT included.
Claude must look the log up with the three read-only MCP tools."""
import hashlib

PROMPT_VERSION = "v2"

PROMPT_V2 = """You are helping a backend engineer who is on call during an incident.
One incident log is available to you ONLY through these read-only tools:
- incident_info(): how many lines the log has and which services appear in it
- read_lines(start, end): log lines start..end with their line numbers (at most 40 lines per call)
- grep_log(pattern): up to 20 lines matching a regular expression, with their line numbers
You have at most 10 tool calls. You cannot open files, run commands or browse.

Find the most likely root cause. The loudest errors are often only symptoms, such as a gateway
reporting that an upstream service failed. Look for the line that shows WHY things failed.

Choose exactly one cause:
- db_slow: the database itself is slow or blocked (locks, statement timeouts, slow queries)
- bad_config: a configuration error, such as a wrong host name or a wrong password
- dependency_failure: an external dependency the api calls (such as payments) fails or is slow
- resource_exhaustion: a resource ran out, such as the database connection pool
- insufficient_evidence: the log does not contain a line that shows the cause

Cite only line numbers that a tool returned to you, at most 5, including at least one line that shows
the cause itself, not only its symptoms. With insufficient_evidence, cited_lines may be empty.

Reply with ONLY this JSON object and nothing else:
{"cause": "<one cause>", "cited_lines": [<line numbers>], "reason": "<one sentence>"}
"""


def build_prompt_v2() -> str:
    return PROMPT_V2


def prompt_sha256() -> str:
    return hashlib.sha256(PROMPT_V2.encode("utf-8")).hexdigest()
