"""python -m gate propose|approve|decide|pause|revoke  (run from the JS5 folder)."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import approval, proposal, recheck

ROOT = Path(__file__).resolve().parent.parent


def at_a_terminal():
    """A real console on stdin. os.isatty() is not enough: on Windows the NUL device reports True."""
    if sys.platform == "win32":
        import ctypes
        mode = ctypes.c_uint32()
        handle = ctypes.windll.kernel32.GetStdHandle(-10)
        return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
    return sys.stdin.isatty()


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("propose"); a.add_argument("--day", required=True); a.add_argument("--out", required=True)
    b = sub.add_parser("approve"); b.add_argument("--proposal", required=True); b.add_argument("--approver", required=True)
    b.add_argument("--accept", action="append", default=[])
    c = sub.add_parser("decide"); c.add_argument("--proposal", required=True); c.add_argument("--approval"); c.add_argument("--out")
    c.add_argument("--day")
    sub.add_parser("pause")
    d = sub.add_parser("revoke"); d.add_argument("--fingerprint", required=True); d.add_argument("--approver", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "propose":
        out = proposal.build(ROOT, args.day, now())
        Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        r = out["report"]
        print(f"evaluated {r['evaluated']}, kept {r['kept']}, skipped {r['skipped']} ({r['skip_rate']:.1%}); "
              f"proposal has {r['reviewed']} items, {len(r['not_reviewed'])} not reviewed; fingerprint {proposal.fingerprint(out['proposal'])}")
    elif args.cmd == "approve":
        p = json.loads(Path(args.proposal).read_text(encoding="utf-8"))["proposal"]
        if not at_a_terminal():
            print("refused: an approval must be given by a person at a terminal (stdin is not a terminal)")
            return 5
        fp = proposal.fingerprint(p)
        print(f"You are approving {len(p['items'])} postings, scope {p['scope']['boards']} on {p['scope']['day']}, expiry {p['expires_at']}.")
        if input(f"Type the first 8 characters of the fingerprint ({fp[:8]}) to approve: ").strip() != fp[:8]:
            print("not confirmed: nothing written")
            return 5
        rec = approval.approve(ROOT, p, args.approver, now(), args.accept)
        print(json.dumps(rec, indent=1))
    elif args.cmd == "decide":
        p = json.loads(Path(args.proposal).read_text(encoding="utf-8"))["proposal"]
        rec = json.loads(Path(args.approval).read_text(encoding="utf-8")) if args.approval else None
        day = args.day or now().strftime("%Y-%m-%d")
        rc = recheck.recheck(ROOT, p["items"], day=day)
        d = approval.decide(ROOT, p, rec, rc, now())
        d["rechecks"] = rc
        if args.out:
            Path(args.out).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        print(d["answer"], *d["reasons"], sep="\n  ")
        return {"APPROVED": 0, "DEFERRED": 2, "ESCALATED": 3, "REFUSED": 4}[d["answer"]]
    elif args.cmd == "pause":
        (ROOT / "PAUSE").write_text(f"paused {now().isoformat()}\n", encoding="utf-8")
        print("PAUSE written: every approval stops counting until the file is removed")
    elif args.cmd == "revoke":
        approval.revoke(ROOT, args.fingerprint, args.approver, now())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
