"""The JS5 approval gate. Every rule below implements Ashwin's APPROVAL.md (A1-A6, G1-G4), which was committed
before this code existed (commits e1e771bb and 2f877e83). Rule IDs are cited where they are applied.

  show     build the proposal from a run that passed its audit, fingerprint it, and start the 30-minute window
  approve  record Ashwin's yes to that exact fingerprint, inside the window
  interactive_approve  the command-line approval: refuses unless run at an interactive terminal, then asks the
           person to type their name, the fingerprint's first 12 characters, a statement and APPROVE
  release  independently recheck every approvable posting (G1), then write the released shortlist

Every event is appended to approvals/gate-log.jsonl (append-only; never rewritten).
Exit codes: 0 done · 2 refused (no) · 3 not yet · 4 outside the approved scope (escalated to Ashwin, A4).
Nothing here applies, emails, messages or logs in. Escalations are recorded, never sent (G3).
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import compare
from .approve import _verify
from .canon import append_jsonl, bytes_hash, doc_hash, file_hash, write_json
from .config import job_url, load_budgets
from .net import Coordinator, live_transport

APPROVER = "Ashwin Thankachan"        # A2: "Only I can approve the shortlist."
PERSONA = "Supriya Sharma (fictional)"  # A1
SCOPE_DATE = "2026-12-13"              # A1: "the exact shortlist generated on December 13"
EXPIRY_MINUTES = 30                     # A1, G1: 30 minutes from when the proposal is shown
ATTENTION = 5                           # A6: "I can realistically review five postings in one sitting."
LOG = "approvals/gate-log.jsonl"
A3_FIELDS = ("title", "location", "pay", "sponsorship", "description_sha256", "availability")
ESCALATE_TO = "employer or recruiter"   # G3


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _log(root: Path, event: dict, now: datetime) -> None:
    append_jsonl(root / LOG, dict(event, utc=_iso(now)))


def _events(root: Path) -> list:
    p = root / LOG
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def item_from_job(job: dict, board: str, availability: str) -> dict:
    """The A3 fields of one posting: title, location, salary, sponsorship wording, description, availability."""
    content = job.get("content") if isinstance(job.get("content"), str) else ""
    loc = job.get("location") if isinstance(job.get("location"), dict) else {}
    return {"key": f"greenhouse/{board}/{job['id']}", "board": board, "id": str(job["id"]),
            "title": job.get("title"), "location": loc.get("name"),
            "pay": compare.pay_ranges(content), "sponsorship": compare.sponsorship_sentences(content),
            "description_sha256": bytes_hash(content.encode("utf-8")), "availability": availability,
            "url": job.get("absolute_url")}


def _availability(check: dict) -> str:
    if not check:
        return "not-checked"
    if check.get("http_status") == 200 and check.get("result") == "supported":
        return "live"
    if check.get("http_status") == 404:
        return "closed"
    return "not-checked"


# Ruling F3: "Explicit sponsorship restrictions should block approval, while unknown sponsorship should trigger an
# escalation flag." A fixed phrase list over the posting's sponsorship sentences; it matches words, it does not
# understand them (a restriction worded any other way is missed and goes to Ashwin as wording to read).
RESTRICTION_PHRASES = ("unable to sponsor", "not able to sponsor", "cannot sponsor", "can not sponsor",
                       "will not sponsor", "won't sponsor", "do not sponsor", "does not sponsor", "not sponsor",
                       "no sponsorship", "not provide sponsorship", "not offer sponsorship", "without sponsorship",
                       "sponsorship is not available", "not eligible for sponsorship")


def sponsorship_restriction(sentences: list) -> list:
    """The restriction phrases found in the sponsorship sentences (empty when none)."""
    text = " ".join(sentences).lower()
    return [ph for ph in RESTRICTION_PHRASES if ph in text]


_FILTER = None


def location_conflict(job: dict, board: str):
    """Ashwin's R5 decision (2026-12-13): "I want conflicting location fields to trigger a deferral instead of
    allowing the agent to keep the posting." A conflict here is mechanical: among the posting's location fields
    (location.name and offices[].name, as the inherited filter reads them), at least one is US-eligible and at least
    one is outside the US. A posting that truly lists both places is deferred too. Returns a description or None."""
    global _FILTER
    from .filter import Filter, load_config
    from .greenhouse import normalize
    if _FILTER is None:
        _FILTER = Filter(load_config())
    alts = _FILTER.location(normalize(job, board))["alternatives"]
    ok = [a for a in alts if a["score"]]
    out = [a for a in alts if a["kind"] == "outside-us"]
    if ok and out:
        return "; ".join(f"{a['field']}={a['value']!r} ({a['kind']})" for a in ok + out)
    return None


def item_outcome(item: dict, contradicted: bool, conflict: str = None) -> dict:
    """A4 no / not yet, plus the G2/G3 sponsorship escalation, for one reviewed posting."""
    found = sponsorship_restriction(item["sponsorship"])
    if found:                                                   # F3: explicit restriction, no escalation needed
        esc = {"needed": False, "to": ESCALATE_TO, "contacted": False, "why": "explicit restriction (F3)"}
        return {"outcome": "refuse", "why": f"A4 no: explicit sponsorship restriction ({', '.join(found)}) (F3)",
                "escalation": esc}
    esc = {"needed": True, "to": ESCALATE_TO, "contacted": False,
           "why": ("sponsorship unknown: no wording in the posting (G2: release allowed, no eligibility claim)"
                   if not item["sponsorship"] else "the posting has sponsorship wording: Ashwin reads it (G3)")}
    if item["availability"] == "closed":
        return {"outcome": "refuse", "why": "A4 no: the posting is closed (HTTP 404)", "escalation": esc}
    if contradicted:
        return {"outcome": "refuse", "why": "A4 no: a check on this posting is contradicted by evidence", "escalation": esc}
    if conflict:                                                # R5 decision: defer, a person verifies the location
        return {"outcome": "defer", "why": f"R5: conflicting location fields, a person verifies: {conflict}",
                "escalation": dict(esc, needed=True, to=APPROVER, why="conflicting location fields (R5)")}
    if item["availability"] != "live":
        return {"outcome": "not-yet", "why": "A4 not yet: availability was not verified", "escalation": esc}
    return {"outcome": "approvable", "why": "live, no contradicted check", "escalation": esc}


def build_proposal(root: Path, run_id: str):
    """Returns (proposal, None) or (None, why-not-yet). The proposal holds only facts read from the run folder."""
    run_dir = Path(root) / "runs" / run_id
    if not (run_dir / "status.json").exists():
        return None, f"no run folder runs/{run_id} with a status.json"
    got, why = _verify(run_dir)                       # A2: the run's audit passed and its files are unchanged
    if why:
        return None, why
    status = json.loads((run_dir / "status.json").read_text())
    manifest = json.loads((run_dir / "manifest.json").read_text())
    checks = json.loads((run_dir / "checks.json").read_text())
    decisions = json.loads((run_dir / "decisions.json").read_text())
    kept = sorted((d for d in decisions if d["decision"] == "KEEP"),  # G4: the existing filter's score order
                  key=lambda d: (-(d["score"] or 0), d["key"]))
    jobs = {}
    for bk, b in status["boards"].items():
        if b.get("usable") and b.get("source_raw"):
            board = bk.split("/", 1)[1]
            for j in json.loads((run_dir / b["source_raw"]).read_bytes().decode("utf-8"))["jobs"]:
                jobs[f"{bk}/{j['id']}"] = (board, j)
    live = {f"greenhouse/{c['board']}/{c['id']}": c for c in checks.get("_liveness", [])}
    contradicted = {c["posting_key"] for c in checks["claims"].values() if c["result"] == "contradicted"}
    items, deferred, deferred_why = [], [], {}
    for d in kept:
        board, job = jobs[d["key"]]
        it = item_from_job(job, board, _availability(live.get(d["key"])))
        if len(items) >= ATTENTION:                                   # A6: more than five, defer the rest
            deferred.append(d["key"])
            deferred_why[d["key"]] = "attention budget (A6)"
        elif it["availability"] == "not-checked":                     # ruling F2: defer anything unchecked
            deferred.append(d["key"])
            deferred_why[d["key"]] = "availability not checked (F2)"
        elif location_conflict(job, board):                           # R5 decision: defer conflicting locations
            deferred.append(d["key"])
            deferred_why[d["key"]] = f"conflicting location fields (R5): {location_conflict(job, board)}"
        else:
            it.update(score=d["score"], gate=item_outcome(it, d["key"] in contradicted))
            items.append(it)
    dates = sorted({b["observed_utc"][:10] for b in status["boards"].values() if b.get("observed_utc")})
    scope = {"persona": PERSONA, "boards": manifest["boards"], "run_id": run_id, "collection_dates": dates}
    proposal = {"scope": scope, "reviewed": items, "deferred": deferred, "deferred_why": deferred_why}
    return proposal, None


def fingerprint(proposal: dict) -> str:
    """A3: sha256 over the scope, the A3 fields of every reviewed posting, and the deferred keys."""
    core = {"scope": proposal["scope"], "deferred": proposal["deferred"],
            "reviewed": [{k: it[k] for k in ("key",) + A3_FIELDS} for it in proposal["reviewed"]]}
    return doc_hash(core)


def overall(proposal: dict) -> str:
    outs = [it["gate"]["outcome"] for it in proposal["reviewed"]]
    if any(o == "not-yet" for o in outs):
        return "not-yet"
    return "approvable" if any(o == "approvable" for o in outs) else "nothing-to-approve"


SCOPE_BOARDS = ("greenhouse/hubspotjobs", "greenhouse/klaviyo")   # A1: "from Klaviyo and HubSpot"


def _in_scope(proposal: dict, scope_date: str) -> bool:
    """A1, ruling F6: "Both the approved date and board scope must be enforced." """
    return (proposal["scope"]["collection_dates"] == [scope_date]        # one collection date, December 13
            and sorted(proposal["scope"]["boards"]) == list(SCOPE_BOARDS))


def show(root: Path, run_id: str, now: datetime = None, scope_date: str = SCOPE_DATE) -> int:
    root, now = Path(root), now or _now()
    proposal, why = build_proposal(root, run_id)
    if why:
        _log(root, {"event": "not-yet", "run_id": run_id, "why": why}, now)
        print(f"not yet: {why}")
        return 3
    fp = fingerprint(proposal)
    if not _in_scope(proposal, scope_date):
        _log(root, {"event": "escalated", "run_id": run_id, "fingerprint": fp, "to": APPROVER,
                    "why": f"outside the approved scope (A1/A4, F6): collected {proposal['scope']['collection_dates']} "
                           f"from {proposal['scope']['boards']}"}, now)
        print(f"escalated to {APPROVER}: outside the approved scope ({scope_date}; {', '.join(SCOPE_BOARDS)})")
        return 4
    first = _first_shown(_events(root), run_id, fp)
    # Ruling F5: "Showing the same proposal again should not extend its expiry." The window runs from the
    # first time this exact proposal was shown.
    expires = _parse(first["expires_utc"]) if first else now + timedelta(minutes=EXPIRY_MINUTES)
    doc = dict(proposal, fingerprint=fp, shown_utc=_iso(now), expires_utc=_iso(expires), overall=overall(proposal),
               first_shown_utc=first["utc"] if first else _iso(now))
    run_dir = root / "runs" / run_id
    write_json(run_dir / "gate-proposal.json", doc)
    (run_dir / "gate-proposal.md").write_text(render(doc), encoding="utf-8")
    _log(root, {"event": "shown", "run_id": run_id, "fingerprint": fp, "overall": doc["overall"],
                "expires_utc": doc["expires_utc"], "reviewed": [i["key"] for i in proposal["reviewed"]],
                "deferred": proposal["deferred"], "reshow_of": first["utc"] if first else None,
                "inputs_sha256": gate_inputs(root, run_id)}, now)
    print(f"shown: runs/{run_id}/gate-proposal.md\nfingerprint {fp}\noverall {doc['overall']}; "
          f"expires {doc['expires_utc']}" + (f" (first shown {first['utc']}; re-showing does not extend it, F5)"
                                             if first else ""))
    if now > expires:
        print("expired: this proposal can no longer be approved; a fresh collection is needed")
        return 2
    return 0 if doc["overall"] != "nothing-to-approve" else 2


GATE_INPUTS = ("status.json", "manifest.json", "decisions.json", "checks.json", "hashes.json")


def gate_inputs(root: Path, run_id: str) -> dict:
    """Ruling F4: "Include all gate-critical inputs in the integrity checks." sha256 of every run file the
    proposal is built from: the five JSON files above and each usable board's raw list response."""
    run_dir = Path(root) / "runs" / run_id
    files = list(GATE_INPUTS)
    status = json.loads((run_dir / "status.json").read_text())
    files += sorted(b["source_raw"] for b in status["boards"].values() if b.get("usable") and b.get("source_raw"))
    return {f: (file_hash(run_dir / f) if (run_dir / f).exists() else None) for f in files}


