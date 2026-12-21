"""The gate: the student's verdicts, bound to the exact page they read (the student's rule 11;
DESIGN.md 5.6; Phase 2 plan, Task 11; INTERFACE.md, gate).

  new_proposal(proposal_id, results, *, issued_at)   at most 8 postings; expires 24 hours after issue
  review_page(proposal) -> (page, fingerprint)        deterministic Markdown; fingerprint = SHA-256 of its bytes
  decide(proposal, *, fingerprint, verdicts, acknowledged=(), approver, now, root)

Rule 11, in the student's words: "Keep all five JS5 rules. I'm the sole approver. Each review covers
at most eight postings and expires 24 hours after issue. The open-status check must be at most six
hours old at publication. I must acknowledge every sponsorship unknown item. My decision applies to
the SHA-256 of the exact review page I saw."

decide() collects every reason. Nothing is accepted, and nothing shortlisted, when the fingerprint
is not the page's SHA-256 now ("fingerprint differs"), the approver is not SOLE_APPROVER, now is more
than 24 hours after issued_at ("proposal expired"; exactly 24 hours is not), the proposal already has
an accepted decision ("already decided"), or a verdict or acknowledgement names a posting the
proposal does not hold or a verdict that is not approve, refuse or defer. Otherwise each posting is
decided, refusal before deferral (JS5's order):
- refused: a refuse verdict; approve on a ruled-out result (a hard mismatch); or open state gone;
- deferred: no verdict (a ruled-out result needs none: it is listed under ruled_out); a defer
  verdict; open status missing, unverified or more than 6 hours before now ("open-status check too
  old"); or a sponsorship unknown (a decision flag starting "sponsorship:") not acknowledged;
- shortlisted: approve, with none of the above.
Only an accepted decision writes shortlist/shortlist.json (a temporary file, then a rename). Every
decision, accepted or not, is appended to proposals/decisions.jsonl and never rewritten.

Claude Code's calls where the plan is silent: the page also shows the SHA-256 of the proposal's
canonical JSON, so a change the page does not show still changes the page and its fingerprint; a
verdict key is "<board> <key>", split at the first space, since an Ashby key is a URL; a shortlist
entry already listed is not listed again; times are UTC, YYYY-MM-DDTHH:MM:SSZ."""

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from fineprint.decide import FAILS, OUTCOMES
from fineprint.loop import text_sha256
from fineprint.policy import own_address
from fineprint.tools import CATEGORIES, NOT_STATED

SOLE_APPROVER = "Suketh Reddy Produtoor"
MAX_POSTINGS = 8
EXPIRY = dt.timedelta(hours=24)
OPEN_STATUS_MAX_AGE = dt.timedelta(hours=6)
VERDICTS = ("approve", "refuse", "defer")
OPEN_STATES = ("open", "gone", "unverified")
PROPOSAL_SCHEMA = "fineprint-proposal/1"
SHORTLIST_SCHEMA = "fineprint-shortlist/1"
DECISIONS = "proposals/decisions.jsonl"
SHORTLIST = "shortlist/shortlist.json"
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
_PROPOSAL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
RULED_OUT, WORTH, NEEDS = "ruled out", "worth a look", "needs a person"


def parse_time(text):
    """A UTC time, YYYY-MM-DDTHH:MM:SSZ, as an aware datetime; ValueError otherwise."""
    if not isinstance(text, str) or not _TIME.fullmatch(text):
        raise ValueError(f"a time is YYYY-MM-DDTHH:MM:SSZ (UTC), not {text!r}")
    return dt.datetime.strptime(text, TIME_FORMAT).replace(tzinfo=dt.timezone.utc)


def _time_text(moment):
    return moment.strftime(TIME_FORMAT)


def verdict_key(result):
    posting = result.get("posting") or {}
    return f"{posting.get('board')} {posting.get('key')}"


def split_key(key):
    """("board", "key") from a verdict key, split at the first space."""
    board, _, posting_key = str(key).partition(" ")
    return board, posting_key


# The proposal --------------------------------------------------------------------------------

