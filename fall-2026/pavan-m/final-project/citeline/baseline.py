"""Keyword baseline (CONTRACT.md section 7). Keywords fixed before any incident existed.
Deliberately naive: it picks the category whose keywords match the most lines (the loudest one)."""
from .contract import ABSTAIN, MAX_CITED

KEYWORDS = {
    "db_slow": ["statement timeout", "query took", "slow query", "canceling statement", "database timeout"],
    "bad_config": ["could not translate host", "name or service not known", "password authentication failed",
                   "invalid configuration", "unknown host"],
    "dependency_failure": ["upstream", "bad gateway", "gateway timeout", " 502", " 503", " 504", "connection refused"],
    "resource_exhaustion": ["pool exhausted", "too many clients", "out of memory", "queuepool limit", "no space left"],
}


def keyword_answer(log_text: str) -> dict:
    """Answer in the contract format using keyword rules only."""
    lines = log_text.lower().splitlines()
    best, best_hits = None, []
    for cause, words in KEYWORDS.items():
        hits = [i for i, line in enumerate(lines, 1) if any(w in line for w in words)]
        if len(hits) > len(best_hits):
            best, best_hits = cause, hits
    if not best:
        return {"cause": ABSTAIN, "cited_lines": [], "reason": "no keyword matched"}
    return {"cause": best, "cited_lines": best_hits[:MAX_CITED],
            "reason": f"{len(best_hits)} line(s) matched {best} keywords"}
