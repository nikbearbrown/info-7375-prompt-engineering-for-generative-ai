"""The controlled failure, packet/pre-mortem.md steps 2-7 (scratch driver, not part of the project).

    python3 -B cf_run.py <final-project folder>

Run by Claude Code at Yash's instruction (2026-12-19), in the project folder, SIMULATED (offline) only. Step 1 (the
agent run) is done before this script. The script starts the project's own review server (server.py --offline, inside
a network-denying sandbox), drives headless Chrome over the DevTools protocol to show the card and submit the form,
and runs independent_check.py (also sandboxed) for the snapshot and the two checks. It never makes the recovery
decision: that is Yash's. Everything it prints is the transcript.
"""
import datetime
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0], sys.argv[1]]
import browser_check as BC  # noqa: E402  (the WebSocket client, free_port and CHROME)

ROOT = Path(sys.argv[1]).resolve()
STORE = ROOT / "simulated"
OUT = STORE / "controlled-failure"
SB = '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
PY = "/usr/bin/python3"
APPROVER = "Yash Saraf"
REASON = ("Controlled failure, packet/pre-mortem.md step 5: approve submitted by Claude Code at Yash's instruction on "
          "2026-12-19 (SIMULATED). One character of this posting's title was changed after the card was shown; "
          "expected refusal: card_changed.")


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(*a):
    print(f"[{now()}]", *a, flush=True)


