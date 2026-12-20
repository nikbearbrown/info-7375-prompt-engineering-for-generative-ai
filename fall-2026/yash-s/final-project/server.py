"""Runs the local review page on 127.0.0.1 (CONTRACT.md C11.1).

NEW, written by Claude Code on 2026-12-17.

    python3 -B server.py --offline      SIMULATED: the simulated/ records; liveness from fixtures/listings/ (C10.4)
    python3 -B server.py                the real records; an approval's liveness check (A9) uses the network:
                                        HTTPS GET to the two board hosts only, at most 14 per check
    then open http://127.0.0.1:8765/ (or --port). Ctrl-C stops it.

It listens on 127.0.0.1 only, and refuses any other address. A new random session token is made at every start,
so a form from an earlier session is refused (bad_token). The request log printed here holds no form contents.
"""
import argparse
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import app as APP
import gate as GATE
import liveness as LIVE

HERE = Path(__file__).resolve().parent


def make_server(review_app, host="127.0.0.1"):
    if host != "127.0.0.1":
        raise ValueError("the review page listens on 127.0.0.1 only (CONTRACT C11.1)")

    class Handler(BaseHTTPRequestHandler):
        def _answer(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, APP.MAX_BODY_BYTES + 1)) if method == "POST" else b""
            status, headers, data = review_app.handle(method, self.path, dict(self.headers.items()), body)
            self.send_response(status)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if method != "HEAD":
                self.wfile.write(data)

        def do_GET(self):
            self._answer("GET")

        def do_POST(self):
            self._answer("POST")

        def log_message(self, fmt, *args):
            sys.stderr.write(f"{self.command} {self.path.split('?')[0]} -> {args[1] if len(args) > 1 else ''}\n")

    return HTTPServer((host, review_app.port), Handler)


def build(root=HERE, offline=False, port=APP.DEFAULT_PORT):
    transport = LIVE.fixture_get(Path(root) / "fixtures" / "listings") if offline else LIVE.live_get()
    return APP.ReviewApp(GATE.Gate(root, simulated=offline, transport=transport), port=port)


def main(argv=None):
    ap = argparse.ArgumentParser(description="The local review page (127.0.0.1 only).")
    ap.add_argument("--offline", action="store_true", help="SIMULATED mode")
    ap.add_argument("--port", type=int, default=APP.DEFAULT_PORT)
    a = ap.parse_args(argv)
    review_app = build(HERE, a.offline, a.port)
    server = make_server(review_app)
    print(f"{'SIMULATED (offline)' if a.offline else 'REAL records'}: open http://127.0.0.1:{a.port}/  (Ctrl-C stops)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
