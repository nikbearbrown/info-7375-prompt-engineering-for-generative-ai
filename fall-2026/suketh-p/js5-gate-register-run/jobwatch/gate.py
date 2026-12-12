"""The JS5 gate: a proposal, its fingerprint, the student's decision, and one outcome.

The interface is GATE-INTERFACE.md (commit ae144d40). The rules are the student's, from
APPROVAL.md (commit 1159d142) and REGISTER.md (commit bae0670e):

- One sole approver, Suketh Reddy Produtoor. A decision names the proposal ID, its SHA-256
  fingerprint, scope and expiry, and carries a single-use decision ID.
- A proposal expires 24 hours after issue. At publication, liveness evidence is at most 6 hours
  old: for Greenhouse a 200 at the posting's own address; for Linear a listing in a same-day
  capture ("listed as of the capture time"). "Same day" is read in New York time.
- At most 8 postings per batch (the review budget).
- REFUSED: declined; approval expired or reused; approver or scope differs; fingerprint changed;
  a posting unavailable at its own address; a hard location or authorization mismatch.
- ESCALATED: qualified or conflicting sponsorship wording ("hedged" or "ambiguous").
- DEFERRED: awaiting the decision; evidence missing, stale or unverified; location unclear;
  silent sponsorship not acknowledged in the decision; review budget full; project paused.
- Refusal first, then escalation, then deferral. Every reason is kept.
- APPROVED writes approved/<proposal id>.md once. Every gate run appends a receipt to
  proposals/decisions.jsonl. Pay is shown, never decides: a placeholder range is flagged
  "pay unverified", missing pay reads "pay not stated".

Not claimed: a hash binds content, not identity. The gate cannot tell who typed a decision.

Every function here is offline: the gate reads the proposal it is given and the files under root."""

import copy
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

APPROVER = "Suketh Reddy Produtoor"
EXPIRY = dt.timedelta(hours=24)
LIVENESS_LIMIT = dt.timedelta(hours=6)
REVIEW_BUDGET = 8
LOCAL_ZONE = ZoneInfo("America/New_York")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
VERDICTS = ("approve", "refuse", "defer")
REQUIRED = ("board", "key", "title", "location", "url")
OPTIONAL = ("content_sha256", "checks")
CHECKS = ("live", "location", "authorization", "pay")
STATUSES = {
    "live": ("live", "listed", "unavailable", "unverified"),
    "location": ("match", "mismatch", "unclear"),
    "authorization": ("sponsors", "silent", "hedged", "ambiguous", "does-not-sponsor", "citizen-or-clearance"),
    "pay": ("stated", "placeholder", "not stated"),
}
EVIDENCE_FIELDS = ("path", "sha256", "field", "span")
ACTION = ("add these postings to the local list of postings to check by hand for the fictional persona; "
          "the agent applies to nothing")
ROLLBACK = ("mark the published list superseded and keep its decision receipt; the written list is never "
            "edited or deleted")
DEFAULT_REASON = "proposed for checking by hand; each posting carries its checks and their evidence"
REFUSE, ESCALATE, DEFER = "refuse", "escalate", "defer"


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _time(text, what):
    """A UTC time written exactly YYYY-MM-DDTHH:MM:SSZ."""
    try:
        moment = dt.datetime.strptime(text, TIME_FORMAT)
    except (TypeError, ValueError):
        moment = None
    _need(moment is not None and moment.strftime(TIME_FORMAT) == text,
          f"{what} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ: {text!r}")
    return moment.replace(tzinfo=dt.timezone.utc)


def _plain_id(value):
    return isinstance(value, str) and bool(ID.match(value))


def _is_sha256(value):
    return isinstance(value, str) and bool(SHA256.match(value))