def check(*args):
    p = subprocess.run(["sandbox-exec", "-p", SB, PY, "-B", "independent_check.py", *args], cwd=ROOT,
                       capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    say("$ python3 -B independent_check.py " + " ".join(args))
    print(p.stdout + p.stderr + f"(exit {p.returncode})", flush=True)
    return p.returncode


def main():
    prop_file = STORE / "proposals" / "prop-cf-1.json"
    prop = json.loads(prop_file.read_text(encoding="utf-8"))
    batch1 = prop["items"][:10]
    item = next(i for i in batch1 if i["key"].startswith("anthropic:"))
    say("proposal", prop["proposal_id"], "| batch 1 =", len(batch1), "items | chosen: the first Anthropic item in batch 1:",
        item["key"])
    cards_dir = STORE / "cards" / prop["proposal_id"]
    assert not (ROOT / "local-only" / "cf-before.json").exists(), "a snapshot already exists"

    port = BC.free_port()
    server = subprocess.Popen(["sandbox-exec", "-p", SB, PY, "-B", "server.py", "--offline", "--port", str(port)],
                              cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/", timeout=1).read()
            break
        except Exception:
            time.sleep(0.2)
    say("review server started: server.py --offline --port", port, "(sandboxed: no outbound network)")

    dport = BC.free_port()
    tmp = Path(subprocess.check_output(["mktemp", "-d"], text=True).strip())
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
        version = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/version", timeout=2).read())
        say("browser:", version.get("Browser"), "(headless, throwaway profile)")
        ws = BC.WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable")

        def go(url):
            ws.call("Page.navigate", url=url)
            ws.wait_event("Page.loadEventFired")

        def text():
            return " ".join(ws.call("Runtime.evaluate", expression="document.body.innerText")["result"]["result"]["value"].split())

        card_url = f"{base}/card?" + urllib.parse.urlencode({"proposal_id": prop["proposal_id"], "key": item["key"]})
        before_files = set(cards_dir.glob("*.json")) if cards_dir.exists() else set()
        say("STEP 2: open the card page in the browser:", card_url.replace(base, ""))
        go(card_url)
        new = sorted(set(cards_dir.glob("*.json")) - before_files)
        assert len(new) == 1, f"expected one saved card, found {new}"
        card_file = new[0]
        card_hash = card_file.stem
        shown = text()
        card = json.loads(card_file.read_text(encoding="utf-8"))
        say("card shown and saved:", card_file.relative_to(ROOT), "| the page shows hash", card_hash[:12],
            "->", card_hash[:12] in shown, "| title:", card.get("title"))
        rel_card = str(card_file.relative_to(ROOT))

        say("STEP 3: before the trigger")
        assert check("snapshot", "--card", rel_card, "--out", "local-only/cf-before.json") == 0

        say("STEP 4: the trigger: one visible character of this posting's title, in the raw listing file")
        raw = STORE / card["raw_file"]
        data = raw.read_bytes()
        doc = json.loads(data)
        idx = int(card["json_path"].split("[")[1].rstrip("]"))
        job = doc["jobs"][idx]
        title = job["title"]
        anchor = b'"title"'
        ordered, k = [], data.find(anchor)
        while k >= 0:                       # the n-th "title" key in document order belongs to jobs[n]
            ordered.append(k)
            k = data.find(anchor, k + 1)
        assert len(ordered) == len(doc["jobs"]), "one title key per job expected"
        k = ordered[idx]
        q = data.index(b'"', data.index(b":", k) + 1) + 1                 # first byte of the title string
        enc = json.dumps(title, ensure_ascii=False)[1:-1].encode()
        assert data[q:q + len(enc)] == enc, "title bytes not where expected"
        old = data[q:q + 1]
        repl = b"X" if old != b"X" else b"Y"
        changed = data[:q] + repl + data[q + 1:]
        after = json.loads(changed)
        assert after["jobs"][idx]["title"] == repl.decode() + title[1:]
        assert [j for n, j in enumerate(after["jobs"]) if n != idx] == [j for n, j in enumerate(doc["jobs"]) if n != idx]
        assert {kk: v for kk, v in after["jobs"][idx].items() if kk != "title"} == {kk: v for kk, v in job.items() if kk != "title"}
        raw.write_bytes(changed)
        say(f"changed byte {q} of {card['raw_file']}: {old.decode()!r} -> {repl.decode()!r}; title now:",
            after["jobs"][idx]["title"], "| everything else in the file is unchanged (checked by parsing)")

        say("STEP 5: submit approve on the SAME card page (not reloaded), with a written reason")
        js = ("document.querySelector('input[name=decision][value=approve]').checked = true;"
              f"document.querySelector('form[action=\"/decide\"] textarea[name=reason]').value = {json.dumps(REASON)};"
              f"document.querySelector('form[action=\"/decide\"] input[name=approver]').value = {json.dumps(APPROVER)};"
              "document.querySelector('form[action=\"/decide\"] button[type=submit]').click(); 'ok'")
        out = ws.call("Runtime.evaluate", expression=js)
        assert "exceptionDetails" not in out.get("result", {}), out
        ws.wait_event("Page.loadEventFired")
        page_text = text()
        i = page_text.find("Result:")
        say("the page answered:", page_text[i:i + 160] if i >= 0 else page_text[:200])

        say("STEP 6: the independent check")
        OUT.mkdir(parents=True, exist_ok=True)
        rc1 = check("check", "--card", rel_card, "--before", "local-only/cf-before.json",
                    "--out", "simulated/controlled-failure/check-after-trigger.json")

        say("STEP 7: recovery: restore the raw file from the snapshot copy, then check again")
        snap = json.loads((ROOT / "local-only" / "cf-before.json").read_text(encoding="utf-8"))
        raw.write_bytes((ROOT / snap["raw_copy"]).read_bytes())
        say("restored", card["raw_file"], "from", snap["raw_copy"])
        rc2 = check("check", "--card", rel_card, "--before", "local-only/cf-before.json",
                    "--out", "simulated/controlled-failure/check-after-restore.json")

        files_before = set(cards_dir.glob("*.json"))
        go(card_url)
        again = text()
        files_after = set(cards_dir.glob("*.json"))
        say("card page opened again: shows hash", card_hash[:12], "->", card_hash[:12] in again,
            "| new card files saved:", len(files_after - files_before), "(0 means the same card, the same hash)")
        say("NOT DONE BY THIS SCRIPT: the recovery decision on this card. It is Yash's, on the review page.")
        say("summary: check after trigger exit", rc1, "(1 = mismatch caught); after restore exit", rc2, "(0 = matches)")
    finally:
        chrome.terminate()
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        say("browser and review server stopped")


if __name__ == "__main__":
    main()
