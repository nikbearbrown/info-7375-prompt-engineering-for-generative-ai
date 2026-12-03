"""Thin interface to the JS3 filter v1.1 (copied into agent/js3/; see PROVENANCE.md).

A raw provider posting is mapped to the filter's input by the copied JS3
parser, so the filter sees exactly what it saw in JS3.
"""

import json

from agent.js3 import job_filter, parsers


def evaluate(posting, provider):
    """Return {"verdict", "score", "claims"} for one posting."""
    if provider not in parsers.PARSERS:
        raise ValueError(f"unknown provider: {provider!r}")
    body = json.dumps({"jobs": [posting]}).encode("utf-8")
    parsed, unlisted = parsers.PARSERS[provider](body, include_description=True)
    if unlisted:
        raise ValueError("the posting is not listed (isListed is false)")
    result = job_filter.evaluate(parsed[0])
    return {"verdict": result["verdict"], "score": result["score"], "claims": result["claims"]}