def new_proposal(proposal_id, results, *, issued_at):
    """A proposal of 1 to 8 results (read_posting's outcomes, each with its posting under "posting").
    Raises ValueError for anything else."""
    if not isinstance(proposal_id, str) or not _PROPOSAL_ID.fullmatch(proposal_id):
        raise ValueError(f"a proposal ID is letters, digits, '.', '_' or '-', not {proposal_id!r}")
    issued = parse_time(issued_at)
    results = list(results)
    if not results:
        raise ValueError("a proposal holds at least one posting")
    if len(results) > MAX_POSTINGS:
        raise ValueError(f"a proposal holds at most {MAX_POSTINGS} postings (rule 11), not {len(results)}")
    postings, keys = [], []
    for index, found in enumerate(results, start=1):
        posting = found.get("posting") if isinstance(found, dict) else None
        if not isinstance(posting, dict) or not all(isinstance(posting.get(k), str) and posting.get(k)
                                                    for k in ("board", "key")):
            raise ValueError(f"result {index} has no posting with a board and a key")
        decision = found.get("decision")
        if not isinstance(decision, dict) or decision.get("outcome") not in OUTCOMES:
            raise ValueError(f"result {index} ({verdict_key(found)}) has no decision")
        key = verdict_key(found)
        if key in keys:
            raise ValueError(f"{key} is in the proposal twice")
        keys.append(key)
        try:
            copied = json.loads(json.dumps(found, ensure_ascii=False, allow_nan=False))
        except (TypeError, ValueError) as error:
            raise ValueError(f"result {index} ({key}) is not plain JSON: {error}") from None
        postings.append({"verdict_key": key, "result": copied})
    return {"schema": PROPOSAL_SCHEMA, "proposal_id": proposal_id, "issued_at": issued_at,
            "expires_at": _time_text(issued + EXPIRY), "approver": SOLE_APPROVER, "postings": postings}


