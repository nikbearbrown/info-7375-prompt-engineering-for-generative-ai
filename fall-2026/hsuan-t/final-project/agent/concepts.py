"""The concept table for rule step 6 (D25): which tools on a résumé count as evidence of a concept
a JD asks for ("distributed systems", "machine learning").

Why it exists: before D25, step 6 counted only named tools, so a JD that required a concept passed
with 0 missing whether or not the person had it. An AI research JD that only says "deep
understanding of machine learning" would pass for Aarav, who has no ML tool at all. A concept is
hard to match by wording, but the tools that prove it are names, which code can check the same way
every run. Claude only maps the JD's wording to a name from this closed list and quotes it; code
decides with the table.
"""

import json
from pathlib import Path

TABLE_PATH = Path(__file__).resolve().parent.parent / "data" / "concept_evidence.json"


def load() -> dict[str, dict]:
    raw = json.loads(TABLE_PATH.read_text())
    return {k: v for k, v in raw.items() if not k.startswith("_")}


NAMES = frozenset(load())
