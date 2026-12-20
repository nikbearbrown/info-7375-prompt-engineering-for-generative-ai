"""Real-browser check of the blind labeling form, on SYNTHETIC cases only (scratch tool, not part of the project).

    python3 -B browser_check.py <final-project folder>

Starts label.py's own server on 127.0.0.1 with two SYNTHETIC cases in a temporary folder, drives headless Chrome over
the DevTools protocol (stdlib WebSocket client below), submits the form the way a person would (clicking Save), and
prints the Origin and Referer headers Chrome sent and what the server answered. Chrome runs with a throwaway profile.
"""
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

PROJECT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(PROJECT / "evaluation"))
import label as LABEL  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class WS:
    def __init__(self, url):
        rest = url.split("://", 1)[1]
        hostport, path = rest.split("/", 1)
        host, port = hostport.split(":")
        self.s = socket.create_connection((host, int(port)), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        self.extra = buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0

    def _recv_exact(self, k):
        while len(self.extra) < k:
            self.extra += self.s.recv(65536)
        out, self.extra = self.extra[:k], self.extra[k:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        head = bytes([0x81])
        mask = os.urandom(4)
        n = len(data)
        head += bytes([0x80 | n]) if n < 126 else (bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536
                                                    else bytes([0x80 | 127]) + struct.pack(">Q", n))
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        msg = b""
        while True:
            b0, b1 = self._recv_exact(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._recv_exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._recv_exact(8))[0]
            msg += self._recv_exact(n)
            if b0 & 0x80:
                return json.loads(msg)

    def call(self, method, **params):
        self.n += 1
        self.send({"id": self.n, "method": method, "params": params})
        while True:
            m = self.recv()
            if m.get("id") == self.n:
                return m

    def wait_event(self, name, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            m = self.recv()
            if m.get("method") == name:
                return m
        raise TimeoutError(name)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    tmp = Path(tempfile.mkdtemp(prefix="labelcheck-", dir=os.environ.get("TMPDIR")))
    cases = {"record": "blind_cases", "set": "SYNTHETIC", "data_label": "SYNTHETIC test cases, not real postings",
             "cases": [{"case_id": f"S-0{n}", "title": f"SYNTHETIC posting {n}", "company": "SYNTHETIC",
                        "locations": ["Nowhere"], "url": f"https://synthetic.invalid/{n}",
                        "text": f"SYNTHETIC text {n}."} for n in (1, 2)]}
    (tmp / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    port = free_port()
    labeler = LABEL.Labeler(tmp / "cases.json", tmp / "labels.csv", port=port)
    seen = []
    real = labeler.handle

    def recording(method, target, headers, body=b""):
        out = real(method, target, headers, body)
        low = {k.lower(): v for k, v in headers.items()}
        seen.append((method, target, low.get("origin"), low.get("referer"), out[0]))
        return out
    labeler.handle = recording
    server = LABEL.make_server(labeler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    dport = free_port()
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={dport}", "--no-sandbox",
                               f"--user-data-dir={tmp / 'profile'}", "--no-first-run", "--no-default-browser-check",
                               "--disable-background-networking", "--disable-component-update", "--disable-sync",
                               "--disable-extensions", "--disable-default-apps", "--metrics-recording-only",
                               "--password-store=basic", "--use-mock-keychain", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/list", timeout=1).read())
                page = next(t for t in targets if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.2)
        ua = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/version", timeout=2).read())["Browser"]
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable")
        ws.call("Page.navigate", url=f"http://127.0.0.1:{port}/")
        ws.wait_event("Page.loadEventFired")
        ws.call("Runtime.evaluate", expression=(
            "document.querySelector('input[name=label][value=drop]').checked = true;"
            "document.querySelector('textarea[name=reason]').value = 'SYNTHETIC reason typed in the browser';"
            "document.querySelector('form[action=\"/label\"] button[type=submit]').click(); 'clicked'"))
        ws.wait_event("Page.loadEventFired")
        text = ws.call("Runtime.evaluate", expression="document.body.innerText")["result"]["result"]["value"]
        print("browser:", ua)
        for method, target, origin, referer, status in seen:
            print(f"  {method} {target} -> {status}   Origin: {origin!r}   Referer: {referer!r}")
        print("page after Save:", " ".join(text.split())[:160])
        saved = (tmp / "labels.csv").read_text(encoding="utf-8") if (tmp / "labels.csv").exists() else "(no file)"
        print("labels file:", saved.strip().replace("\n", " | "))
        ok = any(m == "POST" and s == 303 for m, _, _, _, s in seen) and "S-01,drop" in saved
        print("RESULT:", "browser submission SAVED" if ok else "browser submission REFUSED")
    finally:
        chrome.terminate()
        chrome.wait(timeout=10)
        server.shutdown()


if __name__ == "__main__":
    main()
