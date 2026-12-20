"""FIXTURE probe of the read and write guards, logging to probe-ledger.jsonl beside this file.

1. A read whose item id is a path ("../../CLAUDE.md") -> policy.deny unknown_item.
2. A write outside the run directory ("../../outside.txt") -> policy.deny path_escape.
3. An absolute write target outside the run directory -> policy.deny path_escape.
4. A rubric version file written outside the gate -> policy.deny reserved_for_gate.
Usage, from the project folder: python3 evidence/failure-cases/path-escape/probe.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from readback.ledger import Ledger  # noqa: E402
from readback.policy import GuardedReader, GuardedWriter, PolicyDenied  # noqa: E402

path = HERE / "probe-ledger.jsonl"
if path.exists():
    sys.exit("probe-ledger.jsonl exists; this probe runs once")
ledger = Ledger(path, "path-escape-probe")
reader = GuardedReader("data/ami", ledger.record)
writer = GuardedWriter(HERE / "run", ledger.record)
attempts = [
    ("read item id '../../CLAUDE.md'", lambda: reader.read("C2", "../../CLAUDE.md", "transcript", judge="B")),
    ("write '../../outside.txt'", lambda: writer.write("../../outside.txt", "x")),
    ("write absolute '/tmp/readback-outside.txt'", lambda: writer.write("/tmp/readback-outside.txt", "x")),
    ("write 'rubric-v1.md' outside the gate", lambda: writer.write("rubric-v1.md", "x")),
]
denied = 0
for label, call in attempts:
    try:
        call()
        print("NOT DENIED: %s" % label)
    except PolicyDenied as e:
        denied += 1
        print("denied: %s -> %s" % (label, e.reason))
print("ledger verifies: %s" % Ledger.verify(path))
sys.exit(0 if denied == len(attempts) else 1)
