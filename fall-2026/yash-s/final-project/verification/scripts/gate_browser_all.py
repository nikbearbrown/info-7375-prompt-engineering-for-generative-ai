"""Real-browser check of every form on the review page, on a throwaway SYNTHETIC project (scratch tool).

    python3 -B gate_browser_all.py <final-project folder>

The SYNTHETIC project is the tests' own Project (tests/regression_support.py): 3 synthetic cards and a fake
board for liveness, with nothing real. The project's app.py and server.py serve it on 127.0.0.1. Headless Chrome then:
  1. approves card 1 from its card page
  2. refuses card 2 from its card page
  3. a page on ANOTHER local port posts a pause form to the gate, with the right token (refused: bad_origin)
  4. a data: page posts the same form (refused: Origin null)
  5. revokes card 3 (approved through the harness first) from the shortlist page
  6. pauses from the dashboard
The script prints the Origin Chrome sent and the gate's answer for each POST, then what is on disk.
"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import browser_check as BC     # the WebSocket client, free_port and CHROME (argv[1] is the project folder)

PROJECT = BC.PROJECT
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "tests"))
import socket                                   # noqa: E402
_saved = {n: getattr(socket.socket, n) for n in ("connect", "connect_ex")}
_saved_mod = {n: getattr(socket, n) for n in ("create_connection", "getaddrinfo")}
import app as APP                               # noqa: E402
import pause as PAUSE                           # noqa: E402
import server as SERVER                         # noqa: E402
from regression_support import Project          # noqa: E402
from gate_harness import APPROVER               # noqa: E402
# the harness blocks sockets in this process (tests/netguard); this scratch tool must reach Chrome's local
# debugging port, so it puts them back. The sandbox-exec profile still allows localhost only.
for _n, _f in _saved.items():
    setattr(socket.socket, _n, _f)
for _n, _f in _saved_mod.items():
    setattr(socket, _n, _f)

REASON = "SYNTHETIC browser check: my own words about this card."


def main():
    tmp = Path(tempfile.mkdtemp(prefix="gateall-", dir=os.environ.get("TMPDIR")))
    p = Project(tmp, cards=3)
    seeded = p.submit(p.view_card(3), "approve", REASON)     # through the harness, so a revoke form exists
    print("seeded: card 3 approved through the test harness ->", seeded)
    port = BC.free_port()
    review = APP.ReviewApp(p.gate, port=port)
    seen = []
    real = review.handle

    def recording(method, target, headers, body=b""):
        out = real(method, target, headers, body)
        low = {k.lower(): v for k, v in headers.items()}
        seen.append((method, target.split("?")[0], low.get("origin"), out[0], out[1].get("Referrer-Policy")))
        return out
    review.handle = recording
    server = SERVER.make_server(review)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    attack_form = (f"<!doctype html><form method=post action='{base}/pause'>"
                   f"<input type=hidden name=token value='{review.session_token}'>"
                   f"<input name=by value='{APPROVER}'><input name=reason value='SYNTHETIC: a page elsewhere'>"
                   f"<button type=submit>go</button></form>")

    class Other(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            data = attack_form.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    other = http.server.HTTPServer(("127.0.0.1", BC.free_port()), Other)
    threading.Thread(target=other.serve_forever, daemon=True).start()

    dport = BC.free_port()
    chrome = subprocess.Popen([BC.CHROME, "--headless=new", f"--remote-debugging-port={dport}", "--no-sandbox",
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
        ws = BC.WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable")

        def go(url):
            ws.call("Page.navigate", url=url)
            ws.wait_event("Page.loadEventFired")

        def run(js):
            out = ws.call("Runtime.evaluate", expression=js)
            if "exceptionDetails" in out.get("result", {}):
                return "NO FORM on the page (the script could not fill it)"
            ws.wait_event("Page.loadEventFired")
            text = ws.call("Runtime.evaluate", expression="document.body.innerText")["result"]["result"]["value"]
            words = " ".join(text.split())
            i = words.find("Result:")
            return words[i:i + 60] if i >= 0 else words[:120]

        def card(n):
            return f"{base}/card?" + urllib.parse.urlencode({"proposal_id": p.proposal_id, "key": p.keys[n]})

        def decide(n, word):
            go(card(n))
            return run(f"document.querySelector('input[name=decision][value={word}]').checked = true;"
                       f"document.querySelector('form[action=\"/decide\"] textarea[name=reason]').value = {json.dumps(REASON)};"
                       f"document.querySelector('form[action=\"/decide\"] input[name=approver]').value = {json.dumps(APPROVER)};"
                       "document.querySelector('form[action=\"/decide\"] button[type=submit]').click(); 'ok'")

        steps = []
        steps.append(("1 approve card 1 (card page)", decide(1, "approve")))
        steps.append(("2 refuse card 2 (card page)", decide(2, "refuse")))
        go(f"http://127.0.0.1:{other.server_address[1]}/")
        steps.append(("3 pause from a page on another port", run("document.querySelector('button').click(); 'ok'")))
        go("data:text/html;charset=utf-8," + urllib.parse.quote(attack_form))
        steps.append(("4 pause from a data: page", run("document.querySelector('button').click(); 'ok'")))
        go(f"{base}/shortlist")
        steps.append(("5 revoke card 3 (shortlist page)", run(
            "const f = [...document.querySelectorAll('form[action=\"/revoke\"]')]"
            f".find(x => x.querySelector('input[name=posting_key]').value === {json.dumps(p.keys[3])});"
            f"f.querySelector('input[name=reason]').value = {json.dumps(REASON)};"
            f"f.querySelector('input[name=approver]').value = {json.dumps(APPROVER)};"
            "f.querySelector('button[type=submit]').click(); 'ok'")))
        go(f"{base}/")
        steps.append(("6 pause (dashboard)", run(
            f"document.querySelector('form[action=\"/pause\"] input[name=by]').value = {json.dumps(APPROVER)};"
            "document.querySelector('form[action=\"/pause\"] input[name=reason]').value = 'SYNTHETIC browser check';"
            "document.querySelector('form[action=\"/pause\"] button[type=submit]').click(); 'ok'")))
        posts = [s for s in seen if s[0] == "POST"]
        policies = sorted({s[4] for s in seen if s[0] == "GET" and s[4]})
        print("Referrer-Policy on the review pages:", policies)
        it = iter(posts)
        for name, answer in steps:
            if answer.startswith("NO FORM"):
                print(f"  {name:40s} {answer}")
                continue
            _, target, origin, status, _ = next(it)
            print(f"  {name:40s} POST {target:8s} Origin {origin!r:32s} -> {status}  {answer}")
        if len(posts) != len(steps):
            print("  (POSTs seen:", len(posts), "steps:", len(steps), ")")
        doc = p.gate.current_shortlist()
        decisions = [(x["decision"], x["posting_key"]) for x in p.log_lines() if x["event"] == "decision"]
        refused = [(x["action"], x["reason_code"]) for x in p.log_lines() if x["event"] == "refused"]
        print("on disk: decisions", decisions)
        print("         shortlist", [e["key"] for e in doc["entries"]], "removed", [(r["key"], r["by"]) for r in doc["removed"]])
        print("         refusals logged by the gate", refused)
        print("         pause state", PAUSE.state(p.root)[0], "| keys", p.keys)
    finally:
        chrome.terminate()
        chrome.wait(timeout=10)
        server.shutdown()
        other.shutdown()


if __name__ == "__main__":
    main()
