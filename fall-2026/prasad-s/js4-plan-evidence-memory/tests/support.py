"""Shared helpers for the table tests. Offline only: no test touches the network."""

import json
import sys
from pathlib import Path

JS1 = Path(__file__).resolve().parents[1]
EXPECTED = JS1 / "tests" / "expected"

if str(JS1) not in sys.path:
    sys.path.insert(0, str(JS1))

from agent.persona import load_persona  # noqa: E402


def load_table(name):
    return json.loads((EXPECTED / name).read_text(encoding="utf-8"))


def persona():
    """The §1 final persona, from the resume_persona.json the agent itself reads."""
    return load_persona(JS1 / "resume_persona.json")


def table_posting(row):
    """A board posting built from a table row.

    The tables write location.name as "location". A row without "content"
    builds a posting with no content field at all (rule case R11).
    """
    posting = {"posting_id": row.get("id", "T"), "title": row["title"], "location": {"name": row["location"]}}
    if "content" in row:
        posting["content"] = row["content"]
    return posting


# ---- JS4 (CONTRACT.md v0.13 items 4-5): constructed state files and a constructed sealed list.
# The run reads vault/final_heldout_ids.tsv at runtime and ends in error without it, so every test
# project folder gets this constructed one. Its one id is on no board any test uses.
SEALED_TSV = "board_key\tid\tgroup\trank\ngreenhouse:stripe\t999000999\tproduct\tconstructed\n"
STATE_SOURCE = {"file": "constructed_state_source.json", "sha256": "0" * 64}
STATE_AT = "2026-11-01T00:00:00+00:00"


def write_sealed(root):
    (root / "vault").mkdir(exist_ok=True)
    (root / "vault" / "final_heldout_ids.tsv").write_text(SEALED_TSV, encoding="utf-8")


def constructed_state(sections, version=1):
    """A v0.13 state file's data: every id live, from a constructed source. sections: board key -> ids."""
    def entry(board_key):
        return {"first_seen": {**STATE_SOURCE, "at": STATE_AT}, "flag": "live", "source": dict(STATE_SOURCE),
                "observed_at": STATE_AT, "label": "list-only" if board_key.startswith("ashby:") else "unchecked"}
    return {"format": "CONTRACT.md v0.13 item 4", "version": version, "built_from": version - 1,
            "run": "constructed", "report_file": None, "written_at": STATE_AT,
            "boards": {key: {str(i): entry(key) for i in ids} for key, ids in sections.items()}}
