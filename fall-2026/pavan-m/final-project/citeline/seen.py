"""The seen check (CONTRACT_V2 section 4): every cited line must be one the MCP server returned."""


def check_seen(answer: dict, seen) -> bool:
    return set(answer["cited_lines"]) <= set(seen)
