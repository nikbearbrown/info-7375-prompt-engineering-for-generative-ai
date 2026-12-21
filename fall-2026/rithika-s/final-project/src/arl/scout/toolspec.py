"""The permission table (contract sections 3 and 4), in a module with no imports so that
the dispatcher and the untrusted-content scanner can both use it without a cycle."""

from __future__ import annotations

POLICY: dict[str, str] = {
    "bm25_search": "read",
    "dense_search": "read",
    "hybrid_search": "read",
    "read_passage": "read",
    "write_brief": "gated_write",
}
SEARCH_TOOLS = ("bm25_search", "dense_search", "hybrid_search")

# Which corpus tier a run used, read from the dense retriever's label (the labels are
# set in arl.scout.tools; a test checks they agree). Used only to describe a run.
TIER_FIXTURE = "fixture (synthetic; dense_search is the dense-standin hashing stand-in)"
TIER_MINI = "mini (MS MARCO dev/small; dense_search is bge-small)"
TIER_BY_DENSE_LABEL: dict[str, str] = {"dense-standin": TIER_FIXTURE, "bge-small": TIER_MINI}


class ToolSet(dict):
    """A tools dict that also says which corpus tier it serves (used only to describe runs)."""

    def __init__(self, tools: dict, tier: str) -> None:
        super().__init__(tools)
        self.tier = tier
