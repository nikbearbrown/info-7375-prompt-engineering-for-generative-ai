"""The human gate (CONTRACT.md C6), bound to the exact report the person saw.

    python3 -m optc.gate show    out/proposals/<id>.json --by "Saloni M"
    python3 -m optc.gate decide  out/proposals/<id>.json --decision approve|refuse|defer \
                                 --by "Saloni M" --reviewed <first 12+ chars of fingerprint> --reason "<why>"
    python3 -m optc.gate verify  out/approvals/<record>.json
    python3 -m optc.gate export  out/approvals/<record>.json [--offline]

The fingerprint is the SHA-256 of the rendered report text. `decide` re-renders the report from the
proposal file at decision time; if one character of what the person would see has changed, the
fingerprint differs and the old review does not count (A2).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import check, common, tools

ORDER = ["apply", "network first", "blocked", "skip"]
LIMITS = ("KNOWN LIMITS: hiring-lag days are guesses (your-input), not data. 'No refusal phrase' is not a "
          "promise to sponsor. The H-1B extract is historical and Massachusetts-only. This is not immigration "
          "advice: cap-gap, STEM extension and unemployment-day questions go to the school's DSO.")


class GateRefused(Exception):
    def __init__(self, code: str, msg: str):
        super().__init__(f"[{code}] {msg}")
        self.code = code


def render(prop: dict) -> str:
    L = [f"OPT COUNTDOWN REPORT  proposal {prop['proposal_id']}",
         f"persona {prop['persona_id']} (fictional) | as of {prop['as_of']} | runway {prop['runway'].get('days')} days "
         f"(binding: {prop['runway'].get('binding')}) | rules {prop['rules_version']}"
         + (f" OVERRIDES {json.dumps(prop.get('rules_overrides'), sort_keys=True)}" if prop.get("rules_overrides") else ""),
         f"stop reason: {prop.get('stop_reason')} | {len(prop['items'])} postings", LIMITS, ""]
    for dec in ORDER:
        items = [i for i in prop["items"] if i["decision"] == dec]
        L.append(f"== {dec.upper()} ({len(items)})")
        for i in sorted(items, key=lambda x: x["uid"]):
            e = i.get("evidence") or {}
            s = i.get("sponsor") or {}
            sp = (f"H-1B {s.get('approvals')} approvals, {s.get('approval_rate_pct')}% -> p={s.get('p')} {s.get('tier')} [record]"
                  if s.get("row") else f"H-1B record: none ({s.get('reason', 'not checked')})")
            L.append(f"- {i.get('title')} | {i['company']} | {i['uid']}")
            L.append(f"    reason: {i['reason']} | API {e.get('http_status')} checked {e.get('checked_at')} [record]")
            if i.get("decision") != "skip" or i["reason"] in ("too-senior", "timeline"):
                L.append(f"    {sp}")
            if i.get("liveness_conflict"):
                L.append(f"    LIVENESS CONFLICT: API says open, but {i['liveness_conflict']} [record]")
            if i.get("refusal_phrase"):
                L.append(f"    posting says: \"{i['refusal_phrase']}\" [record]")
            x = i.get("experience") or {}
            if x:
                L.append(f"    asks {x.get('years_required')} yrs (gap {x.get('gap')} vs persona) | senior title word: {x.get('senior_word')} [record vs your-input]")
            if i.get("slack") is not None:
                L.append(f"    slack {i['slack']} days = runway - hiring lag guess [your-input]")
            if i.get("fragile"):
                L.append(f"    FRAGILE: lag -15 d -> {i.get('if_lag_minus_15')}; lag +15 d -> {i.get('if_lag_plus_15')}")
            L.append(f"    {i.get('url')}")
        L.append("")
    return "\n".join(L)


def fingerprint(prop: dict) -> str:
    return common.sha256_text(render(prop))


def _cfg():
    return tools.read_json(common.CONFIG / "gate.json")


def _load(path) -> dict:
    return tools.read_json(path)


def show(path, *, by: str) -> dict:
    prop = _load(path)
    rep = render(prop)
    fp = common.sha256_text(rep)
    tools.write_text(common.OUT / "gate" / "shown.jsonl",
                     json.dumps({"at": common.iso(), "by": by, "proposal_id": prop["proposal_id"], "fingerprint": fp}) + "\n",
                     append=True)
    return {"fingerprint": fp, "report": rep}


def _shown(fp: str, by: str) -> bool:
    p = common.OUT / "gate" / "shown.jsonl"
    if not p.exists():
        return False
    return any((r := json.loads(x))["fingerprint"] == fp and r["by"] == by for x in p.read_text().splitlines() if x.strip())


def _expired(prop: dict, hours: float) -> bool:
    return (common.utcnow() - common.parse_iso(prop["created_at"])).total_seconds() > hours * 3600


def _persona() -> dict:
    return tools.read_json(common.CONFIG / "persona.json")


def _log_refused(path, decision: str, by: str, reason: str, err: "GateRefused") -> None:
    """Audit trail for refused attempts (added 2026-12-20 after the controlled failure showed a refused
    approval left no record): every GateRefused is appended to out/decisions.jsonl before it is raised."""
    try:
        pid = _load(path).get("proposal_id")
    except Exception:                                   # a missing or unreadable proposal is still logged
        pid = str(path)
    tools.write_text(common.OUT / "decisions.jsonl", json.dumps({
        "at": common.iso(), "by": by, "decision": f"{decision} REFUSED BY GATE", "code": err.code,
        "refused": str(err), "reason": reason, "proposal_id": pid}) + "\n", append=True)


def decide(path, decision: str, *, by: str, reviewed: str, reason: str) -> Path:
    try:
        return _decide(path, decision, by=by, reviewed=reviewed, reason=reason)
    except GateRefused as e:
        _log_refused(path, decision, by, reason, e)
        raise


def _decide(path, decision: str, *, by: str, reviewed: str, reason: str) -> Path:
    cfg = _cfg()
    prop = _load(path)
    if decision not in cfg["decisions"]:
        raise GateRefused("A0", f"unknown decision {decision!r}")
    if by not in cfg["approvers"]:
        raise GateRefused("A1", f"{by!r} is not an approver in config/gate.json")
    fp = fingerprint(prop)
    r = (reviewed or "").lower()
    if len(r) < cfg["min_reviewed_prefix"] or not fp.startswith(r):
        raise GateRefused("A2", f"--reviewed {reviewed!r} does not match the report as it is now ({fp[:12]}...); show it again")
    if not _shown(fp, by):
        raise GateRefused("A3", "this exact report was never shown to this person; run `gate show` first")
    if _expired(prop, cfg["expiry_hours"]):
        raise GateRefused("A4", f"proposal is older than {cfg['expiry_hours']} h; run the agent again")
    if decision in ("refuse", "defer") and not (reason or "").strip():
        raise GateRefused("A7", f"{decision} needs a reason")
    if decision == "approve":
        vs = check.check(prop, persona=_persona())
        if vs:
            raise GateRefused("A5", f"independent check found {len(vs)} violation(s): " + "; ".join(f"{v['code']} {v['uid']}" for v in vs))
        today = common.utcnow().date().isoformat()
        for i in prop["items"]:
            if i["decision"] in ("apply", "network first"):
                age = common.days_between(i["evidence"]["checked_at"], today)
                if age > 2:
                    raise GateRefused("A6", f"{i['uid']} evidence is {age} days old")
    rec = {"decision": decision, "by": by, "at": common.iso(), "reason": reason, "proposal_id": prop["proposal_id"],
           "proposal_file": str(path), "fingerprint": fp, "proposal_file_sha256": common.sha256_file(path),
           "items": {d: [i["uid"] for i in prop["items"] if i["decision"] == d] for d in ORDER}}
    out = common.OUT / "approvals" / f"{prop['proposal_id']}--{decision}--{common.stamp()}.json"
    tools.write_text(out, common.dumps(rec))
    tools.write_text(common.OUT / "decisions.jsonl", json.dumps({k: rec[k] for k in
                     ("at", "by", "decision", "reason", "proposal_id", "fingerprint")}) + "\n", append=True)
    return out


def verify(record_path) -> dict:
    rec = tools.read_json(record_path)
    problems = []
    p = Path(rec["proposal_file"])
    if not p.exists():
        problems.append("proposal file missing")
    else:
        prop = _load(p)
        if fingerprint(prop) != rec["fingerprint"]:
            problems.append("A2: report changed since the decision")
        if _expired(prop, _cfg()["expiry_hours"]):
            problems.append("A4: proposal expired")
        if rec["decision"] == "approve":
            vs = check.check(prop, persona=_persona())
            if vs:
                problems.append(f"A5: {len(vs)} independent-check violation(s)")
    if rec["decision"] != "approve":
        problems.append(f"decision is {rec['decision']}, not approve")
    return {"ok": not problems, "problems": problems, "decision": rec["decision"], "fingerprint": rec["fingerprint"]}


def export(record_path, *, offline: bool = False) -> Path:
    """The only 'act' with an effect outside the run: write a shortlist file, after approval."""
    v = verify(record_path)
    if not v["ok"]:
        raise GateRefused("E1", "approval does not verify: " + "; ".join(v["problems"]))
    rec = tools.read_json(record_path)
    prop = _load(rec["proposal_file"])
    rows, dropped = [], []
    for i in prop["items"]:
        if i["decision"] not in ("apply", "network first"):
            continue
        if not offline:                                    # re-check liveness right before export: both sources
            e, _ = tools.observe(i["evidence"]["board"], i["evidence"]["job_id"],
                                 page_check=prop.get("rules_version", "1.0") >= "1.2")
            if e["http_status"] != 200:
                dropped.append(f"{i['uid']} now returns {e['http_status']}")
                continue
            why = tools.page_conflict(e.get("page_check"))
            if why:
                dropped.append(f"{i['uid']}: {why}")
                continue
        rows.append(f"| {i['decision']} | {i.get('title')} | {i['company']} | {i.get('url')} |")
    text = (f"# Shortlist from {prop['proposal_id']}\n\nApproved by {rec['by']} at {rec['at']} "
            f"(fingerprint {rec['fingerprint'][:12]}). Liveness re-checked at export: {'no (--offline)' if offline else 'yes'}.\n\n"
            "| decision | title | company | url |\n|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
            + ("Dropped at export:\n" + "\n".join(f"- {d}" for d in dropped) + "\n" if dropped else "")
            + "\nThe agent did not apply to, or contact, anyone. A person decides what to do with this list.\n")
    return tools.write_text(common.OUT / "shortlist" / f"{prop['proposal_id']}.md", text, tool="export_shortlist")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("proposal"); s.add_argument("--by", required=True)
    d = sub.add_parser("decide"); d.add_argument("proposal"); d.add_argument("--decision", required=True)
    d.add_argument("--by", required=True); d.add_argument("--reviewed", required=True); d.add_argument("--reason", default="")
    v = sub.add_parser("verify"); v.add_argument("record")
    x = sub.add_parser("export"); x.add_argument("record"); x.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "show":
            r = show(a.proposal, by=a.by)
            print(r["report"])
            print(f"FINGERPRINT {r['fingerprint']}\n(shown to {a.by}; pass the first 12+ characters to `decide --reviewed`)")
        elif a.cmd == "decide":
            print("recorded:", decide(a.proposal, a.decision, by=a.by, reviewed=a.reviewed, reason=a.reason))
        elif a.cmd == "verify":
            r = verify(a.record)
            print(json.dumps(r, indent=2))
            return 0 if r["ok"] else 6
        elif a.cmd == "export":
            print("wrote:", export(a.record, offline=a.offline))
    except GateRefused as e:
        print(f"GATE REFUSED {e}", file=sys.stderr)
        return 6
    return 0


if __name__ == "__main__":
    sys.exit(main())
