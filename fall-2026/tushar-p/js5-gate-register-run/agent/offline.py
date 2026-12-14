"""SYNTHETIC offline transport for subprocess demonstrations. It opens no socket.

A manifest JSON maps each URL to a list of per-attempt answers:
  {"label": "SYNTHETIC ...", "responses": {"<url>": [{"status": 503}, {"status": 200, "body_file": "x.json"}]}}
An answer may instead be {"hang": true}: the call blocks (simulating a DNS lookup that ignores
every timeout) so the supervisor's forced-kill path can be exercised. An unlisted URL, or more
attempts than answers, is a TransportError. Requests still pass policy and the budget first.
"""

import json
import threading
import time
from pathlib import Path

from .errors import TransportError
from .transport import Response


class OfflineTransport:
    def __init__(self, manifest_path):
        manifest_path = Path(manifest_path)
        self.base = manifest_path.parent
        self.manifest = json.loads(manifest_path.read_text())
        self.calls: list[str] = []
        self.lock = threading.Lock()

    def __call__(self, method: str, url: str, timeout: float) -> Response:
        with self.lock:
            n = sum(1 for c in self.calls if c == url)
            self.calls.append(url)
        answers = self.manifest["responses"].get(url)
        if not answers or n >= len(answers):
            raise TransportError(f"offline fixture has no answer {n + 1} for {url}")
        answer = answers[n]
        if answer.get("hang"):
            while True:
                time.sleep(3600)
        body = b""
        if "body_file" in answer:
            body = (self.base / answer["body_file"]).read_bytes()
        elif "body_json" in answer:
            body = json.dumps(answer["body_json"]).encode()
        return Response(url, answer["status"], (), body)