def content_sha256(proposal):
    """The SHA-256 of the proposal's canonical JSON (keys sorted, no spaces)."""
    canonical = json.dumps(proposal, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# The page ------------------------------------------------------------------------------------

def _one_line(text):
    return " ".join(str(text if text is not None else "").split())


def _address(posting):
    own = own_address(posting)
    if own:
        return f"{own} (the board's record of this posting; the open-status check reads it)"
    key = posting.get("key")
    if isinstance(key, str) and key.startswith("https://"):
        return f"{key} (the posting's page on the board)"
    return "none (no own address)"


def _open_line(found):
    status = found.get("open_status")
    if not isinstance(status, dict):
        if (found.get("decision") or {}).get("outcome") == RULED_OUT:
            return "not checked (a ruled-out posting needs no open-status check)"
        return "not checked: the posting is deferred until a check at most 6 hours old shows it open"
    evidence = status.get("evidence") or {}
    return (f"{_one_line(status.get('state'))}, checked {_one_line(status.get('checked_at'))} "
            f"({_one_line(status.get('source'))}; evidence `{_one_line(evidence.get('path'))}`, "
            f"SHA-256 `{_one_line(evidence.get('sha256'))}`)")


def _record_line(category, record):
    if record.get("kind") == "abstain":
        reason = _one_line(record.get("reason"))
        return f"- {category}: no record: {'not stated in the posting' if reason == NOT_STATED else reason}"
    line = (f"- {category} ({_one_line(record.get('strength'))}): \"{_one_line(record.get('quote'))}\" "
            f"from the {_one_line(record.get('source_field'))}")
    if record.get("alternatives"):
        line += f"; paths: {json.dumps(record['alternatives'], sort_keys=True, ensure_ascii=False)}"
    if record.get("value"):
        line += f"; value: {json.dumps(record['value'], sort_keys=True, ensure_ascii=False)}"
    if record.get("flags"):
        line += f"; flags: {'; '.join(_one_line(flag) for flag in record['flags'])}"
    return line


def _posting_section(number, entry):
    found = entry["result"]
    posting, decision = found.get("posting") or {}, found.get("decision") or {}
    outcome = decision.get("outcome")
    title = _one_line(posting.get("title")) or "(no title)"
    needs = "ruled out: no verdict needed" if outcome == RULED_OUT else "needs your verdict"
    sha = posting.get("text_sha256") or (text_sha256(posting) if isinstance(posting.get("description"), str) else None)
    lines = [f"## {number}. {title} ({needs})", "",
             f"- Verdict key: `{entry['verdict_key']}`",
             f"- Board and key: {_one_line(posting.get('board'))} {_one_line(posting.get('key'))}",
             f"- Location field: {_one_line(posting.get('location'))}",
             f"- Address: {_address(posting)}",
             f"- Captured: {_one_line(posting.get('captured_at'))}; text SHA-256 `{_one_line(sha)}`",
             f"- Open status: {_open_line(found)}",
             f"- How the reading ended: {_one_line(found.get('exit'))}: {_one_line(found.get('reason'))}",
             "", f"**Fine Print's decision: {outcome}.** Only code decides it, by the student's rules 2 to 9.", ""]
    if outcome == RULED_OUT:
        failing = [reason for reason in decision.get("reasons") or () if f": {FAILS}: " in str(reason)]
        lines.append("What rules Alex out (the quote is the posting's):")
        lines += [f"- {_one_line(reason)}" for reason in failing] or ["- (no failing line; see the reasons)"]
        lines.append("")
    lines.append("Reasons (code's comparison with Alex's documented background):")
    lines += [f"- {_one_line(reason)}" for reason in decision.get("reasons") or ()] or ["- (none)"]
    flags = [_one_line(flag) for flag in decision.get("flags") or ()]
    lines += ["", "Flags and every \"I cannot tell\":"]
    lines += [f"- {flag}" for flag in flags] or ["- (none)"]
    unknown = [flag for flag in flags if flag.startswith("sponsorship:")]
    if unknown:
        lines.append(f"- Sponsorship unknown: to shortlist this posting, acknowledge it (`{entry['verdict_key']}`).")
    resolved = found.get("resolved") if isinstance(found.get("resolved"), dict) else {}
    order = [c for c in CATEGORIES if c in resolved] + sorted(c for c in resolved if c not in CATEGORIES)
    lines += ["", "What the reader recorded (each quote passed the quote check):"]
    lines += [_record_line(category, resolved[category]) for category in order
              if isinstance(resolved[category], dict)] or ["- (nothing)"]
    if found.get("unresolved"):
        lines.append(f"- unresolved: {', '.join(_one_line(c) for c in found['unresolved'])}")
    return lines + [""]


def review_page(proposal):
    """(page, fingerprint): the Markdown the approver reads, and the SHA-256 of its UTF-8 bytes."""
    postings = proposal["postings"]
    verdicts_needed = [e for e in postings if (e["result"].get("decision") or {}).get("outcome") != RULED_OUT]
    lines = [f"# Review page: proposal {proposal['proposal_id']}", "",
             f"Issued {proposal['issued_at']}; expires {proposal['expires_at']} (24 hours, rule 11). "
             f"Approver: {SOLE_APPROVER}, the sole approver (rule 11).",
             f"Proposal content SHA-256: `{content_sha256(proposal)}` (the proposal's canonical JSON; any change to "
             f"the proposal changes this page and its fingerprint).", "",
             f"{len(postings)} postings; {len(verdicts_needed)} need a verdict: approve, refuse or defer. A ruled-out "
             f"posting needs none; defer it to move it to review. Only an approved posting that is open (checked at "
             f"most 6 hours before your decision) and whose sponsorship unknown you acknowledge is shortlisted. "
             f"Your decision applies to the SHA-256 of this page's bytes; the command that shows you this page "
             f"prints it.", ""]
    for number, entry in enumerate(postings, start=1):
        lines += _posting_section(number, entry)
    page = "\n".join(lines).rstrip("\n") + "\n"
    return page, hashlib.sha256(page.encode("utf-8")).hexdigest()


# The decision --------------------------------------------------------------------------------

def _decisions(root):
    path = Path(root) / DECISIONS
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries


def _append_decision(root, entry):
    path = Path(root) / DECISIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def _write_shortlist(root, proposal, fingerprint, keys, decided_at):
    path = Path(root) / SHORTLIST
    if path.exists():
        document = json.loads(path.read_text(encoding="utf-8"))
    else:
        document = {"schema": SHORTLIST_SCHEMA, "entries": []}
    listed = {(entry.get("board"), entry.get("key")) for entry in document["entries"]}
    by_key = {entry["verdict_key"]: entry["result"] for entry in proposal["postings"]}
    for key in keys:
        posting = by_key[key].get("posting") or {}
        pair = (posting.get("board"), posting.get("key"))
        if pair in listed:
            continue
        listed.add(pair)
        document["entries"].append({"board": pair[0], "key": pair[1], "title": posting.get("title"),
                                    "proposal_id": proposal["proposal_id"], "fingerprint": fingerprint,
                                    "decided_at": decided_at})
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".partial")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.remove(temp)
        raise