def inputs_problem(root: Path, run_id: str, first: dict):
    """None when the files match the first show's hashes; otherwise why not (F4)."""
    if "inputs_sha256" not in first:
        return "shown before input hashing existed (legacy show, F4); a fresh collection and show are needed"
    now = gate_inputs(root, run_id)
    changed = sorted(f for f in set(now) | set(first["inputs_sha256"]) if now.get(f) != first["inputs_sha256"].get(f))
    return f"run files changed since the proposal was first shown (F4): {changed}" if changed else None


def _first_shown(events: list, run_id: str, fp: str):
    shown = [e for e in events if e["event"] == "shown" and e["run_id"] == run_id and e["fingerprint"] == fp]
    return shown[0] if shown else None


def approve(root: Path, run_id: str, approver: str, fp: str, statement: str, now: datetime = None,
            scope_date: str = SCOPE_DATE, extra: dict = None) -> int:
    root, now = Path(root), now or _now()
    from .pause import paused

    def refuse(why, code=2, event="approve-refused"):
        _log(root, {"event": event, "run_id": run_id, "fingerprint": fp, "approver": approver, "why": why}, now)
        print(f"{'not yet' if code == 3 else 'refused'}: {why}")
        return code

    if paused(root):
        return refuse("R2: the agent is paused; `resume` first")
    if approver != APPROVER:
        return refuse(f"A2: only {APPROVER} can approve")
    proposal, why = build_proposal(root, run_id)
    if why:
        return refuse(why, 3, "approve-not-yet")
    current = fingerprint(proposal)
    if not _in_scope(proposal, scope_date):
        return refuse(f"outside the approved scope (A1/A4); escalated to {APPROVER}", 4, "escalated")
    if fp != current:
        return refuse(f"A3: fingerprint {fp[:12]} is not the current proposal {current[:12]}; a new proposal needs a new yes")
    first = _first_shown(_events(root), run_id, fp)
    if not first:
        return refuse("A2: this exact proposal was never shown (run `gate show` first)")
    expires = _parse(first["expires_utc"])                              # F5: from the first show
    if now > expires:
        return refuse(f"A2/G1: expired at {first['expires_utc']} (30 minutes after it was first shown)")
    bad = inputs_problem(root, run_id, first)                           # F4
    if bad:
        return refuse(bad, 3, "approve-not-yet")
    state = overall(proposal)
    if state == "not-yet":
        return refuse("A4: a reviewed posting's availability is not verified", 3, "approve-not-yet")
    if state == "nothing-to-approve":
        return refuse("A4: every reviewed posting is refused")
    _log(root, {"event": "approved", "run_id": run_id, "fingerprint": fp, "approver": approver,
                "statement": statement, "expires_utc": first["expires_utc"],
                "note": "local record; not proof of identity", **(extra or {})}, now)
    print(f"approved: {fp}\nvalid until {first['expires_utc']}; release must recheck availability (G1)")
    return 0