def _evidence(evidence, name):
    _need(isinstance(evidence, dict), f"the {name} check's evidence must be a dict")
    _need(not set(evidence) - set(EVIDENCE_FIELDS), f"unknown fields in the {name} check's evidence")
    _need(isinstance(evidence.get("path"), str) and evidence["path"], f"the {name} check's evidence needs a path")
    _need(_is_sha256(evidence.get("sha256")), f"the {name} check's evidence needs a SHA-256 in hex")


def _check(name, check):
    _need(name in STATUSES, f"unknown check: {name!r}")
    _need(isinstance(check, dict), f"the {name} check must be a dict")
    allowed = {"status", "evidence", "passage"} | ({"checked_at"} if name == "live" else set())
    _need(not set(check) - allowed, f"unknown fields in the {name} check: {sorted(set(check) - allowed)}")
    _need(check.get("status") in STATUSES[name], f"unknown {name} status: {check.get('status')!r}")
    _need(isinstance(check.get("passage", ""), str), f"the {name} check's passage must be text")
    if name == "live":
        _time(check.get("checked_at"), "the liveness check's checked_at")
    if "evidence" in check:
        _evidence(check["evidence"], name)


def _posting(item):
    _need(isinstance(item, dict), "each posting must be a dict")
    unknown = set(item) - set(REQUIRED) - set(OPTIONAL)
    _need(not unknown, f"unknown posting fields: {sorted(unknown)}")
    for field in REQUIRED:
        _need(isinstance(item.get(field), str), f"each posting needs {field} as text")
    _need(item["url"].startswith("https://"), f"a posting's URL must use HTTPS: {item['url']!r}")
    if "content_sha256" in item:
        _need(_is_sha256(item["content_sha256"]), "a posting's content hash must be a SHA-256 in hex")
    if "checks" in item:
        _need(isinstance(item["checks"], dict), "a posting's checks must be a dict")
        for name, check in item["checks"].items():
            _check(name, check)
    return copy.deepcopy(item)


def label(item):
    """How reasons and acknowledgements name a posting: its board, a space, its key."""
    return f"{item['board']} {item['key']}"


def new_proposal(proposal_id, *, items, scope, issued_at, batch=1, queue_total=None, deferred_keys=(),
                 reason=DEFAULT_REASON):
    """The proposal as a dict: Chapter 13's six fields plus scope, expiry, batch and postings."""
    _need(_plain_id(proposal_id), f"a proposal ID is letters, digits, '.', '_' or '-', at most 64: {proposal_id!r}")
    issued = _time(issued_at, "issued_at")
    _need(isinstance(items, list) and items, "a proposal needs a non-empty list of postings")
    postings = [_posting(item) for item in items]
    names = [label(posting) for posting in postings]
    _need(len(set(names)) == len(names), "a posting appears twice in the batch")
    _need(isinstance(scope, dict), "a proposal's scope must be a dict")
    queue_total = len(postings) if queue_total is None else queue_total
    _need(isinstance(batch, int) and batch >= 1, f"the batch number must be 1 or more: {batch!r}")
    _need(isinstance(queue_total, int) and queue_total >= len(postings), "the queue cannot be shorter than the batch")
    _need(isinstance(deferred_keys, (list, tuple)) and all(isinstance(k, str) for k in deferred_keys),
          "deferred keys must be a list of text")
    _need(isinstance(reason, str) and reason.strip(), "a proposal needs a reason")
    target = f"approved/{proposal_id}.md"
    evidence = sorted({(check["evidence"]["path"], check["evidence"]["sha256"])
                       for posting in postings for check in posting.get("checks", {}).values() if "evidence" in check})
    return {
        "id": proposal_id,
        "action": ACTION,
        "target": target,
        "reason": reason,
        "effects": f"writes {target} once and appends a receipt to proposals/decisions.jsonl; "
                   "sends, submits and applies to nothing",
        "evidence": [{"path": path, "sha256": digest} for path, digest in evidence],
        "rollback": ROLLBACK,
        "scope": copy.deepcopy(scope),
        "issued_at": issued_at,
        "expires_at": (issued + EXPIRY).strftime(TIME_FORMAT),
        "batch": {"index": batch, "size": len(postings), "queue_total": queue_total,
                  "deferred_keys": list(deferred_keys)},
        "items": postings,
    }


