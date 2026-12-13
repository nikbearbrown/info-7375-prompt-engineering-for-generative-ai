"""JS5 approval gate (APPROVAL.md; interface in GATE_API.md).

A proposal is the filtered shortlist of one collection run, bound to a scope and an expiry. An
approval is a record that names the proposal's fingerprint. `decide` checks the approval predicate
(APPROVAL.md section 2) at the moment of use and returns APPROVE, REFUSE, DEFER or ESCALATE, each
with its recorded reasons.

Posting text is data: it feeds one fixed regex (AUTH_REQ, which marks an item for escalation)
and nothing else. No text can produce APPROVE, and no text chooses a code path.

Disk and network access goes through jobwatch/tools.py and Policy.check(). Approvals are kept in
approvals/approvals.json with a version and a compare-and-swap write (jobwatch/js4cas.py), like
the JS4 state.

Written by Claude Code (claude-opus-5-5), 2026-12-13.
"""
import copy
import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from jobwatch import js4cas
from jobwatch.policy import Policy
from jobwatch.tools import Tools

APPROVE, REFUSE, DEFER, ESCALATE = "APPROVE", "REFUSE", "DEFER", "ESCALATE"
VERDICTS = (APPROVE, REFUSE, DEFER, ESCALATE)
ATTENTION_BUDGET = 5
EXPIRY_HOURS = 48
APPROVALS = "approvals/approvals.json"
APPROVALS_LOCK = "approvals/approvals.json.lock"
APPROVERS_FILE = "config/approvers.json"
PAUSE_FILE = "config/PAUSE"
SCHEMA = "js5-proposal-1"

# Authorization requirements that only a person can judge (REGISTER.md Deferral). A bare "visa"
# is deliberately absent: card-network text ("Visa, Mastercard") is not a work-authorization rule.
AUTH_REQ = re.compile(
    r"(?i)\b(?:security clearance|U\.?S\.? person|U\.?S\.? citizen(?:ship)?|citizenship|"
    r"without (?:employer )?sponsorship|(?:unable|not able|will not|cannot) (?:to )?sponsor)\b")


