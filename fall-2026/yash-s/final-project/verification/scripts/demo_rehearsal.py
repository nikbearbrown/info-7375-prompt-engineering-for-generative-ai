"""Rehearse DEMO-SCRIPT.md in a real (headless) browser, in a scratch copy. Not part of the system.

WRITTEN BY CLAUDE CODE on 2026-12-19, so that the demo script describes only steps that were seen to work.

    python3 -B verification/scripts/demo_rehearsal.py        (from the final-project folder)

It reads DEMO-SCRIPT.md and runs its three bash blocks exactly as written (the copy, the one-byte change, the
restore), and checks that every other command it runs appears in DEMO-SCRIPT.md word for word. In between, headless
Chrome opens the pages and submits the card forms the way a person would. The approval it submits is a REHEARSAL in
the scratch copy, with a reason that says so; it is not a decision. (2026-12-19, later: after the restore it also
submits the script's recovery decision, needs_advice, and checks that it is recorded and adds nothing.) The agent and the server run with outbound
network denied. Everything is written under /tmp/fp-demo (which must not exist) and /tmp/fp-demo-raw.bak, and both
are deleted at the end. Needs Google Chrome and macOS's sandbox-exec. Exit 0 only if every expected result is seen.
"""
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.argv[1:] = [str(PROJECT)]        # browser_check reads a project folder from argv when it is imported
import browser_check as BC  # noqa: E402  (the WebSocket client, free_port and CHROME)

REPO_ROOT = PROJECT.parent.parent.parent
DEMO = Path("/tmp/fp-demo")
SB = '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": "/tmp"}
BASE = "http://127.0.0.1:8765"
APPROVE_KEY, CHANGE_KEY = "anthropic:4952051008", "anthropic:5364804008"
REASON = "REHEARSAL by Claude Code of DEMO-SCRIPT.md in a scratch copy; not a decision by anyone"
COMMANDS = {"agent": "python3 -B agent.py --offline --run-id demo-1",
            "server": "python3 -B server.py --offline",
            "reread": "python3 -B evaluation/evaluate.py --reread evaluation/results/heldout.json --print-only"}
results = []


def say(*a):
    print(*a, flush=True)


def expect(what, ok, detail=""):
    results.append(ok)
    say(("OK      " if ok else "FAILED  ") + what + (f": {detail}" if detail else ""))


