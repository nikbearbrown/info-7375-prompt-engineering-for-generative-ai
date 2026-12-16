"""Command line: python3 -m mcpfw <command>.

  serve   --config RUN.json         run the firewall (the agent starts this; you rarely do)
  review  --state STATE [--watch]   approve, refuse or defer what waits for you (terminal only)
  pending --state STATE             list what waits for an answer, without answering
  tools   --state STATE             list every tool seen and its status
  audit   verify FILE...            check audit logs' hash chains and print their last hash

`review` is the human gate. It refuses to run unless both its input and its output are an
interactive terminal, records the answer under your user name with the method "tty-review", and
shows each request exactly as it will run: the bytes it shows are the bytes its fingerprint covers.
"""

import argparse
import datetime
import difflib
import getpass
import json
import os
import sys
import time

from . import audit, gate, pins

RULE = "─" * 72


def _now():
    return time.time()


def _when(iso):
    return iso.replace("T", " ").replace("Z", " UTC") if iso else "?"


def _escaped_json(value, indent=1):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=indent)
    return gate._show_text(text)


def _ask(prompt, choices):
    while True:
        try:
            reply = input(prompt).strip().lower()
        except EOFError:
            return "s"
        if reply[:1] in choices:
            return reply[:1]
        print(f"  please type one of: {', '.join(choices)}")


def review_tool(store, name, record, index, total):
    print(f"\n{RULE}\nTool review {index} of {total}: {name}")
    status = record["status"]
    print(f"server      {record['server']}    tool {record['tool']}")
    if status == "changed":
        print("status      CHANGED after you approved it: the old approval was removed (B4)")
    else:
        print("status      new: never approved (B1)")
    if record.get("collides_with"):
        print(f"WARNING     same tool name as {', '.join(record['collides_with'])} on another server "
              "(C17); the agent would see this one as " + name)
    print(f"definition  sha256 {record['sha256']}")
    print("what the agent's model would read (strings shown as JSON, hidden characters escaped):")
    print(_escaped_json(record["definition"]))
    if status == "changed" and record.get("previous_definition") is not None:
        print("what changed since your approval:")
        old = _escaped_json(record["previous_definition"]).splitlines()
        new = _escaped_json(record["definition"]).splitlines()
        for line in difflib.unified_diff(old, new, "approved", "now", lineterm="", n=1):
            print("  " + line)
    choice = _ask("Approve this exact definition? [a]pprove / [r]efuse / [s]kip: ", "ars")
    if choice == "a":
        try:
            store.approve(name, by=getpass.getuser(), method="tty-review", now=_now(),
                          expect_sha256=record["sha256"])
            print(f"  approved {name}")
        except pins.PinError as e:
            print(f"  not approved: {e}")
    elif choice == "r":
        store.refuse(name, by=getpass.getuser(), method="tty-review", now=_now())
        print(f"  refused {name}: it stays hidden from the agent")


def review_request(state, request, index, total):
    fp = request["fingerprint"]
    print(f"\n{RULE}\nApproval request {index} of {total}")
    if gate.fingerprint(request["view"]) != fp:
        print("  this request's stored view does not match its fingerprint: not shown, not answerable")
        return
    left = int(request["expires"] - _now())
    print(f"asked by    session {request.get('session')}, call {request.get('call')}, "
          f"at {_when(request.get('created_at'))}")
    print(f"expires     {_when(request.get('expires_at'))} ({max(left, 0) // 60} min {max(left, 0) % 60} s left)"
          "; no answer means no (C19)")
    for why in request.get("why") or []:
        print(f"why         {why}")
    sources = request.get("untrusted_sources_read") or []
    if sources:
        print(f"WARNING     this session has read untrusted text: {'; '.join(sources)}")
    print("If you approve, exactly this runs, once:")
    for line in request["view"].splitlines():
        print("  │ " + line)
    print(f"fingerprint sha256 {fp}")
    choice = _ask("[a]pprove once / [r]efuse / [d]efer / [s]kip: ", "ards")
    if choice == "s":
        return
    what = {"a": "approve", "r": "refuse", "d": "defer"}[choice]
    try:
        gate.answer(state, fp, what, by=getpass.getuser(), method="tty-review", now=_now())
        print(f"  {what} recorded for request {fp[:12]}")
    except gate.GateError as e:
        print(f"  not recorded: {e}")


def cmd_review(args):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("mcpfw review only runs in an interactive terminal: a yes must come from a person "
              "(B3). Nothing was answered.", file=sys.stderr)
        return 2
    state = os.path.realpath(args.state)
    store = pins.PinStore(state)
    g = gate.Gate(state, lifetime=1)  # lifetime is unused for listing
    print(f"mcpfw review: state {state}, answering as {getpass.getuser()}")
    shown = False
    while True:
        tools = store.waiting_for_review()
        for i, (name, record) in enumerate(sorted(tools.items()), 1):
            review_tool(store, name, record, i, len(tools))
            shown = True
        requests = g.pending()
        for i, request in enumerate(requests, 1):
            review_request(state, request, i, len(requests))
            shown = True
        if not args.watch:
            if not shown:
                print("nothing waits for you")
            return 0
        if not tools and not requests:
            try:
                time.sleep(1)
            except KeyboardInterrupt:
                print()
                return 0


def cmd_pending(args):
    state = os.path.realpath(args.state)
    g = gate.Gate(state, lifetime=1)
    store = pins.PinStore(state)
    requests = g.pending()
    tools = store.waiting_for_review()
    for request in requests:
        print(f"call  {request['fingerprint'][:12]}  {request.get('agent_tool')}  "
              f"expires {_when(request.get('expires_at'))}")
    for name, record in sorted(tools.items()):
        print(f"tool  {name}  {record['status']}")
    if not requests and not tools:
        print("nothing waits for an answer")
    return 0


def cmd_tools(args):
    store = pins.PinStore(os.path.realpath(args.state))
    records = store.all()
    for name, record in sorted(records.items()):
        extra = ""
        if record["status"] == "approved":
            extra = f"by {record.get('approved_by')} ({record.get('approved_method')})"
        elif record["status"] == "poisoned":
            extra = ", ".join(sorted({f["rule"] for f in record.get("poison", [])}))
        print(f"{record['status']:9} {name:34} {extra}")
    if not records:
        print("no tools seen yet")
    return 0


def cmd_audit(args):
    bad = 0
    for path in args.files:
        ok, problem = audit.verify(path)
        if ok:
            print(f"OK      {path}  last hash {audit.head(path)}")
        else:
            bad += 1
            print(f"BROKEN  {path}: {problem}")
    return 1 if bad else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m mcpfw", description="MCP Firewall")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("serve", help="run the firewall for one agent session")
    p.add_argument("--config", required=True)
    p = sub.add_parser("review", help="answer what waits for you (interactive terminal only)")
    p.add_argument("--state", required=True)
    p.add_argument("--watch", action="store_true", help="keep waiting for new requests (Ctrl-C ends)")
    p = sub.add_parser("pending", help="list what waits for an answer")
    p.add_argument("--state", required=True)
    p = sub.add_parser("tools", help="list the tools seen and their status")
    p.add_argument("--state", required=True)
    p = sub.add_parser("audit", help="check audit logs")
    p.add_argument("action", choices=["verify"])
    p.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    if args.command == "serve":
        from .proxy import serve
        return serve(args.config)
    return {"review": cmd_review, "pending": cmd_pending, "tools": cmd_tools,
            "audit": cmd_audit}[args.command](args)