NO_TERMINAL = ("R2/A2: an approval must be typed by a person at an interactive terminal; this process has no "
               "terminal (an agent, a script or a pipe), so it cannot approve")


def _tty_name():
    try:
        return os.ttyname(sys.stdin.fileno())
    except (OSError, ValueError, AttributeError):
        return None


def interactive_approve(root: Path, run_id: str, ask=input, is_tty=None, clock=time.monotonic,
                        now: datetime = None, scope_date: str = SCOPE_DATE) -> int:
    """The command-line approval (added after the review of who typed the approvals; the two Dec 13 approvals
    before it were typed by Claude Code at Ashwin's instruction and stay as recorded).

    What it checks: stdin and stdout are terminals, and the person types the fingerprint prefix shown, their
    name, a statement and APPROVE. What it cannot check (tests/test_gate_interactive.py shows both): a program
    can open a pseudo-terminal and type the answers, and any Python code can call approve() directly. It proves
    a terminal, not a person."""
    root = Path(root)
    tty = is_tty() if is_tty else (sys.stdin.isatty() and sys.stdout.isatty())
    if not tty:
        _log(root, {"event": "approve-refused", "run_id": run_id, "why": NO_TERMINAL}, now or _now())
        print(f"refused: {NO_TERMINAL}")
        return 2
    proposal, why = build_proposal(root, run_id)
    if why:
        _log(root, {"event": "approve-not-yet", "run_id": run_id, "why": why}, now or _now())
        print(f"not yet: {why}")
        return 3
    fp = fingerprint(proposal)
    print(f"Proposal for {PERSONA}, run {run_id} (full text: runs/{run_id}/gate-proposal.md)")
    for it in proposal["reviewed"]:
        print(f"  - {it['title']} | {it['location']} | {it['board']} {it['id']} | pay {_pay(it)} | "
              f"sponsorship {_spons(it)} | availability {it['availability']} | gate: {it['gate']['outcome']}")
    print(f"  deferred: {len(proposal['deferred'])}" + "".join(
        f"\n    {k}: {proposal['deferred_why'][k]}" for k in proposal["deferred"]))
    print(f"fingerprint {fp}\nNothing is applied for, emailed or messaged. Release rechecks every posting live.")
    t0 = clock()
    try:
        name = ask("Your full name: ").strip()
        typed = ask("Type the first 12 characters of the fingerprint above: ").strip()
        if typed != fp[:12]:
            why = (f"A3: the typed prefix {typed!r} has {len(typed)} characters; 12 are needed"
                   if fp.startswith(typed) and typed else
                   f"A3: the typed fingerprint prefix {typed!r} is not the proposal shown")
            _log(root, {"event": "approve-refused", "run_id": run_id, "fingerprint": fp, "approver": name,
                        "why": why}, now or _now())
            print(f"refused: {why}")
            return 2
        statement = ask("Your approval statement, in your own words: ").strip()
        confirm = ask("Type APPROVE to record this yes (anything else cancels): ").strip()
    except EOFError:
        confirm, statement = "", ""
    if not statement or confirm != "APPROVE":
        _log(root, {"event": "approve-cancelled", "run_id": run_id, "fingerprint": fp,
                    "why": "no statement, or APPROVE was not typed"}, now or _now())
        print("cancelled: nothing approved")
        return 2
    return approve(root, run_id, name, fp, statement, now=now, scope_date=scope_date,
                   extra={"entry": "interactive terminal (stdin and stdout are terminals); proves a terminal, "
                                   "not a person", "tty": _tty_name(),
                          "seconds_from_prompt_to_APPROVE": round(clock() - t0, 1),
                          "typed_fingerprint_prefix": typed})


