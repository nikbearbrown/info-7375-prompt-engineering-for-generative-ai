"""``python3 -m tracecase <command> ...`` (CONTRACT 6)."""

from __future__ import annotations

import sys

_USAGE = "usage: python3 -m tracecase change-demo <run_id> [--restore|--status]\n"


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        sys.stdout.write(_USAGE)
        return 0 if argv else 2
    command, rest = argv[0], argv[1:]
    if command == "change-demo":
        from tracecase import changedemo

        return changedemo.main(rest)
    sys.stderr.write("unknown command %r\n%s" % (command, _USAGE))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
