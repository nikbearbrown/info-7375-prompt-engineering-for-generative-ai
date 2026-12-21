"""python -m js4 run   (one watch run, PLAN.md v2). Needs network (3 allow-listed hosts) and CLAUDE_BIN for S6/S7."""
from __future__ import annotations

import json
import sys

from . import run


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if argv[:1] != ["run"]:
        print("usage: python -m js4 run")
        return 2
    out = run.main()
    sys.stdout.buffer.write((json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
