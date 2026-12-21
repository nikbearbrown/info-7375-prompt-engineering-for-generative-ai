"""Shared grading helpers for the evals. Pure functions, no API calls.

The number check itself is in reminx_agent/grounding.py, because the agent loop uses it too.
"""

from __future__ import annotations

from reminx_agent.grounding import unmatched
from reminx_agent.loop import Answer


def unmatched_numbers(ans: Answer, question: str) -> list[str]:
    """Numbers in the answer (including marked whole amounts and percentages) not found in any tool result
    of this answer, in its tool error text, or in the question."""
    return unmatched(ans.text,
                     results=[c.result for c in ans.tool_calls if not c.is_error],
                     error_texts=[c.result for c in ans.tool_calls if c.is_error],
                     other_texts=[question])