def fingerprint(proposal):
    """SHA-256 in hex of the canonical JSON: sorted keys, compact separators, UTF-8."""
    canonical = json.dumps(proposal, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def new_decision(proposal, *, decision_id, approver, verdict, decided_at, acknowledged=()):
    """A decision bound to the proposal as it is now. `acknowledged` names the postings (board and
    key, as `label` writes them) whose silent sponsorship the approver accepts as "sponsorship unknown"."""
    _need(_plain_id(decision_id), f"a decision ID is letters, digits, '.', '_' or '-', at most 64: {decision_id!r}")
    _need(verdict in VERDICTS, f"a verdict is approve, refuse or defer: {verdict!r}")
    _time(decided_at, "decided_at")
    _need(isinstance(acknowledged, (list, tuple)) and all(isinstance(a, str) for a in acknowledged),
          "acknowledged must be a list of postings, each written as board and key")
    return {"decision_id": decision_id, "approver": approver, "verdict": verdict, "proposal_id": proposal["id"],
            "fingerprint": fingerprint(proposal), "scope": copy.deepcopy(proposal["scope"]),
            "expires_at": proposal["expires_at"], "decided_at": decided_at, "acknowledged": list(acknowledged)}


def _used_decision_ids(receipts):
    """Every decision ID in the receipt file. An unreadable line stops the gate: it will not guess."""
    used = set()
    if receipts.exists():
        for number, line in enumerate(receipts.read_text(encoding="utf-8").splitlines(), 1):
            try:
                used.add(json.loads(line)["decision_id"])
            except (ValueError, KeyError, TypeError):
                raise ValueError(f"{receipts} line {number} is not a receipt; the gate stops rather than guess "
                                 "which decision IDs were used") from None
    return used


def _decision_reasons(proposal, decision, current, used):
    reasons = []
    verdict = decision.get("verdict")
    if verdict == "refuse":
        reasons.append((REFUSE, "declined by the approver"))
    elif verdict == "defer":
        reasons.append((DEFER, "deferred by the approver"))
    elif verdict != "approve":
        reasons.append((REFUSE, f"verdict not recognised: {verdict!r}"))
    if decision.get("approver") != APPROVER:
        reasons.append((REFUSE, f"approver not allowed: {decision.get('approver')!r}"))
    decision_id = decision.get("decision_id")
    if not _plain_id(decision_id):
        reasons.append((REFUSE, f"decision ID missing or not a plain name: {decision_id!r}"))
    elif decision_id in used:
        reasons.append((REFUSE, f"decision ID already used: {decision_id}"))
    if decision.get("proposal_id") != proposal.get("id"):
        reasons.append((REFUSE, f"proposal ID differs: the decision names {decision.get('proposal_id')!r}"))
    if decision.get("fingerprint") != current:
        reasons.append((REFUSE, f"fingerprint differs: the decision names {str(decision.get('fingerprint'))[:12]}…, "
                                f"the proposal is now {current[:12]}…"))
    if decision.get("scope") != proposal.get("scope"):
        reasons.append((REFUSE, "scope differs from the one the decision names"))
    if decision.get("expires_at") != proposal.get("expires_at"):
        reasons.append((REFUSE, "expiry differs from the one the decision names"))
    return reasons


def _liveness_reasons(name, board, live, moment):
    status, checked = live["status"], live["checked_at"]
    if status == "unavailable":
        return [(REFUSE, f"{name}: unavailable at its own address (checked {checked})")]
    if status == "unverified":
        return [(DEFER, f"{name}: liveness unverified (checked {checked})")]
    if board.startswith("greenhouse/") and status != "live":
        return [(DEFER, f"{name}: liveness unverified (Greenhouse needs a 200 from the posting's own address; "
                        f"recorded {status})")]
    if board.startswith("ashby/") and status != "listed":
        return [(DEFER, f"{name}: liveness unverified (Linear needs a listing in a same-day capture; "
                        f"recorded {status})")]
    when, reasons = _time(checked, "checked_at"), []
    if moment - when > LIVENESS_LIMIT:
        reasons.append((DEFER, f"{name}: liveness evidence is older than 6 hours (checked {checked})"))
    if status == "listed" and when.astimezone(LOCAL_ZONE).date() != moment.astimezone(LOCAL_ZONE).date():
        reasons.append((DEFER, f"{name}: listed in a capture from another day ({checked}, New York time)"))
    return reasons


def _posting_reasons(item, scope_boards, acknowledged, moment):
    name, checks, reasons = label(item), item.get("checks", {}), []
    if scope_boards is not None and item["board"] not in scope_boards:
        reasons.append((REFUSE, f"{name}: board outside the proposal's scope"))
    missing = ([] if item.get("content_sha256") else ["content hash"]) + \
              [check for check in CHECKS if "evidence" not in checks.get(check, {})]
    if missing:
        reasons.append((DEFER, f"{name}: evidence missing ({', '.join(missing)})"))
    if "live" in checks:
        reasons += _liveness_reasons(name, item["board"], checks["live"], moment)
    location = checks.get("location", {}).get("status")
    if location == "mismatch":
        reasons.append((REFUSE, f"{name}: location mismatch ({item['location']})"))
    elif location == "unclear":
        reasons.append((DEFER, f"{name}: location needs clarification ({item['location']})"))
    authorization = checks.get("authorization", {}).get("status")
    if authorization in ("does-not-sponsor", "citizen-or-clearance"):
        reasons.append((REFUSE, f"{name}: authorization mismatch ({authorization})"))
    elif authorization in ("hedged", "ambiguous"):
        reasons.append((ESCALATE, f"{name}: sponsorship wording is {authorization}; the approver reads the full "
                                  "passage and may ask the employer's recruiting team"))
    elif authorization == "silent" and name not in acknowledged:
        reasons.append((DEFER, f"{name}: sponsorship unknown and not acknowledged in the decision"))
    return reasons


def _one_line(text):
    """Posting text is input data: it may not add lines, headings or list items to the list."""
    return " ".join(str(text).split())


def _approved_list(proposal, decision, current, now):
    batch = proposal["batch"]
    lines = [
        f"# Approved list {proposal['id']}",
        "",
        "The agent applies to nothing. These postings are for checking by hand.",
        "",
        f"- Action: {proposal['action']}",
        f"- Proposal fingerprint (SHA-256): `{current}`",
        f"- Decision {decision['decision_id']}: {decision['verdict']}, by {decision['approver']} "
        f"at {decision['decided_at']}",
        f"- Gate ran at {now}. Proposal issued at {proposal['issued_at']}, expires at {proposal['expires_at']}",
        f"- Batch {batch['index']}: {batch['size']} postings of {batch['queue_total']} in the queue; deferred keys: "
        f"{', '.join(batch['deferred_keys']) or 'none'}",
        f"- Rollback: {proposal['rollback']}",
        "- Receipt: proposals/decisions.jsonl",
    ]
    for number, item in enumerate(proposal["items"], 1):
        checks = item["checks"]
        live, pay = checks["live"], checks["pay"]
        authorization = checks["authorization"]
        shown_live = (f"listed as of {live['checked_at']}" if live["status"] == "listed"
                      else f"HTTP 200 at its own address, checked {live['checked_at']}")
        shown_authorization = ("sponsorship unknown (acknowledged in the decision)"
                               if authorization["status"] == "silent"
                               else f"{authorization['status']}: {_one_line(authorization.get('passage', ''))}")
        shown_pay = {"stated": _one_line(pay.get("passage", "")),
                     "placeholder": f"{_one_line(pay.get('passage', ''))} (pay unverified)",
                     "not stated": "pay not stated"}[pay["status"]]
        lines += [
            "",
            f"## {number}. {_one_line(item['title'])}",
            "",
            f"- Posting: {_one_line(label(item))}",
            f"- URL: {_one_line(item['url'])}",
            f"- Content hash: `{item['content_sha256']}`",
            f"- Live: {shown_live}",
            f"- Location: {_one_line(item['location'])} ({checks['location']['status']})",
            f"- Authorization: {shown_authorization}",
            f"- Pay: {shown_pay}",
            "- Evidence: " + "; ".join(f"{check} `{_one_line(checks[check]['evidence']['path'])}` "
                                       f"({checks[check]['evidence']['sha256'][:12]}…)" for check in CHECKS),
        ]
    return "\n".join(lines) + "\n"


def decide(proposal, decision, *, root, now):
    """Run the gate once. Returns the outcome, every reason, and the path written (or None)."""
    moment = _time(now, "now")
    root = Path(root)
    receipts = root / "proposals" / "decisions.jsonl"
    used = _used_decision_ids(receipts)
    current = fingerprint(proposal)
    proposal_id = proposal.get("id")
    target = f"approved/{proposal_id}.md"
    reasons = []
    if (root / "PAUSE").exists():
        reasons.append((DEFER, "the project is paused (a PAUSE file is present)"))
    if decision is None:
        reasons.append((DEFER, "awaiting the approver's decision"))
    else:
        reasons += _decision_reasons(proposal, decision, current, used)
    if not _plain_id(proposal_id):
        reasons.append((REFUSE, f"proposal ID is not a plain name: {proposal_id!r}"))
    elif (root / target).exists():
        reasons.append((REFUSE, f"approved list already written: {target}"))
    if proposal.get("target") != target:
        reasons.append((REFUSE, f"target is not {target}: {proposal.get('target')!r}"))
    if moment >= _time(proposal["expires_at"], "expires_at"):
        reasons.append((REFUSE, f"approval expired at {proposal['expires_at']}"))
    if len(proposal["items"]) > REVIEW_BUDGET:
        reasons.append((DEFER, f"the batch has {len(proposal['items'])} postings; the review budget is {REVIEW_BUDGET}"))
    scope = proposal.get("scope")
    scope_boards = scope.get("boards") if isinstance(scope, dict) else None
    acknowledged = set((decision or {}).get("acknowledged") or ())
    for item in proposal["items"]:
        reasons += _posting_reasons(item, scope_boards, acknowledged, moment)
    kinds = {kind for kind, _ in reasons}
    outcome = ("REFUSED" if REFUSE in kinds else "ESCALATED" if ESCALATE in kinds
               else "DEFERRED" if DEFER in kinds else "APPROVED")
    published = None
    if outcome == "APPROVED":
        (root / "approved").mkdir(parents=True, exist_ok=True)
        with open(root / target, "x", encoding="utf-8") as fh:
            fh.write(_approved_list(proposal, decision, current, now))
        published = target
    receipt = {"gate_ran_at": now, "proposal_id": proposal_id, "proposal_fingerprint": current,
               "decision_id": (decision or {}).get("decision_id"), "verdict": (decision or {}).get("verdict"),
               "approver": (decision or {}).get("approver"), "decided_at": (decision or {}).get("decided_at"),
               "decision_fingerprint": (decision or {}).get("fingerprint"), "outcome": outcome,
               "reasons": [text for _, text in reasons], "published": published}
    receipts.parent.mkdir(parents=True, exist_ok=True)
    with open(receipts, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(receipt, sort_keys=True, ensure_ascii=False) + "\n")
    return {"outcome": outcome, "reasons": [text for _, text in reasons], "published": published}