def _proposal_problems(proposal, fingerprint, verdicts, acknowledged, approver, now, root, actual):
    problems = []
    if fingerprint != actual:
        problems.append(f"fingerprint differs: the page as it is now has SHA-256 {actual}, not {fingerprint}; "
                        f"read the page again")
    if approver != SOLE_APPROVER:
        problems.append(f"approver {approver!r} is not the sole approver, {SOLE_APPROVER} (rule 11)")
    try:
        moment = parse_time(now)
        if moment > parse_time(proposal["issued_at"]) + EXPIRY:
            problems.append(f"proposal expired: issued {proposal['issued_at']}, expired {proposal['expires_at']} "
                            f"(24 hours, rule 11); now is {now}")
    except ValueError as error:
        problems.append(f"the decision time cannot be read: {error}")
    keys = [entry["verdict_key"] for entry in proposal["postings"]]
    unknown = sorted(str(key) for key in verdicts if key not in keys)
    if unknown:
        problems.append(f"verdicts name postings the proposal does not hold: {', '.join(unknown)}")
    bad = sorted(f"{key}: {value!r}" for key, value in verdicts.items() if key in keys and value not in VERDICTS)
    if bad:
        problems.append(f"a verdict is approve, refuse or defer, not {'; '.join(bad)}")
    stray = sorted(str(key) for key in acknowledged if key not in keys)
    if stray:
        problems.append(f"acknowledged names postings the proposal does not hold: {', '.join(stray)}")
    earlier = [entry for entry in _decisions(root)
               if entry.get("proposal_id") == proposal["proposal_id"] and entry.get("accepted")]
    if earlier:
        problems.append(f"already decided: proposal {proposal['proposal_id']} was decided at {earlier[0].get('now')}; "
                        f"a proposal is decided once")
    return problems


def _posting_verdict(entry, said, acknowledged, moment):
    """(bucket, reason) for one posting: refused before deferred before shortlisted."""
    found = entry["result"]
    key = entry["verdict_key"]
    outcome = (found.get("decision") or {}).get("outcome")
    status = found.get("open_status") if isinstance(found.get("open_status"), dict) else None
    state = status.get("state") if status else None
    if said == "refuse":
        return "refused", f"{key}: refused by the approver"
    if said == "approve" and outcome == RULED_OUT:
        return "refused", f"{key}: refused: approve on a ruled out result (a hard mismatch)"
    if state == "gone":
        return "refused", f"{key}: refused: the posting is gone at its address ({status.get('checked_at')})"
    if said is None:
        if outcome == RULED_OUT:
            return "ruled_out", f"{key}: ruled out; no verdict needed"
        return "deferred", f"{key}: deferred: no verdict"
    if said == "defer":
        return "deferred", f"{key}: deferred by the approver"
    if status is None:
        return "deferred", f"{key}: deferred: no open-status check"
    if state != "open":
        return "deferred", f"{key}: deferred: open status {state}"
    try:
        checked = parse_time(status.get("checked_at"))
    except ValueError:
        return "deferred", f"{key}: deferred: the open-status time cannot be read"
    if checked > moment:
        return "deferred", f"{key}: deferred: the open-status check is dated after the decision"
    if moment - checked > OPEN_STATUS_MAX_AGE:
        return "deferred", (f"{key}: deferred: open-status check too old (checked {status.get('checked_at')}, "
                            f"more than 6 hours before the decision)")
    unknown = [flag for flag in (found.get("decision") or {}).get("flags") or ()
               if str(flag).startswith("sponsorship:")]
    if unknown and key not in acknowledged:
        return "deferred", f"{key}: deferred: sponsorship unknown not acknowledged ({unknown[0]})"
    return "shortlisted", f"{key}: shortlisted"


def decide(proposal, *, fingerprint, verdicts, acknowledged=(), approver, now, root):
    """The approver's decision on a proposal. Returns {"accepted", "shortlisted", "deferred", "refused",
    "ruled_out", "reasons"}; the lists hold verdict keys."""
    verdicts = dict(verdicts or {})
    acknowledged = list(acknowledged or ())
    _page, actual = review_page(proposal)
    outcome = {"accepted": False, "shortlisted": [], "deferred": [], "refused": [], "ruled_out": [], "reasons": []}
    problems = _proposal_problems(proposal, fingerprint, verdicts, acknowledged, approver, now, root, actual)
    if problems:
        outcome["reasons"] = problems
    else:
        moment = parse_time(now)
        outcome["accepted"] = True
        for entry in proposal["postings"]:
            bucket, reason = _posting_verdict(entry, verdicts.get(entry["verdict_key"]), acknowledged, moment)
            outcome[bucket].append(entry["verdict_key"])
            outcome["reasons"].append(reason)
        if outcome["shortlisted"]:
            _write_shortlist(root, proposal, fingerprint, outcome["shortlisted"], now)
    _append_decision(root, {"proposal_id": proposal.get("proposal_id"), "fingerprint": fingerprint,
                            "page_sha256": actual, "approver": approver, "now": now, "verdicts": verdicts,
                            "acknowledged": acknowledged, **outcome})
    return outcome
