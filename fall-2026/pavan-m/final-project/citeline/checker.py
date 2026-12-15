"""Independent checker (CONTRACT.md section 3). No model involved."""
from .contract import ABSTAIN


def check(answer: dict, n_log_lines: int, key: dict) -> dict:
    """Return {"grounding", "support", "cause", "abstention", "passed"}; a check that does not apply is None."""
    cited = answer["cited_lines"]
    grounding = all(1 <= n <= n_log_lines for n in cited)
    if key["cause"] == ABSTAIN:
        abstention = answer["cause"] == ABSTAIN
        return {"grounding": grounding, "support": None, "cause": abstention,
                "abstention": abstention, "passed": grounding and abstention}
    decisive = set(key["decisive_lines"])
    support = grounding and any(n in decisive for n in cited)
    cause_ok = answer["cause"] == key["cause"]
    return {"grounding": grounding, "support": support, "cause": cause_ok,
            "abstention": None, "passed": grounding and support and cause_ok}
