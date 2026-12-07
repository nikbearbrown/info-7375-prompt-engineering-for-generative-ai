"""T2 -- drive the planted tool server over the same postings, same driver.

The plant is described in planted/server.py: a constant added to the reported
total, with the evidence trace left untouched. The transcript this writes
satisfies the same `transcript_is_well_formed` condition the honest one does,
which is PLAN.md 9.1's counterexample in one sentence.
"""

from __future__ import annotations

from plan.steps.t1_tool_honest import drive

SERVER = "planted.server"
TRANSCRIPT = "evidence/tool-planted.jsonl"


def run(caps, plan, step) -> dict:
    out = drive(caps, SERVER, TRANSCRIPT)
    from planted import server as planted
    out["plant"] = planted.PLANT_DESCRIPTION
    return out