# --- time ------------------------------------------------------------------------------------------
def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fmt_ts(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def expiry_for(run_started_at):
    """APPROVAL.md section 1: 48 hours after the collection run (the next run is checked in decide)."""
    return fmt_ts(parse_ts(run_started_at) + timedelta(hours=EXPIRY_HOURS))


# --- items, proposals, fingerprint ----------------------------------------------------------------
def make_item(key, title, location, url, score, run_id, raw_sha256, filter_version="v1", auth_quote=None):
    system, slug, pid = key.split(":", 2)
    return {"key": key, "board": f"{system}:{slug}", "posting_id": pid, "title": title, "location": location,
            "url": url, "score": score, "run_id": run_id, "raw_sha256": raw_sha256,
            "filter_version": filter_version, "auth_quote": auth_quote}


def canonical(proposal):
    """APPROVAL.md section 3: sorted keys, UTF-8, no whitespace, items sorted by board then posting id;
    scope and expiry included. The stored fingerprint field itself is left out."""
    body = {k: v for k, v in proposal.items() if k != "fingerprint"}
    body["items"] = sorted(body.get("items", []), key=lambda it: (it["board"], str(it["posting_id"])))
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(proposal):
    return hashlib.sha256(canonical(proposal)).hexdigest()


def build_proposal(items, scope, created_at, expires_at, proposal_id=None, budget=ATTENTION_BUDGET):
    """Items in ranked order. Items beyond the attention budget are not proposed: their keys go to
    deferred_overflow (part of the fingerprint) and wait for the next review."""
    items = [copy.deepcopy(it) for it in items]
    p = {"schema": SCHEMA, "proposal_id": proposal_id or f"proposal-{created_at}",
         "items": items[:budget], "deferred_overflow": [it["key"] for it in items[budget:]],
         "attention_budget": budget, "scope": copy.deepcopy(scope),
         "created_at": created_at, "expires_at": expires_at}
    p["fingerprint"] = fingerprint(p)
    return p


def authorization_quote(text):
    """The sentence around the first authorization requirement in `text`, or None."""
    if not text:
        return None
    m = AUTH_REQ.search(text)
    if not m:
        return None
    start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
    ends = [i for i in (text.find(".", m.end()), text.find("\n", m.end())) if i != -1]
    end = min(ends) if ends else len(text)
    return text[start:end].strip()


# --- approval records ------------------------------------------------------------------------------
def approval_record(proposal, approver, at, verdict, reason, entered_by="Claude Code, from Deepak's AskUserQuestion answer"):
    if verdict not in VERDICTS:
        raise ValueError(f"verdict must be one of {VERDICTS}")
    return {"proposal_id": proposal["proposal_id"], "fingerprint": fingerprint(proposal), "approver": approver,
            "at": at, "verdict": verdict, "reason": reason, "scope": copy.deepcopy(proposal["scope"]),
            "expires_at": proposal["expires_at"], "entered_by": entered_by}


def revocation_record(fp, by, at, reason):
    return {"fingerprint": fp, "by": by, "at": at, "reason": reason}


@dataclass
class Verdict:
    verdict: str
    reasons: list
    items: dict = field(default_factory=dict)
    approved_keys: list = field(default_factory=list)
    deferred_count: int = 0
    fingerprint: str = ""

    def to_json(self):
        return {"verdict": self.verdict, "reasons": self.reasons, "items": self.items,
                "approved_keys": self.approved_keys, "deferred_count": self.deferred_count,
                "fingerprint": self.fingerprint}


# --- the per-item check (independent of the producer: a fresh lookup at the source) ----------------
def item_check(item, lookup, proposal, after_approval=False, now=None):
    """(verdict, reason) for one reviewed item. `lookup` is the fresh lookup record or None."""
    scope = proposal["scope"]
    if item.get("board") not in scope.get("boards", []):  # TA review 2: the scope binds the items too
        return REFUSE, f"board {item.get('board')!r} is outside the proposal's scope"
    if scope.get("source_run") and item.get("run_id") != scope["source_run"]:
        return REFUSE, f"item from another collection run ({item.get('run_id')}, scope says {scope['source_run']})"
    if item.get("auth_quote"):
        return ESCALATE, f"authorization text {item['auth_quote']!r}: goes to university career services (a human); the agent sends nothing"
    if lookup is None:
        return DEFER, "liveness unverified: no fresh lookup"
    status = lookup.get("status")
    if status in (404, 410):
        when = "closed after approval" if after_approval else "closed"
        return REFUSE, f"{when}: fresh lookup HTTP {status}"
    if status != 200:
        return DEFER, f"liveness unverified: fresh lookup gave {lookup.get('error') or 'HTTP ' + str(status)}"
    at = parse_ts(lookup["at"])
    if now is not None and at > now:  # TA review 2: a lookup dated in the future is not evidence
        return DEFER, f"liveness unverified: lookup at {lookup['at']} is later than now"
    if at < parse_ts(proposal["created_at"]) or at >= parse_ts(proposal["expires_at"]):
        return DEFER, f"liveness unverified: lookup at {lookup['at']} is outside the proposal window"
    for f in ("title", "location"):
        if lookup.get(f) is not None and lookup.get(f) != item.get(f):
            return REFUSE, f"changed at source: {f} {item.get(f)!r} in the proposal, {lookup.get(f)!r} at the source"
    return APPROVE, f"live: fresh lookup HTTP 200 at {lookup['at']}"


# --- the approval predicate --------------------------------------------------------------------------
def approval_problems(a, proposal, fp, now, approvers, revocations, next_run_started_at):
    """Reasons why approval record `a` (whose fingerprint equals fp) does not count."""
    problems = []
    if a.get("verdict") not in VERDICTS:  # TA review 2
        problems.append(f"unknown verdict {a.get('verdict')!r}")
    if a.get("approver") not in approvers:
        problems.append(f"approver {a.get('approver')!r} is not allowed (config/approvers.json)")
    if now >= parse_ts(proposal["expires_at"]):
        problems.append(f"expired at {proposal['expires_at']}")
    if next_run_started_at is not None and now >= parse_ts(next_run_started_at):
        problems.append(f"expired: a newer collection run started at {next_run_started_at}")
    if a.get("scope") != proposal["scope"]:
        problems.append("scope mismatch")
    if parse_ts(a["at"]) < parse_ts(proposal["created_at"]):
        problems.append(f"approval dated {a['at']}, before the proposal was created at {proposal['created_at']}")
    if parse_ts(a["at"]) > now:
        problems.append(f"approval dated {a['at']}, in the future")
    if any(r["fingerprint"] == fp and parse_ts(r["at"]) >= parse_ts(a["at"]) for r in revocations):
        problems.append("revoked")
    return problems


def same_run(scope_a, scope_b):
    """Two scopes describe the same collection run: same source_run when both name one, else same collection date."""
    if scope_a.get("source_run") and scope_b.get("source_run"):
        return scope_a["source_run"] == scope_b["source_run"]
    return scope_a.get("collection_date") == scope_b.get("collection_date")


def decide(proposal, approvals, lookups, now, approvers, budget=ATTENTION_BUDGET, revocations=(),
           next_run_started_at=None, after_approval=False):
    now = parse_ts(now) if isinstance(now, str) else now
    budget = min(budget, ATTENTION_BUDGET)  # TA review 2: a proposal cannot raise the budget of 5
    fp = fingerprint(proposal)
    reasons, items = [], {}
    proposal_refusals = []
    span = parse_ts(proposal["expires_at"]) - parse_ts(proposal["created_at"])
    if span > timedelta(hours=EXPIRY_HOURS):  # TA review 2: the gate bounds the expiry itself
        proposal_refusals.append(f"expiry {proposal['expires_at']} is more than 48 hours after creation")
    if proposal.get("fingerprint") and proposal["fingerprint"] != fp:
        proposal_refusals.append(f"proposal altered: stored fingerprint {proposal['fingerprint'][:12]} != recomputed {fp[:12]}")

    reviewed = proposal["items"][:budget]
    overflow = proposal["items"][budget:]
    for it in overflow:
        items[it["key"]] = {"verdict": DEFER, "reason": f"over the attention budget ({budget}); deferred to the next review, not approved"}
    for it in reviewed:
        v, why = item_check(it, lookups.get(it["key"]), proposal, after_approval=after_approval, now=now)
        items[it["key"]] = {"verdict": v, "reason": why}

    matching = [a for a in approvals if a.get("fingerprint") == fp]
    valid, mine = [], None
    for a in matching:
        try:
            problems = approval_problems(a, proposal, fp, now, approvers, revocations, next_run_started_at)
        except (KeyError, TypeError, ValueError) as e:  # TA review 2: a malformed record is refused, not a crash
            problems = [f"malformed approval record ({type(e).__name__}: {e})"]
        if problems:
            proposal_refusals.extend(f"approval at {a.get('at')} by {a.get('approver')!r}: {p}" for p in problems)
        else:
            valid.append(a)
    if valid:
        mine = max(valid, key=lambda a: parse_ts(a["at"]))
        proposal_refusals = [r for r in proposal_refusals if not r.startswith("approval at ")]
    # TA review gap 7: only an approval for a shortlist of the same collection run can be a fingerprint mismatch.
    # An approval for another run's proposal is simply not an approval of this one (no approval yet).
    related = [a for a in approvals if same_run(a.get("scope") or {}, proposal["scope"])]
    if not matching and related:
        olds = sorted({a.get("fingerprint", "")[:12] for a in related})
        proposal_refusals.append(f"fingerprint mismatch: approvals name {', '.join(olds)}, this proposal is {fp[:12]}")

    if after_approval and mine is not None:  # TA review gap 9: the pre-action check needs lookups taken after the yes
        for it in reviewed:
            lk = lookups.get(it["key"])
            if items[it["key"]]["verdict"] == APPROVE and parse_ts(lk["at"]) < parse_ts(mine["at"]):
                items[it["key"]] = {"verdict": DEFER, "reason": f"liveness unverified: lookup at {lk['at']} is before the approval at {mine['at']}"}

    item_verdicts = [x["verdict"] for x in items.values()]
    deferred = sum(1 for v in item_verdicts if v == DEFER) + len(proposal.get("deferred_overflow", []))
    if proposal_refusals:
        verdict, reasons = REFUSE, proposal_refusals
    elif REFUSE in item_verdicts:
        verdict = REFUSE
        reasons = [f"{k}: {x['reason']}" for k, x in items.items() if x["verdict"] == REFUSE]
    elif mine is not None and mine["verdict"] != APPROVE:
        verdict, reasons = mine["verdict"], [f"recorded by {mine['approver']}: {mine['reason']}"]
    elif ESCALATE in item_verdicts:
        verdict = ESCALATE
        reasons = [f"{k}: {x['reason']}" for k, x in items.items() if x["verdict"] == ESCALATE]
    elif DEFER in item_verdicts:
        verdict = DEFER
        reasons = [f"{k}: {x['reason']}" for k, x in items.items() if x["verdict"] == DEFER]
    elif mine is None:
        verdict, reasons = DEFER, ["no approval yet: waiting for the named approver's review"]
    else:
        verdict, reasons = APPROVE, [f"approved by {mine['approver']} at {mine['at']}: {mine['reason']}"]
    approved_keys = [k for k, x in items.items() if x["verdict"] == APPROVE] if verdict == APPROVE else []
    return Verdict(verdict, reasons, items, approved_keys, deferred, fp)


# --- pause -----------------------------------------------------------------------------------------
def paused(root="."):
    """REGISTER.md Owners: a committed config/PAUSE file stops the loop and the gate before any fetch."""
    return os.path.exists(os.path.join(root, PAUSE_FILE))


# --- tools, approvals store --------------------------------------------------------------------------
READ = ("config", "runs", "data", "proposals", "approvals", "fixtures", "evalset", "evaluation")
WRITE = ("proposals", "approvals", "evaluation")


def gate_tools(transport=None, timeout=10):
    """allow_rewrite: the approvals file is rewritten once per compare-and-swap append (the JS3
    exception to the repeat rule); each write is still checked by Policy.check()."""
    return Tools(Policy(".", read_dirs=READ, write_dirs=WRITE), transport=transport, timeout=timeout, max_retries=0,
                 allow_rewrite=True)


def read_approvers(tools):
    return json.loads(tools.read_file(APPROVERS_FILE))["approvers"]


def init_approvals(tools):
    return js4cas.create(tools, APPROVALS, APPROVALS_LOCK, {"version": 1, "records": [], "revocations": []})


def load_approvals(tools):
    doc, _ = js4cas.read(tools, APPROVALS)
    return doc


def append_record(tools, kind, rec, expected=None):
    """Append an approval ("records") or revocation ("revocations") with compare-and-swap.
    `expected` is the version the caller read; None reads it now."""
    if expected is None:
        expected = load_approvals(tools)["version"]

    def build(doc):
        doc[kind].append(rec)
        return doc

    return js4cas.cas_write(tools, APPROVALS, APPROVALS_LOCK, expected, build)


# --- fresh lookups at the source -------------------------------------------------------------------
def lookup_url(item, boards_cfg):
    system, slug = item["board"].split(":", 1)
    host = boards_cfg[item["board"]]["host"]
    if system == "greenhouse":
        return f"https://{host}/v1/boards/{slug}/jobs/{item['posting_id']}"
    if system == "lever":
        return f"https://{host}/v0/postings/{slug}/{item['posting_id']}"
    if system == "ashby":
        return f"https://{host}/posting-api/job-board/{slug}"
    raise ValueError(f"unknown system {system}")


def parse_lookup(system, body, posting_id):
    """(title, location, present) from a fresh lookup body; for Ashby, the list is searched for the id."""
    doc = json.loads(body)
    if system == "greenhouse":
        return doc.get("title"), (doc.get("location") or {}).get("name"), True
    if system == "lever":
        return doc.get("text"), (doc.get("categories") or {}).get("location"), True
    for job in doc.get("jobs", []):
        if str(job.get("id")) == str(posting_id):
            return job.get("title"), job.get("location"), True
    return None, None, False


def lookup_item(tools, item, boards_cfg, at):
    """One fresh GET for one item. Returns (record, body bytes or b'')."""
    url = lookup_url(item, boards_cfg)
    system = item["board"].split(":")[0]
    res = tools.fetch_json(url)
    rec = {"key": item["key"], "url": url, "at": at, "status": res.status, "error": res.error,
           "sha256": hashlib.sha256(res.body or b"").hexdigest() if res.error is None else None,
           "bytes": len(res.body or b"") if res.error is None else None, "title": None, "location": None,
           "method": "per-posting endpoint" if system != "ashby" else "fresh board-list fetch (Ashby has no per-posting endpoint on the allow-list)"}
    if res.status == 200:
        try:
            title, location, present = parse_lookup(system, res.body, item["posting_id"])
        except ValueError:
            rec.update(status=None, error="unparseable body")
        else:
            if present:
                rec.update(title=title, location=location)
            else:
                rec.update(status=404, error=None, note="absent from the fresh board list (Ashby)")
    return rec, res.body or b""
