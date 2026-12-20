"""The pause switch for REGISTER.md R2 (Ashwin's words, version 1): "I can pause execution, revoke approval or refuse
release." A file, PAUSED.json, in the project root. While it exists:

  run            refuses before any request (exit 5); no run folder is made
  gate approve   refuses
  gate release   refuses before any request; the approval is not used up (the event is `release-paused`)

Pausing needs no terminal and records the name given: stopping is always safe. Resuming turns network access back
on, so it follows the approval rule (A2): typed at an interactive terminal by Ashwin, with RESUME. Every pause and
resume is appended to approvals/gate-log.jsonl."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PAUSE_FILE = "PAUSED.json"


def paused(root: Path):
    p = Path(root) / PAUSE_FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pause(root: Path, by: str, reason: str, now: datetime = None) -> int:
    from . import gate
    root, now = Path(root), now or datetime.now(timezone.utc).replace(microsecond=0)
    if not by.strip() or not reason.strip():
        print("refused: a pause needs a name and a reason")
        return 2
    rec = {"paused_utc": gate._iso(now), "by": by.strip(), "reason": reason.strip(), "rule": "REGISTER.md R2"}
    (root / PAUSE_FILE).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    gate._log(root, dict(event="paused", **rec), now)
    print(f"paused by {rec['by']}: {rec['reason']}\nrun, gate approve and gate release refuse until `resume`")
    return 0


def resume(root: Path, ask=input, is_tty=None, now: datetime = None) -> int:
    from . import gate
    root, now = Path(root), now or datetime.now(timezone.utc).replace(microsecond=0)
    state = paused(root)
    if not state:
        print("not paused")
        return 0
    tty = is_tty() if is_tty else (sys.stdin.isatty() and sys.stdout.isatty())
    if not tty:
        gate._log(root, {"event": "resume-refused", "why": gate.NO_TERMINAL}, now)
        print(f"refused: {gate.NO_TERMINAL}")
        return 2
    print(f"paused since {state['paused_utc']} by {state['by']}: {state['reason']}")
    try:
        name = ask("Your full name: ").strip()
        word = ask("Type RESUME to turn network access back on (anything else keeps it paused): ").strip()
    except EOFError:
        name, word = "", ""
    if name != gate.APPROVER or word != "RESUME":
        gate._log(root, {"event": "resume-refused", "by": name,
                         "why": f"R2/A2: only {gate.APPROVER} resumes, by typing RESUME"}, now)
        print(f"refused: only {gate.APPROVER} resumes, by typing RESUME; still paused")
        return 2
    (root / PAUSE_FILE).unlink()
    gate._log(root, {"event": "resumed", "by": name, "was": state, "entry": "interactive terminal"}, now)
    print("resumed")
    return 0
