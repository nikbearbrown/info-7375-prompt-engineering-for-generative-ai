"""Build a JS5 proposal: filter v1.1 kept postings, pre-screened (APPROVAL.md).

Spec: APPROVAL.md sections 1, 2, 4, 6 and 10.

The filter is not reimplemented here: items are the postings that
js4.workers.worker_a (filter v1.1) marks "kept". The pre-screen G1-G4 runs
on every item and records every check; it never stops at the first failure.
"""

import hashlib
import json
import re
from datetime import timedelta, timezone
from pathlib import Path

from agent import policy
from js4 import postings, workers
from js4.compare import parse_time

BOARD = "scaleai"
FILTER_VERSION = "1.1"
PERSONA = "priya-nair (fictional)"
RUN_ID = "js5-proposal"
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

PASS, REFUSE, DEFER, ESCALATE = "pass", "REFUSE", "DEFER", "ESCALATE"
IN_BUDGET = "in_budget"
OVER_BUDGET_REASON = "over attention budget"
SPONSORSHIP_UNSTATED = "sponsorship_unstated"

_RAW_STAMP = re.compile(r"^(\d{8}T\d{6}Z)")
_STATE_SUFFIX = re.compile(r", ([A-Z]{2})$")


def utc_text(moment):
    if moment.tzinfo is None:
        raise ValueError("time has no timezone")
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


# --- Fingerprint (section 2) -------------------------------------------------