def valid_approvals(events: list, run_id: str, fp: str, now: datetime) -> list:
    """Approvals that still count. Ashwin's ruling F1 (audit note): "A failed live check must invalidate the
    existing approval." An approval stops counting once any later release attempt for the same run and
    fingerprint ends (`release-refused` or `released`): one approval, one release."""
    out = []
    for i, e in enumerate(events):
        if e["event"] != "approved" or e["run_id"] != run_id or e["fingerprint"] != fp:
            continue
        if now > _parse(e["expires_utc"]):
            continue
        if any(x["event"] in ("release-refused", "released") and x.get("run_id") == run_id
               and x.get("fingerprint") == fp for x in events[i + 1:]):
            continue
        out.append(e)
    return out


def release(root: Path, run_id: str, transport=live_transport, now: datetime = None, clock=None, sleep=None,
            scope_date: str = SCOPE_DATE) -> int:
    root, now = Path(root), now or _now()
    from .pause import paused
    if paused(root):          # R2: before any request; logged as release-paused, so the approval is not used up
        _log(root, {"event": "release-paused", "run_id": run_id, "why": "R2: the agent is paused"}, now)
        print("refused: the agent is paused (R2); `resume` first")
        return 2
    proposal, why = build_proposal(root, run_id)
    if why:
        _log(root, {"event": "release-not-yet", "run_id": run_id, "why": why}, now)
        print(f"not yet: {why}")
        return 3
    fp = fingerprint(proposal)
    ok = valid_approvals(_events(root), run_id, fp, now)
    if not ok:
        _log(root, {"event": "release-refused", "run_id": run_id, "fingerprint": fp,
                    "why": "no valid approval for this exact proposal (expired, or used up by an earlier "
                           "release attempt, F1)"}, now)
        print("refused: no valid approval for this exact proposal (A2; expired or used up, F1)")
        return 2
    bad = inputs_problem(root, run_id, _first_shown(_events(root), run_id, fp))     # F4
    if bad:   # a changed input invalidates the approval (logged as release-refused, so F1 uses it up)
        _log(root, {"event": "release-refused", "run_id": run_id, "fingerprint": fp, "why": bad}, now)
        print(f"refused: {bad}")
        return 2
    # G1: an independent per-job recheck of every approvable posting, whatever the approval time.
    out_dir = root / "runs" / run_id / f"release-{_iso(now).replace(':', '-')}"
    if out_dir.exists():
        print(f"refused: {out_dir} already exists")
        return 2
    budgets = dict(load_budgets(root))
    budgets["liveness"] = {"initial": ATTENTION, "retries": 2}
    budgets["max_attempts"] = ATTENTION + 2
    manifest = json.loads((root / "runs" / run_id / "manifest.json").read_text())
    kw = {k: v for k, v in (("clock", clock), ("sleep", sleep)) if v}
    coord = Coordinator(budgets, [b.split("/", 1)[1] for b in manifest["boards"]], out_dir, transport, "release", **kw)
    approvable = [it for it in proposal["reviewed"] if it["gate"]["outcome"] == "approvable"]
    changes, rechecked = [], {}
    for it in approvable:
        res = coord.get(job_url(it["board"], it["id"]), "liveness", f"job__greenhouse__{it['board']}__{it['id']}__release")
        if res["outcome"] == "http" and res["status"] == 200:
            body = json.loads((out_dir / res["raw"]).read_bytes().decode("utf-8"))
            new = item_from_job(body, it["board"], "live")
        else:
            new = dict(it, availability="closed" if res.get("status") == 404 else "not-checked")
        rechecked[it["key"]] = {"http_status": res.get("status"), "raw": res.get("raw"), "outcome": res["outcome"]}
        diff = [f for f in A3_FIELDS if new.get(f) != it.get(f)]
        if diff:
            changes.append({"key": it["key"], "fields": diff,
                            "was": {f: it.get(f) for f in diff}, "now": {f: new.get(f) for f in diff}})
    result = {"run_id": run_id, "approved_fingerprint": fp, "rechecked": rechecked, "changes": changes,
              "usage": coord.usage()}
    write_json(out_dir / "release-result.json", result)
    if changes:
        _log(root, {"event": "release-refused", "run_id": run_id, "fingerprint": fp,
                    "why": "A3: a posting changed after approval; a new proposal and a new yes are needed",
                    "changes": [{"key": c["key"], "fields": c["fields"]} for c in changes]}, now)
        print("refused: " + "; ".join(f"{c['key']} changed {c['fields']}" for c in changes))
        return 2
    md = render_release(proposal, fp, ok[-1], now)
    (out_dir / "released-shortlist.md").write_text(md, encoding="utf-8")
    (root / "runs" / run_id / "released-shortlist.md").write_text(md, encoding="utf-8")
    _log(root, {"event": "released", "run_id": run_id, "fingerprint": fp,
                "released": [it["key"] for it in approvable], "recheck_dir": out_dir.name}, now)
    print(f"released {len(approvable)} posting(s): runs/{run_id}/released-shortlist.md")
    return 0


