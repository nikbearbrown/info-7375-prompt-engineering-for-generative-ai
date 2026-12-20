"""Fake chat stream for free local tests of the chat panel (no Claude calls).

Run:  python3 -I web/scripts/fake-chat-server.py
Then start the dev server with REMINX_API_PROXY=http://127.0.0.1:8099
(preview config "web-fake-chat"). Simulates approval and chat. Other
dashboard calls fail on purpose.
"""
import hashlib
import http.server
import secrets
import threading
import json
import time

ANSWER = [
    "**Fake answer** for a local test.\n\n",
    "- Wise: 1,958.78 MXN\n",
    "- Western Union: 1,947.00 MXN\n\n",
    "| Option | They receive |\n|---|---|\n| Wise | 1,958.78 MXN |\n",
]


tickets = {}
lock = threading.Lock()


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        if self.path == "/v1/agent/review":
            review = json.loads(body)
            if review.get("decision") != "approve":
                return self.send_error(400)
            ticket = secrets.token_hex(16)
            with lock:
                tickets[ticket] = (review["sha256"], time.monotonic() + 120)
            payload = json.dumps({"ticket": ticket}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path != "/v1/agent/chat":
            return self.send_error(404)
        with lock:
            digest, expires = tickets.pop(self.headers.get("X-Chat-Approval"), (None, 0))
        if time.monotonic() >= expires or digest != hashlib.sha256(body).hexdigest():
            return self.send_error(403)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def send(kind, data):
            self.wfile.write(f"event: {kind}\ndata: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()

        send("tool", {"name": "compare_routes", "status": "start"})
        time.sleep(1)
        send("tool", {"name": "compare_routes", "status": "done"})
        for part in ANSWER:
            self.wfile.write(b": ping\n\n")
            send("text", {"text": part})
            time.sleep(0.7)
        send("done", {"text": "".join(ANSWER), "stop_reason": "end_turn", "passes": 2, "tools": 1,
                      "cost_usd": 0, "seconds": 4.0, "model": "fake", "request_id": "fake"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 8099), Handler).serve_forever()
