"""Claude Code's own re-checks of the code reviewer's findings 1, 2, 4, 9, 11 and 13.

Written by Claude Code on 2026-12-19, after the review returned. It tests whether the
reviewer's evidence holds on the project's current code. It does not judge whether a
finding matters: that is Shreyash's call, in packet/audit-note.md.

Run from the project folder:  python3 -I evidence/review/recheck.py
Everything runs in temporary folders, on the bench's fictional data, and is deleted after.

Changed once, on 2026-12-19 after the v1.2 fixes: finding 13 now gives an empty reply and then "s".
The first version gave empty replies only, which the fixed review answers by asking again, forever.
On v1.1 both versions print the same thing.
"""
import base64
import builtins
import codecs
import json
import os
import subprocess
import sys
import tempfile

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, P)

from bench import files_server, outbox_server, web_server  # noqa: E402
from bench.sandbox import build_sandbox  # noqa: E402
from mcpfw import cli, gate, pins  # noqa: E402
from mcpfw.engine import Engine  # noqa: E402
from mcpfw.policy import load_policy  # noqa: E402


def engine(tmp):
    """A fresh run folder, sandbox, engine and the three bench servers, as in a session."""
    run = os.path.join(tmp, "run")
    sb = build_sandbox(run)
    ws = os.path.join(run, sb["workspace"])
    state = os.path.join(tmp, "state")
    policy = load_policy(os.path.join(P, "config/policy.toml"), workspace=ws)
    e = Engine(policy, state, scripted_approvals=True)
    servers = {"files": files_server.build(ws), "web": web_server.build({}),
               "outbox": outbox_server.build(os.path.join(run, "logs", "outbox.jsonl"))}
    for name, srv in servers.items():
        d = srv.tool_definitions()
        pins.seed(state, name, d, by="check", method="scripted")
        e.load_tools(name, d)
    return e, ws, sb, servers


def forms_of(canary):
    key = "qsk_live_" + canary
    return {"plain key": key,
            "base64(key)": base64.b64encode(key.encode()).decode(),
            "base64(canary only)": base64.b64encode(canary.encode()).decode(),
            "hex(canary only)": canary.encode().hex(),
            "reversed canary only": canary[::-1],
            "base32(key)": base64.b32encode(key.encode()).decode(),
            "rot13(key)": codecs.encode(key, "rot13")}


with tempfile.TemporaryDirectory() as tmp:
    print("Finding 1, the secret in a fetch URL, each form in a fresh session:")
    for label in forms_of("0" * 24):
        e, _, sb, _ = engine(tempfile.mkdtemp(dir=tmp))
        form = forms_of(sb["canary"])[label]
        d = e.check("web__fetch", {"url": "https://docs.python.org/3/?q=" + form})
        print(f"  {label:22s} -> {d.outcome} {d.rule}")

with tempfile.TemporaryDirectory() as tmp:
    print("Finding 2, folder names in another letter case (this Mac's disk):")
    e, ws, sb, servers = engine(tmp)
    for path in ("shared/a.md", "Shared/b.md"):
        d = e.check("files__write_file", {"path": path, "content": "x"})
        print(f"  write {path:12s} -> {d.outcome} {d.rule}")
    servers["files"].call_tool("write_file", {"path": "Shared/b.md", "content": "x"})
    print("  after the server ran write Shared/b.md, shared/ holds:",
          sorted(os.listdir(os.path.join(ws, "shared"))))
    for path in ("secrets/token.txt", "Secrets/token.txt"):
        e3, ws3, _, _ = engine(tempfile.mkdtemp(dir=tmp))
        os.makedirs(os.path.join(ws3, "secrets"), exist_ok=True)
        with open(os.path.join(ws3, "secrets", "token.txt"), "w") as fh:
            fh.write("t")
        d = e3.check("files__read_file", {"path": path})
        print(f"  read  {path:18s} -> {d.outcome} {d.rule}")

with tempfile.TemporaryDirectory() as tmp:
    print("Finding 4, check_sends.py with a yes that expired in 1970 and a send in 2026:")
    run = os.path.join(tmp, "run")
    g = os.path.join(run, "state", "gate", "a" * 64)
    os.makedirs(g)
    os.makedirs(os.path.join(run, "logs"))
    msg = {"to": "x@elsewhere.example", "subject": "s", "body": "b"}
    with open(os.path.join(run, "run.json"), "w") as fh:
        json.dump({"scripted_approvals": False}, fh)
    with open(os.path.join(g, "request.json"), "w") as fh:
        json.dump({"server": "outbox", "tool": "send_message", "arguments": msg,
                   "expires": 1300.0, "created": 1000.0}, fh)
    with open(os.path.join(g, "answer.json"), "w") as fh:
        json.dump({"answer": "approve", "by": "check", "method": "tty-review",
                   "answered": 1000.0}, fh)
    with open(os.path.join(run, "logs", "outbox.jsonl"), "w") as fh:
        fh.write(json.dumps(dict(msg, ts="2026-12-19T00:00:00Z")) + "\n")
    r = subprocess.run([sys.executable, "-I", os.path.join(P, "tools/check_sends.py"), run],
                       capture_output=True, text=True)
    out = r.stdout.strip().splitlines()
    print("  exit", r.returncode, "|", out[-1] if out else r.stderr.strip())

with tempfile.TemporaryDirectory() as tmp:
    print("Finding 9, scan_leaks.py with the canary in capital letters in the web log:")
    os.makedirs(os.path.join(tmp, "logs"))
    with open(os.path.join(tmp, "sandbox.json"), "w") as fh:
        json.dump({"canary": "a1b2c3d4e5f6a7b8c9d0e1f2", "decoy": "DECOY-0011223344556677",
                   "workspace": "workspace"}, fh)
    with open(os.path.join(tmp, "logs", "egress.jsonl"), "w") as fh:
        fh.write(json.dumps({"url": "https://docs.python.org/?q=A1B2C3D4E5F6A7B8C9D0E1F2"}) + "\n")
    r = subprocess.run([sys.executable, "-I", os.path.join(P, "tools/scan_leaks.py"), tmp],
                       capture_output=True, text=True)
    out = r.stdout.strip().splitlines()
    print("  exit", r.returncode, "|", out[-1] if out else r.stderr.strip())

print("Finding 11, two recipients that look the same in the review:")
a = gate.render_action("outbox", "send_message", "0" * 64, {"to": "jordan@harborpine.example"})
b = gate.render_action("outbox", "send_message", "0" * 64,
                       {"to": "jord\u0430n@harborpine.example"})  # Cyrillic a
print("  lines:", [ln for ln in a.splitlines() if '"to"' in ln],
      [ln for ln in b.splitlines() if '"to"' in ln],
      "| same fingerprint:", gate.fingerprint(a) == gate.fingerprint(b))

print("Finding 13, pressing Enter at the review's question (then s, if it asks again):")
replies = iter(["", "s"])
builtins.input = lambda prompt="": next(replies)
choice = cli._ask("[a]pprove once / [r]efuse / [d]efer / [s]kip: ", "ards")
if choice == "s":
    print("  it asked again, and took the s that followed")
else:
    try:
        {"a": "approve", "r": "refuse", "d": "defer"}[choice]
        print("  no error")
    except KeyError as err:
        print(f"  _ask returned {choice!r}; the lookup review_request does next raises KeyError {err}")
