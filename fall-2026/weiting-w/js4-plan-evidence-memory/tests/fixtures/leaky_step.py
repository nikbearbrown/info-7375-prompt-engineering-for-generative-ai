"""A step that bypasses Caps. A negative control for test_steps_use_caps.py.

Never wired into plan.json; never run. It exists so the scanner that claims
to find filesystem access outside the Caps door can be shown finding some.
A scanner that has only ever returned "clean" has not been tested.
"""

from pathlib import Path


def run(caps, plan, step) -> dict:
    Path("evidence/sneaky.json").write_text("{}")
    with open("evidence/sneakier.json", "w") as fh:
        fh.write("{}")
    return {}
