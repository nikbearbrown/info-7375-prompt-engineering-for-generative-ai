"""Run gate.py's own main() with the given arguments, and passively record every outgoing request.

Why: gate.py makes the P7 liveness requests through JS4's live_get, which enforces the path allow-list,
GET only, HTTPS on port 443 and no redirects, but records only a request count. This wrapper adds an
independent observer so the requests themselves are evidence.

How: a Python audit hook (sys.addaudithook) writes one JSON line per audit event of interest to
requests.jsonl in this folder. Audit hooks only observe; this one never raises, so it cannot change
what the gate does. It records the URL and method urllib was asked to fetch, the host, port and
connection class http.client connected with, the request line actually sent, and the socket address.
It does not record headers or bodies.

Standard library only. Written by Claude Code on 2026-12-12 for the supervised gate apply.

    PYTHONDONTWRITEBYTECODE=1 python3 observe_and_run.py apply --proposal prop-js5-live-2026-12-12 --live
"""
import json
import os
import runpy
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
JS5 = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "requests.jsonl")


def _write(rec):
    rec["t"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def hook(event, args):
    try:
        if event == "urllib.Request":
            _write({"event": event, "url": args[0], "method": args[3]})
        elif event == "http.client.connect":
            _write({"event": event, "class": type(args[0]).__name__, "host": args[1], "port": args[2]})
        elif event == "http.client.send":
            data = args[1]
            if isinstance(data, (bytes, bytearray, memoryview)):
                first = bytes(data[:300]).split(b"\r\n", 1)[0].decode("latin-1")
                if first.endswith(("HTTP/1.1", "HTTP/1.0")):          # the request line, not a body chunk
                    _write({"event": event, "request_line": first})
        elif event == "socket.connect":
            addr = args[1]
            _write({"event": event, "address": list(addr) if isinstance(addr, tuple) else str(addr)})
    except Exception:                                                # an observer must never change the run
        pass


if __name__ == "__main__":
    sys.addaudithook(hook)
    sys.path.insert(0, JS5)                                          # gate.py imports pause, fingerprint, reuse
    sys.argv = [os.path.join(JS5, "gate.py")] + sys.argv[1:]
    runpy.run_path(os.path.join(JS5, "gate.py"), run_name="__main__")
