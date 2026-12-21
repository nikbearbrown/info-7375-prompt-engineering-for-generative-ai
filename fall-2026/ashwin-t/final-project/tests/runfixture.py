"""Copy a preserved run into a temp root, pristine, whatever the tree's demo state.

Several test classes use the real ``dev-stale-cache-01-live-06`` folder as a
fixture, because a fixture that is an actual live run is worth more than one
that was written to make tests pass.  That has a cost: the controlled failure
(CONTRACT 6) deliberately plants a change in that folder, and while the plant
is live every one of those tests sees a run whose cited span no longer matches
its recorded sha256.  ``gate.show`` then refuses, in setUp, for a reason that
has nothing to do with what is being tested.

So the copy is un-planted on the way out.  ``tracecase change-demo`` keeps the
pristine sources in ``evidence/controlled-failure/<run_id>/before/``, which is
exactly what a test needs, and overlaying them onto the copy is a read of the
real tree and a write to a temp directory -- never the reverse.

This is a test helper, not part of the system.  Nothing in ``agent/``,
``api/`` or ``tracecase/`` imports it.
"""

from __future__ import annotations

import os
import shutil
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)

CONTROLLED_FAILURE = os.path.join("evidence", "controlled-failure")
BEFORE = "before"


def pristine_sources(run_id: str, root: Optional[str] = None) -> Optional[str]:
    """The ``before/`` folder for a run, if a change is planted right now."""
    base = os.path.join(root or PROJECT_ROOT, CONTROLLED_FAILURE, run_id)
    if not os.path.exists(os.path.join(base, "plant.json")):
        return None
    before = os.path.join(base, BEFORE)
    return before if os.path.isdir(before) else None


def copy_run(source: str, destination: str, run_id: Optional[str] = None) -> str:
    """Copy a run folder, then restore any planted source files in the copy.

    ``run_id`` defaults to the source folder's own name.  The original is only
    ever read.
    """
    shutil.copytree(source, destination)
    before = pristine_sources(run_id or os.path.basename(source.rstrip(os.sep)))
    if before is None:
        return destination
    for base, _dirs, files in os.walk(before):
        for name in files:
            src = os.path.join(base, name)
            rel = os.path.relpath(src, before)
            dst = os.path.join(destination, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    return destination


def is_planted(run_id: str, root: Optional[str] = None) -> bool:
    return pristine_sources(run_id, root) is not None
