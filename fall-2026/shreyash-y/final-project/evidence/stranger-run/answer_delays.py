"""How soon after each request was made did its answer come? Reads a run's state folder.

  python3 evidence/stranger-run/answer_delays.py STATE_FOLDER

Written by Claude Code on 2026-12-20, after the stranger run showed that a line typed ahead at the
review terminal answers the next request within a second of its appearing. An answer that came
seconds after its request could have been read first; one within about a second could not. This
shows only the timing: it cannot show who typed, or what they read.
"""

import datetime
import glob
import json
import os
import sys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    rows = []
    for path in glob.glob(os.path.join(argv[0], "gate*", "**", "answer.json"), recursive=True):
        request_path = os.path.join(os.path.dirname(path), "request.json")
        if not os.path.exists(request_path):
            continue
        with open(path, encoding="utf-8") as f:
            answer = json.load(f)
        with open(request_path, encoding="utf-8") as f:
            request = json.load(f)
        rows.append((request["created"], answer.get("answer"), answer.get("by"), answer.get("method"),
                     answer["answered"] - request["created"]))
    seen = set()
    for created, what, by, method, delay in sorted(rows):
        key = (round(created, 3), what)
        if key in seen:        # a deferred request is kept in gate-archive and its folder reused
            continue
        seen.add(key)
        when = datetime.datetime.fromtimestamp(created, datetime.timezone.utc).strftime("%H:%M:%SZ")
        print(f"request made {when}: {what} by {by} ({method}), {delay:.2f} s later")
    if not rows:
        print("no answered requests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