def sh(block, cwd):
    say(f"$ (in {cwd})\n" + block)
    p = subprocess.run(["/bin/sh", "-c", block], cwd=cwd, env=ENV, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if out:
        say(out)
    return p.returncode, out


def main():
    script = (PROJECT / "DEMO-SCRIPT.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```bash\n(.*?)```", script, flags=re.S)
    expect("DEMO-SCRIPT.md has the three bash blocks (copy, change, restore)", len(blocks) == 3, f"{len(blocks)} found")
    for name, cmd in COMMANDS.items():
        expect(f"the {name} command appears in DEMO-SCRIPT.md as written", f"`{cmd}`" in script, cmd)
    if not all(results) or DEMO.exists():
        expect("/tmp/fp-demo does not exist yet", not DEMO.exists())
        return 1

    code, _ = sh(blocks[0].replace("cd /tmp/fp-demo\n", ""), REPO_ROOT)
    expect("block 1 (the fresh copy) ran", code == 0 and (DEMO / "agent.py").exists())
    p = subprocess.run(["sandbox-exec", "-p", SB, *COMMANDS["agent"].split()], cwd=DEMO, env=ENV,
                       capture_output=True, text=True)
    say("$ " + COMMANDS["agent"] + "\n" + p.stdout.strip())
    expect("the agent finished with 2 of 14 requests", "FINISHED  run demo-1  requests 2 of 14" in p.stdout)
    expect("its counts", '"evaluated": 76' in p.stdout and '"proposed": 36' in p.stdout and '"skipped": 39' in p.stdout
           and '"escalated": 1' in p.stdout and '"in_batch_1": 10' in p.stdout)

    server = subprocess.Popen(["sandbox-exec", "-p", SB, *COMMANDS["server"].split()], cwd=DEMO, env=ENV,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    dport = BC.free_port()
    profile = Path(subprocess.check_output(["mktemp", "-d"], text=True).strip())
    chrome = subprocess.Popen([BC.CHROME, "--headless=new", f"--remote-debugging-port={dport}", "--no-sandbox",
                               f"--user-data-dir={profile / 'profile'}", "--no-first-run", "--no-default-browser-check",
                               "--disable-background-networking", "--disable-component-update", "--disable-sync",
                               "--disable-extensions", "--disable-default-apps", "--metrics-recording-only",
                               "--password-store=basic", "--use-mock-keychain", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(BASE + "/", timeout=1).read()
                targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/list", timeout=1).read())
                page = next(t for t in targets if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.2)
        version = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/version", timeout=2).read())
        say("browser:", version.get("Browser"), "(headless, throwaway profile)")
        ws = BC.WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable")

        def go(url):
            ws.call("Page.navigate", url=url)
            ws.wait_event("Page.loadEventFired")
            return " ".join(ws.call("Runtime.evaluate", expression="document.body.innerText")["result"]["result"]["value"].split())

        def submit_approve(decision="approve"):
            js = (f"document.querySelector('input[name=decision][value={decision}]').checked = true;"
                  f"document.querySelector('form[action=\"/decide\"] textarea[name=reason]').value = {json.dumps(REASON)};"
                  "document.querySelector('form[action=\"/decide\"] input[name=approver]').value = 'Yash Saraf';"
                  "document.querySelector('form[action=\"/decide\"] button[type=submit]').click(); 'ok'")
            ws.call("Runtime.evaluate", expression=js)
            ws.wait_event("Page.loadEventFired")
            return " ".join(ws.call("Runtime.evaluate", expression="document.body.innerText")["result"]["result"]["value"].split())

        def card_url(key):
            return f"{BASE}/card?" + urllib.parse.urlencode({"proposal_id": "prop-demo-1", "key": key})

        def card_hash(text):
            m = re.search(r"Card hash: ([0-9a-f]{12})", text)
            return m.group(1) if m else None

        t = go(BASE + "/")
        expect("the dashboard says SIMULATED and lists prop-demo-1 and prop-cf-1",
               "SIMULATED: offline mode" in t and "prop-demo-1" in t and "prop-cf-1" in t)
        t = go(BASE + "/proposal?id=prop-demo-1")
        expect("the proposal lists both demo postings", "Research Engineer, RL Engineering" in t
               and "Machine Learning Infrastructure Engineer, Safeguards Research" in t)
        t = go(card_url(APPROVE_KEY))
        h1 = card_hash(t)
        expect("the first card shows its hash, the full text and the evidence", bool(h1) and "never shortened" in t
               and "raw SHA-256" in t, h1)
        t = submit_approve()
        expect("approve with a reason: added to the SIMULATED shortlist", "Result: added" in t, t[t.find("Result:"):][:120])
        t = go(BASE + "/shortlist")
        expect("the shortlist shows the entry with its card hash", APPROVE_KEY in t and h1 in t)

        t = go(card_url(CHANGE_KEY))
        h2 = card_hash(t)
        expect("the second card shows its hash", bool(h2), h2)
        code, out = sh(blocks[1], DEMO)
        expect("block 2 (the one-byte change) ran, and cmp counts 1 changed byte", code == 0 and out.splitlines()[-1].strip() == "1")
        t = submit_approve()
        expect("approve on the same page: refused, card_changed", "Result: refused" in t and "card_changed" in t,
               t[t.find("Result:"):][:160])
        code, _ = sh(blocks[2], DEMO)
        expect("block 3 (the restore) ran", code == 0)
        t = go(card_url(CHANGE_KEY))
        expect("the card shows the same hash again", card_hash(t) == h2, card_hash(t))
        t = submit_approve("needs_advice")
        expect("the recovery: needs_advice on the restored card is recorded",
               "Result: recorded" in t and "decisions/prop-demo-1/" in t, t[t.find("Result:"):][:140])
        t = go(BASE + "/shortlist")
        expect("the shortlist still holds only the first entry", APPROVE_KEY in t and CHANGE_KEY not in t)
    finally:
        chrome.terminate()
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(profile, ignore_errors=True)

    p = subprocess.run(["sandbox-exec", "-p", SB, *COMMANDS["reread"].split()], cwd=DEMO, env=ENV,
                       capture_output=True, text=True)
    say("$ " + COMMANDS["reread"] + "\n" + "\n".join(p.stdout.splitlines()[:6]))
    expect("the re-read: 21 of 30, misses not measurable, wrong keeps 2 of 8",
           "agreements: 21 of 30" in p.stdout and "not measurable" in p.stdout and "2 of 8" in p.stdout)

    shutil.rmtree(DEMO)
    Path("/tmp/fp-demo-raw.bak").unlink()
    say("deleted /tmp/fp-demo and /tmp/fp-demo-raw.bak")
    say(f"\n{sum(results)} of {len(results)} expected results seen")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
