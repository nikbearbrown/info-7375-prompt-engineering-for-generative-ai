"""The human approval gate (APPROVAL.md sections 2-4).

    python -B -m agent5.gate review  <proposal.json>                 # print the shortlist for review (<= 25)
    python -B -m agent5.gate approve <proposal.json> --by "Akshit Verma"
    python -B -m agent5.gate refuse  <proposal.json> --by "Akshit Verma" --reason "..."
    python -B -m agent5.gate defer   <proposal.json> --by "Akshit Verma" --reason "..."
    python -B -m agent5.gate check   <proposal.json>                 # evaluate the predicate now, re-checking liveness

approve / refuse / defer need an interactive terminal: the approver must type the first 8 characters of the
fingerprint shown on screen. A process without a terminal (a script, Claude Code) cannot record a decision.
Decisions are appended to out/approvals/<run id>.jsonl. `check` never trusts the proposal's stored
fingerprint: it recomputes it from the proposal's content, and re-checks every shortlisted URL now.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent5 import liveness, policy, proposal as prop
from agent5.fetch import LiveTransport

APPROVERS = ("Akshit Verma",)     # APPROVAL 2, my decision: only I can approve


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def decisions_path(p: dict) -> Path:
    return policy.OUT / "approvals" / f"{p['run_id']}.jsonl"


def record(p: dict, decision: str, by: str, reason: str, fp: str) -> dict:
    rec = {"decision": decision, "by": by, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "fingerprint": fp, "proposal_run": p["run_id"], "expires": p["expires"], "reason": reason}
    path = policy.check_write(decisions_path(p))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def latest_decision(p: dict):
    path = decisions_path(p)
    if not path.exists():
        return None
    lines = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return lines[-1] if lines else None


def predicate(p: dict, decision: dict | None, now: datetime | None = None, transport=None, recheck: bool = True) -> dict:
    """APPROVAL 2. Returns {"counts": bool, "answer": "cleared"|"no"|"not yet"|"someone else", "reasons": [...]}."""
    now = now or datetime.now(timezone.utc)
    reasons, state = [], {"answer": "cleared"}
    fp_now = prop.fingerprint(p)

    def no(msg):                     # any of these makes the answer "no"
        state["answer"] = "no"
        reasons.append(msg)
    if decision is None:
        return {"counts": False, "answer": "not yet", "reasons": ["no decision recorded"], "fingerprint_now": fp_now}
    if decision["decision"] != "approve":
        state["answer"] = {"refuse": "no", "defer": "not yet"}.get(decision["decision"], "no")
        reasons.append(f"the latest decision is {decision['decision']!r} by {decision['by']}: {decision['reason']}")
    if decision["by"] not in APPROVERS:
        no(f"approver {decision['by']!r} is not allowed (only {APPROVERS})")
    if decision["fingerprint"] != fp_now:
        no(f"fingerprint mismatch: approved {decision['fingerprint'][:12]}…, "
                                         f"proposal is now {fp_now[:12]}…: the proposal changed after the yes")
    if now >= datetime.fromisoformat(p["expires"]):
        no(f"expired at {p['expires']}")
    for d in p["shortlist"]:
        for k, c in d["claims"].items():
            if c.get("status") == "failed":
                no(f"{d['id']}: claim {k} failed")
    live_now = {}
    if recheck and p["shortlist"]:
        t = transport or LiveTransport()
        ids = [d["id"] for d in p["shortlist"]]
        live_now = liveness.check(ids, [], {}, t, cap=len(ids), deadline=float("inf"))
        for pid, r in live_now.items():
            if r["label"] == "gone":
                no(f"{pid}: dead now ({r['status']} at {r['url']})")
            elif r["label"] != "live":
                if state["answer"] == "cleared":
                    state["answer"] = "not yet"
                reasons.append(f"{pid}: live is cannot_check now ({r['label']}, {r['status']})")
    return {"counts": state["answer"] == "cleared", "answer": state["answer"], "reasons": reasons, "fingerprint_now": fp_now,
            "fingerprint_approved": decision["fingerprint"], "live_now": {k: v["label"] for k, v in live_now.items()}}


def show(p: dict) -> str:
    fp = prop.fingerprint(p)
    lines = [f"Proposal {p['run_id']}  scope {p['scope']}  created {p['created']}  expires {p['expires']}",
             f"fingerprint {fp}", f"counts {p['counts']}", "",
             f"SHORTLIST ({len(p['shortlist'])} of at most {prop.ATTENTION_BUDGET}):"]
    for i, d in enumerate(p["shortlist"], 1):
        lines.append(f"{i:>2}. {d['title']}  [{d['board']}]  {d['location']}  score {d['score']}")
        lines.append(f"    {d['url']}")
        for k, c in sorted(d["claims"].items()):
            extra = f" quote={c.get('quote')!r}" if c.get("quote") else ""
            lines.append(f"    {k:<12} {c.get('status'):<12} {c.get('value', '')}{extra}  [{c.get('check_value', '')}]"[:220])
        if d["why"]:
            lines.append(f"    note: {d['why']}")
    if p["second_review"]:
        lines.append(f"\nWAITING FOR A SECOND REVIEW (not covered by this yes): {len(p['second_review'])}")
    for k, v in p["not_approvable"].items():
        if v:
            lines.append(f"\n{k.upper()} ({len(v)}):")
            lines += [f"  {x['title']}  ({x['rule']}): {x['why'][:140]}" for x in v]
    return "\n".join(lines)


def confirm_interactively(fp: str) -> bool:
    if not sys.stdin.isatty():
        print("refused: a decision must be typed by the approver in an interactive terminal")
        return False
    typed = input(f"Type the first 8 characters of the fingerprint to confirm ({fp[:4]}…): ").strip()
    return typed == fp[:8]


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["review", "approve", "refuse", "defer", "check"])
    ap.add_argument("proposal")
    ap.add_argument("--by", default="")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    p = load(a.proposal)
    fp = prop.fingerprint(p)
    if a.cmd == "review":
        print(show(p))
        return 0
    if a.cmd == "check":
        r = predicate(p, latest_decision(p))
        print(json.dumps(r, indent=1))
        return 0 if r["counts"] else 1
    if a.by not in APPROVERS:
        print(f"refused: {a.by!r} may not decide; only {APPROVERS}")
        return 2
    print(show(p))
    if not confirm_interactively(fp):
        print("not recorded")
        return 2
    rec = record(p, a.cmd, a.by, a.reason, fp)
    print(f"recorded: {rec}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