def _pay(it):
    if not it["pay"]:
        return "not stated in the posting"
    return "; ".join(f"${r['min']:,}–${r['max']:,} {r['currency'] or ''} {('per ' + r['unit']) if r['unit'] else 'unit not stated'}"
                     .replace("  ", " ") for r in it["pay"])


def _spons(it):
    if not it["sponsorship"]:
        return "**unknown**: no sponsorship or work-authorization wording in the posting (G2)"
    return "**READ THIS** (G3), the posting says: " + " / ".join(f'"{s}"' for s in it["sponsorship"])


def render(doc: dict) -> str:
    s = doc["scope"]
    lines = [f"# Gate proposal for run {s['run_id']}", "",
             f"- Persona: {s['persona']}; boards: {', '.join(s['boards'])}; collected {', '.join(s['collection_dates'])} (A1)",
             f"- Fingerprint: `{doc['fingerprint']}` (A3)",
             f"- Shown: {doc['shown_utc']}; **expires {doc['expires_utc']}** (30 minutes, A1/G1)",
             f"- Overall: **{doc['overall']}**",
             f"- A yes releases this list for reading only. Nothing is applied for, emailed or contacted (A1).", "",
             f"## Reviewed postings ({len(doc['reviewed'])} of at most {ATTENTION}, A6)", ""]
    for n, it in enumerate(doc["reviewed"], 1):
        g = it["gate"]
        lines += [f"### {n}. {it['title']} ({it['key']})", "",
                  f"- Location: {it['location']}", f"- Pay: {_pay(it)}", f"- Sponsorship: {_spons(it)}",
                  f"- Availability: {it['availability']}; filter score {it['score']} (G4)",
                  f"- Gate: **{g['outcome']}**: {g['why']}",
                  (f"- External confirmation needed: {g['escalation']['to']}; nothing is contacted (G3)"
                   if g["escalation"]["needed"] else "- External confirmation: not needed (explicit restriction, F3)"),
                  f"- Link: {it['url']}", ""]
    lines += ["## Deferred to another review (A6)", ""]
    lines += [f"- {k}: {doc.get('deferred_why', {}).get(k, 'attention budget (A6)')}" for k in doc["deferred"]] or ["- none"]
    lines += ["", "## To approve", "", "Type this yourself at an interactive terminal; it asks for your name, the "
              f"fingerprint's first 12 characters (`{doc['fingerprint'][:12]}`), your statement and APPROVE.", "",
              "```bash", f'python3 -m agent5 gate approve {s["run_id"]}', "```", ""]
    return "\n".join(lines)


def render_release(proposal: dict, fp: str, approval: dict, now: datetime) -> str:
    lines = [f"# Released shortlist (run {proposal['scope']['run_id']})", "",
             f"A list for Ashwin to read. Nothing was applied for, emailed or contacted.",
             f"Approved by {approval['approver']} at {approval['utc']} (fingerprint `{fp}`); every posting below was "
             f"rechecked individually at {_iso(now)} and matched the approved proposal (G1, A3).", ""]
    for it in proposal["reviewed"]:
        if it["gate"]["outcome"] == "approvable":
            lines += [f"- {it['title']} ({it['key']}), {it['location']}; pay: {_pay(it)}; sponsorship: {_spons(it)}; "
                      f"{it['url']}"]
    refused = [it for it in proposal["reviewed"] if it["gate"]["outcome"] != "approvable"]
    if refused:
        lines += ["", "Not released:"] + [f"- {it['key']}: {it['gate']['why']}" for it in refused]
    if proposal["deferred"]:
        lines += ["", "Deferred (A6): " + ", ".join(proposal["deferred"])]
    return "\n".join(lines) + "\n"
