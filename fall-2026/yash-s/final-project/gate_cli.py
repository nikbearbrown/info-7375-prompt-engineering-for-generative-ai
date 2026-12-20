"""Shortlist maintenance from the command line (CONTRACT.md C7.3, C10.5, C10.6).

NEW, written by Claude Code on 2026-12-17.

    python3 -B gate_cli.py show [--offline]          the shortlist, by status (C7.4). Reading changes nothing.
    python3 -B gate_cli.py staleness [--offline]     C7.3: marks entries whose last successful live check is more
                                                     than 7 days old as stale (the only operation that does)
    python3 -B gate_cli.py verify <posting-key>      C10.5: one LIVE check of one real entry (network: at most 14
                                                     GETs to the two board hosts). Unchanged -> approved (a stale
                                                     entry is restored); changed -> needs_re_review; Anthropic
                                                     404 -> removed; inconclusive -> nothing changes
--offline reads the SIMULATED shortlist (simulated/). A SIMULATED entry is never verified (C10.5, P7), so verify has
no --offline. Every command refuses while paused (C11.4). Decisions and revocations are made only on the review
page (CONTRACT A10); this tool has no path to them.
"""
import argparse
import json
import sys
from pathlib import Path

import gate as GATE
import liveness as LIVE
import pause as PAUSE

HERE = Path(__file__).resolve().parent


def run(argv, root=HERE, transport=None, clock=None):
    """Returns (exit code, text)."""
    ap = argparse.ArgumentParser(prog="gate_cli.py")
    sub = ap.add_subparsers(dest="action", required=True)
    for name in ("show", "staleness"):
        sub.add_parser(name).add_argument("--offline", action="store_true")
    sub.add_parser("verify").add_argument("key")
    a = ap.parse_args(argv)
    state, why = PAUSE.state(root)
    if state != "running":
        return 2, f"REFUSED: paused: {why}"
    offline = getattr(a, "offline", False)
    gate = GATE.Gate(root, simulated=offline, transport=transport, clock=clock)
    if a.action == "show":
        return 0, json.dumps(gate.shortlist_view(), indent=1)
    if a.action == "staleness":
        marked = gate.update_staleness()
        return 0, f"marked stale: {', '.join(marked) if marked else 'none'}"
    if gate.transport is None:
        gate.transport = LIVE.live_get()
    try:
        out = gate.verify_entry(a.key)
    except GATE.GateError as e:
        return 1, f"REFUSED: {e}"
    return 0, f"{out.result} {out.reason_code or 'none'}: {out.detail}"


def main(argv=None):
    code, text = run(sys.argv[1:] if argv is None else argv)
    print(text, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
