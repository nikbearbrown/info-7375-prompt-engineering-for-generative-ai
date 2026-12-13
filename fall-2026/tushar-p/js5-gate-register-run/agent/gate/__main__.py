"""CLI: python -m agent.gate <command>. Run from the js5-gate-register-run folder.

  build-hash                                  print the executable-build hash and file count
  propose --postings K1,K2 [--mode live]      build, check and save a packet (no approval)
  review  --packet PATH --session ID          live interactive approval prompt (terminal only)
  execute --packet PATH                       check all conditions, claim under lock, write once
  revoke  --packet PATH                       revoke an unused approval
  retention-report --final-grading YYYY-MM-DD [--appeal-closed YYYY-MM-DD]
  delete-local --artifact out/... --confirm   delete one local working file and log it

Every command blocks network access in-process: the gate never needs it.
Exit codes: 0 allow / approved / done, 3 refuse, 4 escalate, 5 defer, 2 usage or refused prompt.
"""

import argparse
import json
import os
import secrets
import socket
import sys
from datetime import date
from pathlib import Path

from agent import PROJECT_DIR

from . import ACTION, LIVE, MODES, approved_dir, buildhash, register
from .approval import execute, load_packet, revoke, save_packet
from .clock import SystemClock, format_utc
from .prompt import PromptRefused, interactive_review
from .proposal import build, load_config, make_packet, new_request, resolve_postings

EXIT = {"allow": 0, "refuse": 3, "escalate": 4, "defer": 5}


def _block_network() -> None:
    def refuse(*args, **kwargs):
        raise PermissionError("the JS5 gate makes no network connections")
    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse
    socket.create_connection = refuse
    socket.getaddrinfo = refuse


def _stamp(now) -> str:
    return format_utc(now).replace("-", "").replace(":", "").split(".")[0] + "Z"


def cmd_propose(root: Path, args) -> int:
    now = SystemClock().now()
    mode = args.mode
    run_id = args.run_id or f"run-{_stamp(now)}-{secrets.token_hex(3)}"
    proposal_id = args.proposal_id or f"prop-{_stamp(now)}-{secrets.token_hex(3)}"
    dest = args.destination or f"{approved_dir(mode)}/shortlist-{proposal_id}-r{args.revision}.json"
    keys = [k.strip() for k in args.postings.split(",") if k.strip()]
    config = load_config(root)
    request = new_request(proposal_id=proposal_id, revision=args.revision, run_id=run_id, mode=mode,
                          destination=dest, persona=config["persona"]["path"],
                          postings=resolve_postings(root, keys), action=ACTION)
    built = build(root, request)
    if built["body"] is None:
        print(json.dumps(built["reasons"], indent=2))
        return 3
    packet = make_packet(root, request, built, now)
    rel = save_packet(root, packet)
    machine = packet["machine_decision"]
    print(f"packet      {rel}")
    print(f"fingerprint {packet['fingerprint']}")
    print(f"destination {dest}")
    print(f"machine     {machine['decision']} {machine['primary']}")
    for r in machine["reasons"]:
        print(f"  [{r['decision']}] {r['code']} {r.get('posting', '')}: {r['detail']}")
    return EXIT[machine["decision"]]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    _block_network()
    ap = argparse.ArgumentParser(prog="python -m agent.gate", description="JS5 approval gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-hash")
    p = sub.add_parser("propose")
    p.add_argument("--postings", required=True, help="comma-separated provider/board/id keys (max 5)")
    p.add_argument("--mode", choices=MODES, default=LIVE)
    p.add_argument("--proposal-id")
    p.add_argument("--revision", type=int, default=1)
    p.add_argument("--run-id")
    p.add_argument("--destination")
    r = sub.add_parser("review")
    r.add_argument("--packet", required=True)
    r.add_argument("--session", required=True)
    e = sub.add_parser("execute")
    e.add_argument("--packet", required=True)
    v = sub.add_parser("revoke")
    v.add_argument("--packet", required=True)
    t = sub.add_parser("retention-report")
    t.add_argument("--final-grading", required=True)
    t.add_argument("--appeal-closed")
    d = sub.add_parser("delete-local")
    d.add_argument("--artifact", required=True)
    d.add_argument("--confirm", action="store_true")
    # parse_known_args so an auto-approval flag reaches the prompt and is refused there, not silently dropped
    args, extra = ap.parse_known_args(argv)
    root = PROJECT_DIR
    if args.cmd != "review" and extra:
        ap.error(f"unrecognized arguments: {extra}")
    if args.cmd == "build-hash":
        res = buildhash.compute(root)
        print(res["hash"], f"{len(res['files'])} files")
        return 0
    if args.cmd == "propose":
        return cmd_propose(root, args)
    if args.cmd == "review":
        packet = load_packet(root, args.packet)
        try:
            out = interactive_review(root, packet, args.session, stdin=sys.stdin, stdout=sys.stdout,
                                     argv=argv, environ=os.environ, clock=SystemClock())
        except PromptRefused as err:
            print(f"refused: {err}", file=sys.stderr)
            return 2
        return 0 if out["decision"] == "approve" else 5
    if args.cmd == "execute":
        result = execute(root, args.packet, SystemClock())
        print(f"decision {result['decision']} {result['primary']}  status {result['status']}")
        for rr in result["reasons"]:
            print(f"  [{rr['decision']}] {rr['code']} {rr.get('posting', '')}: {rr['detail']}")
        if result.get("written"):
            print(f"written {result['written']} sha256 {result['sha256']}")
        print(f"record {result['execution_record']}")
        return EXIT[result["decision"]]
    if args.cmd == "revoke":
        packet = load_packet(root, args.packet)
        print(revoke(root, packet["body"]["mode"], packet["fingerprint"], SystemClock().now()))
        return 0
    if args.cmd == "retention-report":
        rows = register.retention_report(root, date.fromisoformat(args.final_grading),
                                         date.fromisoformat(args.appeal_closed) if args.appeal_closed else None)
        for row in rows:
            print(f"{row['delete_on_or_after']}  {row['class']:<60}  {row['artifact']}")
        print(f"{len(rows)} local artifacts; nothing deleted")
        return 0
    if args.cmd == "delete-local":
        print(json.dumps(register.delete_local(root, args.artifact, confirm=args.confirm, clock=SystemClock())))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
