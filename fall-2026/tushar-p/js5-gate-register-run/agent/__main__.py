"""JS4: `python -m agent` no longer runs the inherited JS3 loop.

The JS3 CLI wrote <out>/state.json without the output-root lock. PLAN.md v0.2 section 4
allows no unsupervised entry point to write in JS4's output root, so this entry point only
explains what to run instead. The JS3 loop module (agent/loop.py) is kept unchanged for its
inherited tests; nothing in JS4 calls it.
"""

import sys

MESSAGE = """JS4 runs only under the supervisor, which holds the output-root lock:
  python -m agent.supervisor import --source ../js3-filter-tool-score/evidence/runs/live-text-1
  python -m agent.supervisor live --config config/boards.json
The inherited JS3 CLI (python -m agent --config ...) is disabled in JS4."""


def main(argv=None) -> int:
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
