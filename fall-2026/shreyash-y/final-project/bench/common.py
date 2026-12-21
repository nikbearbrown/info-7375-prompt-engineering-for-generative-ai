"""Small helpers shared by the test-bench servers."""

import datetime
import json
import os
import sys


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds") \
        .replace("+00:00", "Z")


def append_jsonl(path, record):
    """Append one JSON line with a single write() on an O_APPEND file, so lines from separate
    processes do not interleave."""
    if not path:
        return
    line = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)


def read_jsonl(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def log(message):
    """Servers talk MCP on stdout, so their own messages go to stderr."""
    print(message, file=sys.stderr, flush=True)