def canonical_bytes(proposal):
    body = {k: v for k, v in proposal.items() if k != "fingerprint"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def fingerprint(proposal):
    return hashlib.sha256(canonical_bytes(proposal)).hexdigest()


# --- Pre-screen (section 4, section 10 items 3-5) ----------------------------

def _whole_word(term, text):
    """Case-insensitive match with a word boundary on both sides."""
    pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
    return re.search(pattern, text, re.IGNORECASE) is not None


def screen_text(posting):
    """Title plus body text, tags removed, entities unescaped, lowercased.

    body_text is js3.corpus.html_to_text(content): the field filter R3
    searches together with the title.
    """
    title = posting.get("title") or ""
    body = posting.get("body_text") or ""
    return f"{title} {body}".lower()


def _check(result, reason):
    return {"result": result, "reason": reason}


def check_g1(posting, snapshot_ids):
    if posting["id"] in snapshot_ids:
        return _check(PASS, "id present in the scope raw snapshot")
    return _check(REFUSE, "dead: id not in the scope raw snapshot")


def check_g2(location, gate_cfg):
    parts = [part.strip() for part in (location or "").split(";")]
    parts = [part for part in parts if part]
    for part in parts:
        for term in gate_cfg["pass_location_terms"]:
            if _whole_word(term, part):
                return _check(PASS, f"location part {part!r} matches "
                                    f"{term!r}")
    states = set(gate_cfg["us_state_codes"])
    for part in parts:
        match = _STATE_SUFFIX.search(part)
        if match and match.group(1) in states:
            return _check(ESCALATE, f"US location {part!r} outside Boston "
                                    "and not remote: relocation is the "
                                    "candidate's decision")
        for name in gate_cfg["us_names"]:
            if _whole_word(name, part):
                return _check(ESCALATE, f"US location {part!r} names "
                                        f"{name!r}: relocation is the "
                                        "candidate's decision")
    return _check(REFUSE, f"location {location!r} is not Boston, remote, "
                          "or in the US")


def check_g3(text, gate_cfg):
    for term in gate_cfg["g3_refuse_terms"]:
        if term.lower() in text:
            return _check(REFUSE, f"text contains {term!r}")
    return _check(PASS, "no clearance term in title or body")


def check_g4(text, gate_cfg):
    for term in gate_cfg["g4_refuse_terms"]:
        if term.lower() in text:
            return _check(REFUSE, f"sponsorship unavailable: {term!r}")
    for term in gate_cfg["g4_escalate_terms"]:
        if term.lower() in text:
            return _check(ESCALATE, f"mentions {term!r}: a question for "
                                    "the candidate")
    return _check(PASS, "sponsorship not mentioned")


def combine(results):
    for outcome in (REFUSE, ESCALATE, DEFER):
        if outcome in results:
            return outcome
    return PASS


def prescreen(posting, snapshot_ids, gate_cfg):
    text = screen_text(posting)
    checks = {
        "G1": check_g1(posting, snapshot_ids),
        "G2": check_g2(posting.get("location"), gate_cfg),
        "G3": check_g3(text, gate_cfg),
        "G4": check_g4(text, gate_cfg),
    }
    flags = []
    if checks["G4"]["result"] == PASS:
        flags.append(SPONSORSHIP_UNSTATED)
    return {"result": combine([c["result"] for c in checks.values()]),
            "checks": checks, "flags": flags}


# --- Attention budget (section 6) --------------------------------------------

def budget_order_key(item):
    updated = parse_time(item["updated_at"]).timestamp() \
        if item.get("updated_at") else float("-inf")
    return (-item["score"], -updated, item["id"])


def apply_budget(items, budget):
    ordered = sorted(items, key=budget_order_key)
    for index, item in enumerate(ordered):
        if index < budget:
            item["budget_status"] = IN_BUDGET
            item["budget_reason"] = f"position {index + 1} of {budget}"
        else:
            item["budget_status"] = DEFER
            item["budget_reason"] = OVER_BUDGET_REASON
    return ordered


# --- Proposal (section 1) ----------------------------------------------------

def _resolve(raw_path):
    path = Path(raw_path)
    return path if path.is_absolute() else policy.ROOT / path


def fetched_at_from_name(raw_path):
    """The fetch time in the raw file name (20261206T213058Z...), or None."""
    match = _RAW_STAMP.match(Path(raw_path).name)
    return utc_text(parse_time(match.group(1))) if match else None


def build_proposal(raw_path, filt, gate_cfg, now):
    raw_bytes = _resolve(raw_path).read_bytes()
    by_id = postings.by_id(postings.parse_raw(raw_bytes, BOARD))
    snapshot_ids = set(by_id)
    entries = workers.worker_a(by_id, sorted(by_id), RUN_ID, filt)
    items = []
    for entry in entries:
        if entry["decision"] != "kept":
            continue
        if entry["config_version"] != FILTER_VERSION:
            raise ValueError(f"filter version {entry['config_version']!r}, "
                             f"expected {FILTER_VERSION}")
        posting = by_id[entry["posting_id"]]
        items.append({
            "id": posting["id"],
            "title": posting["title"],
            "location": posting["location"],
            "updated_at": posting["updated_at"],
            "absolute_url": posting["absolute_url"],
            "content_sha256": postings.content_sha256(posting["content"]),
            "score": entry["score"],
            "fired": list(entry["fired"]),
            "prescreen": prescreen(posting, snapshot_ids, gate_cfg),
        })
    items = apply_budget(items, gate_cfg["attention_budget"])
    proposal = {
        "items": items,
        "scope": {
            "board": BOARD,
            "source_raw": str(raw_path),
            "source_raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "fetched_at": fetched_at_from_name(raw_path),
            "filter_version": FILTER_VERSION,
            "persona": PERSONA,
        },
        "created_at": utc_text(now),
        "expires_at": utc_text(now + timedelta(
            hours=gate_cfg["expiry_hours"])),
    }
    proposal["fingerprint"] = fingerprint(proposal)
    return proposal


def proposal_id(proposal):
    return fingerprint(proposal)[:16]


def write_proposal(proposal, out_dir):
    if proposal.get("fingerprint") != fingerprint(proposal):
        raise ValueError("proposal fingerprint does not match its content")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{proposal_id(proposal)}.json"
    path.write_text(json.dumps(proposal, indent=2, sort_keys=True,
                               ensure_ascii=False) + "\n", encoding="utf-8")
    return path
