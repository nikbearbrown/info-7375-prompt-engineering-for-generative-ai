"""The independent check of the approval gate (APPROVAL.md 1.1, Section 8, "The independent check").

Written from APPROVAL.md alone. It imports nothing from job_agent/ and shares no code with the gate: it rebuilds the
postings from the raw answers saved at use time with its own reading of Section 2's field table, and it computes
fingerprints with its own reading of Section 2's canonical form. A bug in the gate's normalization then shows up as a
disagreement between the two. It only reads files; it never writes, fetches or calls anything.

For each proposal folder (js5/approvals/<proposal id>/) it reports each check as PASS or FAIL with a short reason:

1. proposal: proposal.json's keys, format and id (`p-` and `created_at`, equal to the folder's name), the fingerprint
   recomputed from `bound`, each posting's own hash and its nine keys, at most 3 postings for a proposal created from 2026-12-09T12:00:00Z (rule 5, 1.3), 5 before, the six fields
   present and not empty, the fixed action, effects, rollback and queue folder, and the scope (exactly the postings'
   boards, in lower case, each with its run in `answers_from`);
2. decision: decision.json is a valid record (Section 3, and Section 4 steps 1 to 6): exact keys, approver and
   confirmation, reasons and names with a letter or digit, real times in ASCII digits, review.json holding exactly
   the decision's four review keys, REVIEW.md's SHA-256, and created_at <= review_started_at <= decided_at;
3. closing: closed.json holds exactly the keys Section 4 (by use or cancel) or Section 5 (by revoke) gives it. By
   use: the use came before `expires_at` and not before `decided_at`, no later valid decision gave an approved posting
   another outcome by then (step 7), and the decision was used once (one queue version names it, and
   queue-written.json names that file); a decision that approves nothing writes no queue version, and a queue write
   that failed after closing leaves its postings "unwritten". A decision that was revoked, cancelled or never closed
   passes only if the queue holds nothing from it;
4. fresh content: every proposal posting, rebuilt from the answers saved in closed.json's `fresh_run`, is present and
   equal field by field (after normalization) to the posting as bound, `fresh_sources` matches the saved answers, and
   the fingerprint recomputed with the rebuilt postings, `fresh_filter_version` and `fresh_profile_sha256` in place
   equals the decided one. It names each posting that changed, and the fields, or is gone, or is listed twice;
5. queue: the queue version named in queue-written.json names this decision and its fingerprint, adds exactly the
   approved postings not already queued, in the proposal's order, and holds each approved posting as bound;
6. evidence now (informational, never a failure): whether FILTER.md's version (the JSON block under its newest
   "Section 7" heading) and the SHA-256 of persona/jane-doe.json still equal `bound.evidence`. Both may change after
   the use; the check at use is what counted.

Once per run it also checks the queue folder (Section 4 step 8): every file named queue.v<N>.json, numbered 1 to N,
each holding exactly the queue file's keys, each `previous` the file name of the version before it, each keeping the
previous version's postings and then adding exactly its `added` list, in order, and every queued posting approved,
exactly as bound, in a decision that passes checks 1 to 5.

Not checked, by APPROVAL.md Section 9's known gaps: a posting already queued is never checked again against later
answers, and inline tags are dropped as Section 2's tag handling says.

Usage (from the repo root):
  python3 tools/check_approval.py <proposal folder or proposal id> [more ...] [--repo PATH] [--queue PATH]
  python3 tools/check_approval.py --all     (every folder in js5/approvals/ whose closed.json says by: use)
A bare proposal id means <repo>/js5/approvals/<id>. The repo defaults to the folder above tools/, the queue folder to
<repo>/js5/queue.
Exit 0: every check passes; 1: at least one check fails; 2: broken input (a missing or unreadable record, a record
that is not UTF-8 or not JSON, a JSON record with a duplicate key, or a bad command line). Broken input wins over a
failure: a check that could not be made is never a pass. A board answer saved at use that is not UTF-8 or not JSON is
not broken input: Section 4 calls that board unverified, so a use made with it fails check 4.
"""

from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import html
import json
import re
import sys
import unicodedata
import zlib
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The fixed values and key sets, from APPROVAL.md Sections 2 to 4.
PROPOSAL_FORMAT = "job-agent-proposal/1"
DECISION_FORMAT = "job-agent-decision/1"
QUEUE_FORMAT = "job-agent-queue/1"
ACTION = "write-apply-queue"
# Section 2: "The action, the effects, the rollback and the queue folder are always the text above". Compared after
# the canonical form's step 2 (NFC, whitespace runs to one space, trimmed), as the fingerprint sees them.
EFFECTS = "one new local file. Nothing is sent, no account is touched, no posting link is opened"
ROLLBACK = ("partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the "
            "laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, "
            "the agent cannot undo that")
QUEUE_FOLDER = "js5/queue"
APPROVER = "aravind"
OUTCOMES = ("approve", "refuse", "defer", "escalate")
MAX_POSTINGS = 3  # rule 5, version 1.3: a proposal created at or after MAX_POSTINGS_FROM
MAX_POSTINGS_BEFORE = 5  # rule 5, versions 1.0 to 1.2: a proposal created before MAX_POSTINGS_FROM
MAX_POSTINGS_FROM = "2026-12-09T12:00:00Z"
SIX_FIELDS = ("action", "target", "reason", "effects", "evidence", "rollback")
PROPOSAL_KEYS = ("format", "proposal_id", "created_at", "bound", "display", "fingerprint", "posting_hashes")
POSTING_KEYS = ("system", "board", "id", "url", "title", "locations", "employment_type", "description",
                "location_facts")
LOCATION_FACT_KEYS = frozenset(("addresses", "country", "workplace_type"))
ADDRESS_KEYS = frozenset(("country", "region", "locality"))
DECISION_KEYS = frozenset(("format", "decision_id", "proposal_id", "fingerprint", "review_page_sha256", "approver",
                           "authority", "confirmation", "outcomes", "review_started_at", "decided_at", "expires_at"))
OUTCOME_KEYS = frozenset(("system", "board", "id", "outcome", "reason"))
REVIEW_KEYS = frozenset(("proposal_id", "fingerprint", "review_page_sha256", "review_started_at"))
USE_KEYS = frozenset(("by", "decision_id", "proposal_id", "used_at", "fingerprint", "fresh_run", "fresh_sources",
                      "fresh_filter_version", "fresh_profile_sha256"))
CANCEL_KEYS = frozenset(("by", "decision_id", "proposal_id", "cancelled_at", "changes", "fresh_run"))
REVOKE_KEYS = frozenset(("by", "revoked_by", "authority", "reason", "revoked_at", "decision_id", "proposal_id",
                         "started_work"))
STARTED_WORK = "none: a revocation wins only if the decision has not been used"
SOURCE_KEYS = frozenset(("board", "status", "sha256", "file"))
CHANGE_KINDS = ("changed", "gone", "listed twice")
QUEUE_KEYS = ("format", "version", "previous", "written_at", "decision_id", "proposal_id", "fingerprint", "added",
              "postings")
QUEUE_WRITTEN_KEYS = ("decision_id", "queue_file", "written_at")

# [0-9], not \d: in Python \d also matches other scripts' digits.
TIME_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
PROPOSAL_ID_RE = re.compile(r"p-([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z)")
SHA_RE = re.compile(r"[0-9a-f]{64}")
BOARD_RE = re.compile(r"(ashby|greenhouse|lever):([a-z0-9][a-z0-9-]{0,63})")  # GATE.md: a board name's characters
QUEUE_NAME_RE = re.compile(r"queue\.v([1-9][0-9]*)\.json")
# Section 4 step 9: js5/runs/<UTC time>-gate-use, then -2, -3 for a second use in the same second.
FRESH_RUN_RE = re.compile(r"js5/runs/[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z-gate-use(?:-[2-9]|-[1-9][0-9]+)?")
SURROGATE_RE = re.compile("[\ud800-\udfff]")

# GATE.md, Boards: the one request the program builds for each system. A saved answer must come from it.
BOARD_URLS = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{name}",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{name}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{name}?mode=json",
}

# Section 2, tag handling: the two patterns exactly as written there.
BLOCK_TAG_RE = re.compile(r"<\s*/?\s*(?:br|p|div|li|ul|ol|h[1-6]|tr|table|section|blockquote)\b[^>]*>", re.I)
OTHER_TAG_RE = re.compile(r"<[^>]*>")
LINE_SPACE_RE = re.compile("[ \t ]+")

PASS, FAIL, INFO, ERROR = "PASS", "FAIL", "INFO", "ERROR"


class BrokenInput(Exception):
    """A file the check must read is missing, unreadable, not JSON, or holds a duplicate key (exit 2)."""


class NotCanonical(ValueError):
    """A value Section 2's canonical form refuses: a float, a type JSON does not have, or a list it cannot sort."""


# ---------------------------------------------------------------------------------------------------------------
# Reading files


def _refuse_duplicates(pairs):
    """object_pairs_hook: a JSON object with the same key twice is refused (Section 2, step 4)."""
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError(f"duplicate key {key!r}")
        seen.add(key)
    return dict(pairs)


def _refuse_constant(name):
    """parse_constant: NaN and Infinity are not JSON, so they are refused too."""
    raise ValueError(f"{name} is not JSON")


def parse_json(data: bytes, where: str):
    """JSON bytes parsed strictly (UTF-8, no duplicate key, no NaN or Infinity), or BrokenInput."""
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_refuse_duplicates,
                          parse_constant=_refuse_constant)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise BrokenInput(f"{where}: not valid JSON ({exc})") from None


def read_bytes(path: Path) -> bytes:
    """A file's bytes, or BrokenInput when it is missing or unreadable."""
    try:
        return path.read_bytes()
    except OSError as exc:
        raise BrokenInput(f"{path}: cannot be read ({exc.strerror or exc})") from None


def read_json(path: Path):
    """A JSON file, read strictly."""
    return parse_json(read_bytes(path), str(path))


def parse_time(value):
    """A UTC time written YYYY-MM-DDTHH:MM:SSZ as a datetime; None for any other writing (no zone, an offset...)."""
    if not isinstance(value, str) or not TIME_RE.fullmatch(value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def valid_proposal_id(value) -> bool:
    """`p-` followed by a real UTC time written YYYY-MM-DDTHHMMSSZ."""
    match = PROPOSAL_ID_RE.fullmatch(value) if isinstance(value, str) else None
    if not match:
        return False
    try:
        datetime.strptime(match.group(1), "%Y-%m-%dT%H%M%SZ")
    except ValueError:
        return False
    return True


def is_sha(value) -> bool:
    """64 lowercase hex characters."""
    return isinstance(value, str) and SHA_RE.fullmatch(value) is not None


def is_text(value) -> bool:
    """Text with at least one character that is not whitespace."""
    return isinstance(value, str) and bool(value.strip())


def has_word(value) -> bool:
    """Text holding at least one letter or digit (Section 3: a zero-width space is not a reason)."""
    return isinstance(value, str) and any(ch.isalpha() or ch.isdigit() for ch in value)


def text_or_null(value) -> bool:
    """Text with a character that is not whitespace, or null (a link, an employment type, a location fact)."""
    return value is None or is_text(value)


def exact_keys(record, expected, where: str) -> list:
    """A problem when an object's keys are not exactly the expected ones."""
    keys = set(record)
    if keys == set(expected):
        return []
    missing, extra = sorted(set(expected) - keys), sorted(keys - set(expected))
    return [f"{where}'s keys are not exactly APPROVAL.md's: missing {missing}, extra {extra}"]


def short(value) -> str:
    """A fingerprint or SHA-256 shortened for the report."""
    if isinstance(value, str):
        return value[:12] + "..." if len(value) > 15 else value
    return repr(value)


# ---------------------------------------------------------------------------------------------------------------
# Section 2: canonical form, fingerprint and per-posting hash


def norm_text(text: str) -> str:
    """Section 2, step 2: Unicode NFC, every run of whitespace turned into one space, no leading or trailing space."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def normalize(value):
    """Steps 2 and 4: every string inside (object keys too) normalized; only JSON's types allowed, no float."""
    if isinstance(value, str):
        return norm_text(value)
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        raise NotCanonical(f"a float ({value!r}) is not allowed")
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            new_key = norm_text(key)
            if new_key in out:
                raise NotCanonical(f"two keys are the same after normalization ({new_key!r})")
            out[new_key] = normalize(item)
        return out
    raise NotCanonical(f"a {type(value).__name__} is not allowed")


def _sorted_text(values, what: str) -> list:
    """A list of strings sorted by code point; anything else in it cannot be sorted."""
    if not all(isinstance(value, str) for value in values):
        raise NotCanonical(f"{what} must all be text")
    return sorted(values)


def _posting_order(posting) -> tuple:
    """The sort key of step 3: (system, board, id)."""
    if not isinstance(posting, dict) or not all(isinstance(posting.get(k), str) for k in ("system", "board", "id")):
        raise NotCanonical("a posting without text system, board and id cannot be sorted")
    return posting["system"], posting["board"], posting["id"]


def _sort_locations(posting):
    """A normalized posting with its locations sorted by code point, keeping duplicates, and its
    location_facts.addresses sorted by their serialized form (step 3)."""
    if not isinstance(posting, dict):
        return posting
    posting = dict(posting)
    if isinstance(posting.get("locations"), list):
        posting["locations"] = _sorted_text(posting["locations"], "a posting's locations")
    facts = posting.get("location_facts")
    if isinstance(facts, dict) and isinstance(facts.get("addresses"), list):
        facts = dict(facts)
        facts["addresses"] = sorted(facts["addresses"], key=canonical_bytes)
        posting["location_facts"] = facts
    return posting


def canonical_posting(posting):
    """One posting in canonical form: normalized, its locations sorted."""
    return _sort_locations(normalize(posting))


def canonical_bound(bound):
    """`bound` in canonical form (steps 1 to 4): normalized; locations, postings and the scope's boards sorted."""
    out = normalize(bound)
    target = out.get("target") if isinstance(out, dict) else None
    if isinstance(target, dict) and isinstance(target.get("postings"), list):
        target["postings"] = sorted((_sort_locations(p) for p in target["postings"]), key=_posting_order)
    scope = out.get("scope") if isinstance(out, dict) else None
    if isinstance(scope, dict) and isinstance(scope.get("boards"), list):
        scope["boards"] = _sorted_text(scope["boards"], "the scope's boards")
    return out


def canonical_bytes(value) -> bytes:
    """Step 5: the serialization, encoded as UTF-8."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def fingerprint(bound) -> str:
    """Step 6: the SHA-256 hex digest of `bound`'s canonical bytes."""
    return hashlib.sha256(canonical_bytes(canonical_bound(bound))).hexdigest()


def posting_hash(posting) -> str:
    """A posting's own hash: the same procedure applied to that one posting."""
    return hashlib.sha256(canonical_bytes(canonical_posting(posting))).hexdigest()


def posting_key(posting) -> str:
    """`system:board:id` from the normalized values: the key of posting_hashes, the outcomes and the queue."""
    if not isinstance(posting, dict):
        return repr(posting)
    parts = []
    for field in ("system", "board", "id"):
        value = posting.get(field)
        parts.append(norm_text(value) if isinstance(value, str) else repr(value))
    return ":".join(parts)


def same_canonical(a, b) -> bool:
    """Whether two postings are equal after normalization (False when either cannot be normalized)."""
    try:
        return canonical_posting(a) == canonical_posting(b)
    except NotCanonical:
        return False


# ---------------------------------------------------------------------------------------------------------------
# Section 2: where each posting field comes from (this file's own adapters)


def tag_handling(text: str, greenhouse: bool = False) -> str:
    """Section 2's tag handling, in its order: (1) Greenhouse only, entities decoded first; (2) block tags become line
    breaks; (3) every other tag is removed; (4) entities decoded with html.unescape; (5) in each line, runs of spaces,
    tabs and no-break spaces become one space and the line is trimmed; empty lines are dropped."""
    if greenhouse:
        text = html.unescape(text)
    text = BLOCK_TAG_RE.sub("\n", text)
    text = OTHER_TAG_RE.sub("", text)
    text = html.unescape(text)
    lines = (LINE_SPACE_RE.sub(" ", line).strip(" \t ") for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def clean_answer(value):
    """A parsed board answer with every lone surrogate (in values and keys) replaced by U+FFFD (Section 2)."""
    if isinstance(value, str):
        return SURROGATE_RE.sub("�", value)
    if isinstance(value, list):
        return [clean_answer(item) for item in value]
    if isinstance(value, dict):
        return {clean_answer(key): clean_answer(item) for key, item in value.items()}
    return value


def _id(value, system: str):
    """An id as text, trimmed; a Greenhouse integer is written as text first. Anything else, or blank, is no id."""
    if system == "greenhouse" and type(value) is int:
        return str(value)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _text_or_null(value):
    """A link, an employment type or a location fact: trimmed text; null when it is not text or is blank."""
    return value.strip() if is_text(value) else None


def _text_or_empty(value) -> str:
    """A title or a description: trimmed text; the empty string when it is not text."""
    return value.strip() if isinstance(value, str) else ""


def _locations(values) -> list:
    """Trimmed locations, leaving out each one that is not text or is blank."""
    return [value.strip() for value in values if is_text(value)]


def _mapped(value, mapping: dict):
    """An employment type: null when not text or blank; a mapped value (any case, trimmed); else kept, trimmed."""
    text = _text_or_null(value)
    return None if text is None else mapping.get(text.lower(), text)


def _address(holder):
    """One Ashby `address.postalAddress` as {country, region, locality}; None when there is no postalAddress object."""
    address = holder.get("address") if isinstance(holder, dict) else None
    postal = address.get("postalAddress") if isinstance(address, dict) else None
    if not isinstance(postal, dict):
        return None
    return {"country": _text_or_null(postal.get("addressCountry")),
            "region": _text_or_null(postal.get("addressRegion")),
            "locality": _text_or_null(postal.get("addressLocality"))}


def ashby_posting(job: dict, board: str) -> dict:
    """An Ashby job as a posting: `location`, then each `secondaryLocations[].location`; the addresses in the same
    order; `workplaceType`; no country."""
    secondary = job.get("secondaryLocations")
    secondary = [item for item in secondary if isinstance(item, dict)] if isinstance(secondary, list) else []
    places = [job.get("location")] + [item.get("location") for item in secondary]
    addresses = [a for a in (_address(job), *(_address(item) for item in secondary)) if a is not None]
    return {"system": "ashby", "board": board, "id": _id(job.get("id"), "ashby"),
            "url": _text_or_null(job.get("jobUrl")), "title": _text_or_empty(job.get("title")),
            "locations": _locations(places), "employment_type": _text_or_null(job.get("employmentType")),
            "description": _text_or_empty(job.get("descriptionPlain")),
            "location_facts": {"addresses": addresses, "country": None,
                               "workplace_type": _text_or_null(job.get("workplaceType"))}}


def _greenhouse_type(metadata):
    """The first `metadata` item named exactly `Employment Type` whose value is text: `full-time` in any case becomes
    FullTime; other text is kept, trimmed; blank text is null."""
    if isinstance(metadata, list):
        for item in metadata:
            if isinstance(item, dict) and item.get("name") == "Employment Type" and isinstance(item.get("value"), str):
                return _mapped(item["value"], {"full-time": "FullTime"})
    return None


def greenhouse_posting(job: dict, board: str) -> dict:
    """A Greenhouse job as a posting: `content` with the tag handling (entities decoded first); no location facts."""
    location = job.get("location")
    name = location.get("name") if isinstance(location, dict) else None
    content = job.get("content")
    return {"system": "greenhouse", "board": board, "id": _id(job.get("id"), "greenhouse"),
            "url": _text_or_null(job.get("absolute_url")), "title": _text_or_empty(job.get("title")),
            "locations": _locations(name.split(";")) if isinstance(name, str) else [],
            "employment_type": _greenhouse_type(job.get("metadata")),
            "description": tag_handling(content, greenhouse=True).strip() if isinstance(content, str) else "",
            "location_facts": {"addresses": [], "country": None, "workplace_type": None}}


def _lever_description(job: dict) -> str:
    """descriptionPlain; then each item of `lists`, its text and its content (tags handled); then additionalPlain;
    joined by line breaks."""
    parts = [_text_or_empty(job.get("descriptionPlain"))]
    lists = job.get("lists")
    if isinstance(lists, list):
        for item in lists:
            if isinstance(item, dict):
                content = item.get("content")
                parts.append(_text_or_empty(item.get("text")))
                parts.append(tag_handling(content).strip() if isinstance(content, str) else "")
    parts.append(_text_or_empty(job.get("additionalPlain")))
    return "\n".join(parts).strip()


def lever_posting(job: dict, board: str) -> dict:
    """A Lever job as a posting: `categories.allLocations` when it is a list (its non-blank text items), or
    `categories.location` if that gives none; `country` and `workplaceType`; no addresses."""
    categories = job.get("categories") if isinstance(job.get("categories"), dict) else {}
    every = categories.get("allLocations")
    places = _locations(every) if isinstance(every, list) else []
    if not places:
        places = _locations([categories.get("location")])
    return {"system": "lever", "board": board, "id": _id(job.get("id"), "lever"),
            "url": _text_or_null(job.get("hostedUrl")), "title": _text_or_empty(job.get("text")), "locations": places,
            "employment_type": _mapped(categories.get("commitment"), {"full-time": "FullTime",
                                                                      "internship": "Intern"}),
            "description": _lever_description(job),
            "location_facts": {"addresses": [], "country": _text_or_null(job.get("country")),
                               "workplace_type": _text_or_null(job.get("workplaceType"))}}


ADAPTERS = {"ashby": ashby_posting, "greenhouse": greenhouse_posting, "lever": lever_posting}


def answer_jobs(system: str, data):
    """The postings in a raw answer: `jobs` on Ashby and Greenhouse, the top-level list on Lever; None if absent."""
    if system == "lever":
        return data if isinstance(data, list) else None
    jobs = data.get("jobs") if isinstance(data, dict) else None
    return jobs if isinstance(jobs, list) else None


def read_fresh_board(run_dir: Path, system: str, name: str):
    """(problems, {normalized id: [postings]}, saved) for one board's answer saved at use. The postings are None when
    the answer holds none to compare (not HTTP 200, not UTF-8 JSON, or no list of postings); `saved` holds the meta's
    status and the SHA-256 of the uncompressed answer, for closed.json's fresh_sources.

    A problem means the board could not be verified at use (Section 4 step 9, "Unverified boards"). BrokenInput when a
    file is missing, the meta is not JSON, or the answer is not gzip."""
    folder = run_dir / "boards" / f"{system}-{name}"
    meta = read_json(folder / "attempt-1.meta.json")
    raw_gz = read_bytes(folder / "attempt-1.json.gz")
    try:
        raw = gzip.decompress(raw_gz)
    except (OSError, EOFError, zlib.error) as exc:
        raise BrokenInput(f"{folder / 'attempt-1.json.gz'}: not a gzip file ({exc})") from None
    problems = []
    if not isinstance(meta, dict):
        problems.append("its meta file is not a JSON object")
        meta = {}
    if meta.get("body_file") != "attempt-1.json.gz":
        problems.append(f"the meta's body_file is {meta.get('body_file')!r}, not 'attempt-1.json.gz'")
    status = meta.get("status")
    actual = hashlib.sha256(raw).hexdigest()
    saved = {"status": status, "sha256": actual}
    if type(status) is not int or status != 200:
        problems.append(f"the saved answer is HTTP {status!r}, not 200")
    if meta.get("sha256") != actual:
        problems.append(f"the meta's SHA-256 {short(meta.get('sha256'))} is not the SHA-256 of the uncompressed "
                        f"answer ({short(actual)})")
    expected_url = BOARD_URLS[system].format(name=name)
    if meta.get("url") != expected_url:
        problems.append(f"the meta's url {meta.get('url')!r} is not {expected_url!r}")
    retries = sorted(p.name for p in folder.iterdir() if p.name.startswith("attempt-")
                     and not p.name.startswith("attempt-1."))
    if retries:
        problems.append(f"more than one request was saved ({', '.join(retries)}); Section 4 allows one per board, "
                        "no retry")
    if type(status) is not int or status != 200:
        return problems, None, saved  # an error answer is not read as postings: the board was simply not verified
    try:
        data = parse_json(raw, "the saved answer")
    except BrokenInput as exc:  # Section 4: an answer that is not JSON leaves its board unverified
        return problems + [f"{exc}, so the board was unverified"], None, saved
    jobs = answer_jobs(system, clean_answer(data))
    if jobs is None:
        return problems + ["the saved answer has no list of postings"], None, saved
    if not jobs:
        problems.append("the saved answer's list of postings is empty")
    found, without_id, titled = {}, 0, 0
    for job in jobs:
        posting = ADAPTERS[system](job, name) if isinstance(job, dict) else None
        if posting is None or posting["id"] is None:
            without_id += 1
            continue
        titled += bool(posting["title"])
        found.setdefault(norm_text(posting["id"]), []).append(posting)
    if without_id:
        problems.append(f"{without_id} saved job(s) are not an object or have no text id, so the board was "
                        "unverified")
    if jobs and not titled:
        problems.append("no saved posting has a title, so the board was unverified")
    return problems, found, saved


# ---------------------------------------------------------------------------------------------------------------
# Check 1: the proposal


def is_empty(value) -> bool:
    """Null, blank text, an empty list or an empty object."""
    return value is None or (isinstance(value, str) and not value.strip()) or (
        isinstance(value, (list, dict)) and not value)


def _location_facts_problems(facts, where: str) -> list:
    """A posting's location_facts: addresses (each country, region, locality), country and workplace_type."""
    if not isinstance(facts, dict):
        return [f"{where}: location_facts is not an object"]
    problems = exact_keys(facts, LOCATION_FACT_KEYS, f"{where}'s location_facts")
    for field in ("country", "workplace_type"):
        if field in facts and not text_or_null(facts[field]):
            problems.append(f"{where}: location_facts.{field} is neither text nor null")
    addresses = facts.get("addresses")
    if not isinstance(addresses, list):
        return problems + [f"{where}: location_facts.addresses is not a list"]
    for number, address in enumerate(addresses, 1):
        if not isinstance(address, dict):
            problems.append(f"{where}: address {number} is not an object")
            continue
        problems += exact_keys(address, ADDRESS_KEYS, f"{where}'s address {number}")
        if not all(text_or_null(address.get(field)) for field in ADDRESS_KEYS):
            problems.append(f"{where}: address {number} holds a value that is neither text nor null")
    return problems


def _posting_problems(posting, where: str) -> list:
    """One bound posting: exactly the nine keys, each of the type Section 2's table gives it."""
    if not isinstance(posting, dict):
        return [f"{where} is not an object"]
    problems = []
    keys = set(posting)
    if keys != set(POSTING_KEYS):
        missing, extra = sorted(set(POSTING_KEYS) - keys), sorted(keys - set(POSTING_KEYS))
        problems.append(f"{where} has keys missing {missing} and extra {extra}; a posting holds exactly "
                        f"{', '.join(POSTING_KEYS)}")
    if posting.get("system") not in ADAPTERS:
        problems.append(f"{where}: system {posting.get('system')!r} is not ashby, greenhouse or lever")
    for field in ("board", "id"):
        if not is_text(posting.get(field)):
            problems.append(f"{where}: {field} is not text")
    for field in ("url", "employment_type"):
        if field in posting and not text_or_null(posting[field]):
            problems.append(f"{where}: {field} is neither text nor null")
    for field in ("title", "description"):
        if field in posting and not isinstance(posting[field], str):
            problems.append(f"{where}: {field} is not text")
    locations = posting.get("locations")
    if "locations" in posting and not (isinstance(locations, list) and all(is_text(v) for v in locations)):
        problems.append(f"{where}: locations is not a list of text")
    if "location_facts" in posting:
        problems += _location_facts_problems(posting["location_facts"], where)
    return problems


def _fixed_text_problems(bound: dict) -> list:
    """Section 2: the action, the effects, the rollback and the queue folder are always APPROVAL.md's text."""
    problems = []
    for field, expected, why in (("action", ACTION, " (rule 1: a yes allows only that)"), ("effects", EFFECTS, ""),
                                 ("rollback", ROLLBACK, "")):
        value = bound.get(field)
        if isinstance(value, str) and value.strip() and norm_text(value) != expected:
            problems.append(f"the {field} is {value!r}, not APPROVAL.md's fixed text {expected!r}{why}")
        elif field in bound and not isinstance(value, str):
            problems.append(f"the {field} is not text")
    target = bound.get("target")
    if isinstance(target, dict):
        queue = target.get("queue")
        if not is_text(queue):
            problems.append("bound's target has no queue")
        elif norm_text(queue) != QUEUE_FOLDER:
            problems.append(f"the target's queue folder is {queue!r}, not {QUEUE_FOLDER!r}")
    elif "target" in bound:
        problems.append("bound's target is not an object")
    return problems


def _scope_problems(scope) -> tuple:
    """(problems, boards): the scope's boards (system:name in lower case, each once) and answers_from (an object
    from each of those boards to the run its postings were read from)."""
    if not isinstance(scope, dict):
        return (["bound's scope is not an object"] if scope is not None else []), []
    problems, boards = [], []
    raw_boards = scope.get("boards")
    if not isinstance(raw_boards, list) or not raw_boards:
        problems.append("the scope has no boards")
    else:
        for board in raw_boards:
            text = norm_text(board) if isinstance(board, str) else None
            if text is None or not BOARD_RE.fullmatch(text):
                problems.append(f"the scope's board {board!r} is not written system:name in lower case")
            elif text in boards:
                problems.append(f"the scope lists {text} twice")
            else:
                boards.append(text)
    answers = scope.get("answers_from")
    if not isinstance(answers, dict) or not answers:
        problems.append("the scope's answers_from is not an object from each board to its run")
    else:
        named = {norm_text(key) for key in answers}
        if boards and named != set(boards):
            problems.append(f"answers_from names {sorted(named)}, not exactly the scope's boards {sorted(boards)}")
        for key, run in answers.items():
            if not is_text(run):
                problems.append(f"answers_from[{key!r}] is not a run's name")
    return problems, boards


def max_postings(created) -> int:
    """Rule 5's limit for a proposal created at this time: 5 before MAX_POSTINGS_FROM, 3 from then on (1.3). A
    missing or unreadable time gets the smaller limit."""
    start = parse_time(MAX_POSTINGS_FROM)
    if created is None:
        return MAX_POSTINGS
    return MAX_POSTINGS_BEFORE if created < start else MAX_POSTINGS


def proposal_problems(proposal, folder_name: str):
    """Check 1. Returns (problems, facts); facts holds the recomputed fingerprint and the postings by key."""
    facts = {"fingerprint": None, "postings": {}, "order": [], "boards": [], "count": 0, "created_at": None}
    if not isinstance(proposal, dict):
        return ["proposal.json is not a JSON object"], facts
    problems = exact_keys(proposal, PROPOSAL_KEYS, "proposal.json")
    if proposal.get("format") != PROPOSAL_FORMAT:
        problems.append(f"format is {proposal.get('format')!r}, not {PROPOSAL_FORMAT!r}")
    pid = proposal.get("proposal_id")
    created = parse_time(proposal.get("created_at"))
    facts["created_at"] = created
    if created is None:
        problems.append(f"created_at {proposal.get('created_at')!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    if not valid_proposal_id(pid):
        problems.append(f"proposal_id {pid!r} is not p- followed by a UTC time written YYYY-MM-DDTHHMMSSZ")
    else:
        if pid != folder_name:
            problems.append(f"proposal_id {pid} is not the folder's name ({folder_name})")
        if created is not None and pid != "p-" + created.strftime("%Y-%m-%dT%H%M%SZ"):
            problems.append(f"proposal_id {pid} is not p- followed by created_at ({proposal['created_at']})")
    bound = proposal.get("bound")
    if not isinstance(bound, dict):
        return problems + ["bound is not an object"], facts

    for field in SIX_FIELDS + ("scope",):
        if field not in bound:
            problems.append(f"bound has no {field}")
        elif is_empty(bound[field]):
            problems.append(f"bound's {field} is empty")
    problems += _fixed_text_problems(bound)
    target = bound.get("target")
    postings = target.get("postings") if isinstance(target, dict) else None
    if not isinstance(postings, list) or not postings:
        problems.append("bound's target has no postings")
        postings = postings if isinstance(postings, list) else []
    limit = max_postings(facts.get("created_at"))
    facts["limit"] = limit
    if len(postings) > limit:
        problems.append(f"{len(postings)} postings; a proposal created then holds at most {limit} (rule 5)")
    evidence = bound.get("evidence")
    if isinstance(evidence, dict):
        if not is_text(evidence.get("filter_version")):
            problems.append("bound's evidence has no filter_version")
        if not is_sha(evidence.get("profile_sha256")):
            problems.append("bound's evidence has no profile_sha256 (64 lowercase hex characters)")
    elif evidence is not None:
        problems.append("bound's evidence is not an object")
    scope_problems, boards = _scope_problems(bound.get("scope"))
    problems += scope_problems

    seen = {}
    for number, posting in enumerate(postings, 1):
        problems += _posting_problems(posting, f"posting {number}")
        if not isinstance(posting, dict):
            continue
        key = posting_key(posting)
        if key in seen:
            problems.append(f"{key} is in the proposal twice")
        seen[key] = posting
        facts["order"].append(key)
        board = ":".join(key.split(":")[:2])
        if boards and board not in boards:
            problems.append(f"{key}: its board {board} is not in the scope")
    posting_boards = {":".join(key.split(":")[:2]) for key in seen}
    for board in boards:
        if board not in posting_boards:
            problems.append(f"the scope's board {board} holds no proposal posting (the scope is the exact boards "
                            "the postings came from)")
    facts.update(postings=seen, boards=boards, count=len(postings))

    stored = proposal.get("fingerprint")
    try:
        facts["fingerprint"] = fingerprint(bound)
    except NotCanonical as exc:
        problems.append(f"bound cannot be put in canonical form: {exc}")
    if not is_sha(stored):
        problems.append(f"the stored fingerprint {short(stored)} is not 64 lowercase hex characters")
    elif facts["fingerprint"] is not None and facts["fingerprint"] != stored:
        problems.append(f"the fingerprint recomputed from bound is {short(facts['fingerprint'])}, not the stored "
                        f"{short(stored)}")
    hashes = proposal.get("posting_hashes")
    if not isinstance(hashes, dict):
        problems.append("posting_hashes is not an object")
    else:
        for key in sorted(set(hashes) - set(seen)):
            problems.append(f"posting_hashes names {key}, which is not a proposal posting")
        for key, posting in seen.items():
            try:
                own = posting_hash(posting)
            except NotCanonical as exc:
                problems.append(f"{key} cannot be put in canonical form: {exc}")
                continue
            if key not in hashes:
                problems.append(f"posting_hashes has no entry for {key}")
            elif hashes[key] != own:
                problems.append(f"posting_hashes[{key}] is {short(hashes[key])}, not that posting's own hash "
                                f"{short(own)}")
    return problems, facts


# ---------------------------------------------------------------------------------------------------------------
# Check 2: the decision record and the review page


def decision_problems(decision, proposal, pfacts):
    """Check 2 (Section 3, Section 4 steps 1 to 6). Returns (problems, facts)."""
    facts = {"approved": [], "counts": Counter(), "decided_at": None, "expires_at": None, "fingerprint": None}
    if not isinstance(decision, dict):
        return ["decision.json is not a JSON object"], facts
    problems = []
    keys = set(decision)
    if keys != DECISION_KEYS:
        missing, extra = sorted(DECISION_KEYS - keys), sorted(keys - DECISION_KEYS)
        problems.append(f"the record's keys are not exactly Section 3's: missing {missing}, extra {extra}")
    if decision.get("format") != DECISION_FORMAT:
        problems.append(f"format is {decision.get('format')!r}, not {DECISION_FORMAT!r}")
    pid = proposal.get("proposal_id") if isinstance(proposal, dict) else None
    if decision.get("proposal_id") != pid:
        problems.append(f"proposal_id {decision.get('proposal_id')!r} is not the proposal's ({pid!r})")
    if decision.get("decision_id") != f"d-{pid}":
        problems.append(f"decision_id {decision.get('decision_id')!r} is not 'd-' followed by the proposal id")
    stored = proposal.get("fingerprint") if isinstance(proposal, dict) else None
    decided = decision.get("fingerprint")
    if not is_sha(decided):
        problems.append(f"the fingerprint {short(decided)} is not 64 lowercase hex characters")
    else:
        facts["fingerprint"] = decided
        if decided != stored:
            problems.append(f"the fingerprint {short(decided)} is not the proposal's {short(stored)}")
        if pfacts["fingerprint"] is not None and decided != pfacts["fingerprint"]:
            problems.append(f"the fingerprint {short(decided)} is not the one recomputed from the proposal's bound "
                            f"({short(pfacts['fingerprint'])})")
    if not is_sha(decision.get("review_page_sha256")):
        problems.append("review_page_sha256 is not 64 lowercase hex characters")
    approver = decision.get("approver")
    if type(approver) is not str or approver != APPROVER:
        problems.append(f"the approver is {approver!r}; only {APPROVER!r} may approve (rule 2)")
    if not has_word(decision.get("authority")):
        problems.append("authority is not text holding a letter or digit")
    confirmation = decision.get("confirmation")
    if not is_sha(decided) or type(confirmation) is not str or confirmation != decided[:8]:
        problems.append(f"the confirmation {confirmation!r} is not the first 8 characters of the fingerprint")

    times = {}
    for key in ("review_started_at", "decided_at", "expires_at"):
        times[key] = parse_time(decision.get(key))
        if times[key] is None:
            problems.append(f"{key} {decision.get(key)!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    if times["decided_at"] and times["expires_at"] and times["expires_at"] - times["decided_at"] != timedelta(
            hours=24):
        problems.append("expires_at is not exactly 24 hours after decided_at (rule 4)")
    if times["review_started_at"] and times["decided_at"] and times["review_started_at"] > times["decided_at"]:
        problems.append("review_started_at is after decided_at")
    if pfacts.get("created_at") and times["review_started_at"] and pfacts["created_at"] > times["review_started_at"]:
        problems.append("review_started_at is before the proposal's created_at (Section 4 step 6)")
    facts["decided_at"], facts["expires_at"] = times["decided_at"], times["expires_at"]

    outcomes = decision.get("outcomes")
    if not isinstance(outcomes, list):
        problems.append("outcomes is not a list")
        outcomes = []
    per_posting = Counter()
    for number, entry in enumerate(outcomes, 1):
        where = f"outcome {number}"
        if not isinstance(entry, dict):
            problems.append(f"{where} is not an object")
            continue
        key = posting_key(entry)
        where = f"the outcome for {key}"
        per_posting[key] += 1
        outcome = entry.get("outcome")
        expected_keys = OUTCOME_KEYS | ({"escalated_to"} if outcome == "escalate" else set())
        if set(entry) != expected_keys:
            missing, extra = sorted(expected_keys - set(entry)), sorted(set(entry) - expected_keys)
            problems.append(f"{where} has keys missing {missing} and extra {extra}")
        if not all(isinstance(entry.get(k), str) for k in ("system", "board", "id")):
            problems.append(f"{where}: system, board and id must be text")
        if type(outcome) is not str or outcome not in OUTCOMES:
            problems.append(f"{where}: outcome {outcome!r} is not exactly one of {', '.join(OUTCOMES)} (lower case)")
        else:
            facts["counts"][outcome] += 1
            if outcome == "approve":
                facts["approved"].append(key)
        if not has_word(entry.get("reason")):
            problems.append(f"{where}: the reason is not text holding a letter or digit")
        if outcome == "escalate" and not has_word(entry.get("escalated_to")):
            problems.append(f"{where}: an escalation without whom it waits for (escalated_to, with a letter or digit)")
    postings = set(pfacts["postings"])
    for key in sorted(postings - set(per_posting)):
        problems.append(f"{key} has no outcome")
    for key in sorted(set(per_posting) - postings):
        problems.append(f"an outcome names {key}, which is not a proposal posting")
    for key, count in sorted(per_posting.items()):
        if count > 1:
            problems.append(f"{key} has {count} outcomes, not exactly one")
    return problems, facts


def review_problems(review, page: bytes, decision, proposal) -> list:
    """Section 3: review.json holds exactly proposal_id, fingerprint, review_page_sha256 and review_started_at, each
    equal to the decision's, and REVIEW.md still has the SHA-256 the decision stores (Section 4 step 6)."""
    if not isinstance(review, dict):
        return ["review.json is not a JSON object"]
    problems = exact_keys(review, REVIEW_KEYS, "review.json")
    proposal = proposal if isinstance(proposal, dict) else {}
    decision = decision if isinstance(decision, dict) else {}
    for key in sorted(REVIEW_KEYS):
        if key in review and review[key] != decision.get(key):
            show = short if key in ("fingerprint", "review_page_sha256") else repr
            problems.append(f"review.json's {key} {show(review[key])} is not the decision's "
                            f"{show(decision.get(key))}")
    if review.get("proposal_id") != proposal.get("proposal_id"):
        problems.append("review.json names another proposal")
    if review.get("fingerprint") != proposal.get("fingerprint"):
        problems.append("review.json's fingerprint is not the proposal's")
    page_sha = hashlib.sha256(page).hexdigest()
    if decision.get("review_page_sha256") != page_sha:
        problems.append(f"REVIEW.md's SHA-256 is {short(page_sha)}, not the decision's review_page_sha256 "
                        f"{short(decision.get('review_page_sha256'))}")
    return problems


# ---------------------------------------------------------------------------------------------------------------
# The run: what one invocation shares


class Run:
    """The repo, the queue folder, the folders named on the command line, and what has been read and checked."""

    def __init__(self, repo: Path, queue_dir: Path):
        self.repo = repo
        self.queue_dir = queue_dir
        self.approvals = repo / "js5" / "approvals"
        self.named = {}
        self.checked = {}
        self._queue = None
        self._decisions = None

    def shown(self, path: Path) -> str:
        """A path relative to the repo when it is inside it."""
        try:
            return str(path.resolve().relative_to(self.repo))
        except ValueError:
            return str(path)

    def folder_for(self, proposal_id):
        """The proposal folder for a proposal id: a folder named on the command line, else js5/approvals/<id>."""
        if not valid_proposal_id(proposal_id):
            return None
        folder = self.named.get(proposal_id) or self.approvals / proposal_id
        return folder if (folder / "proposal.json").is_file() else None

    def queue_versions(self):
        """([(N, file name, data)] sorted by N, [odd file names]) for the queue folder. BrokenInput if unreadable."""
        if self._queue is None:
            versions, odd = [], []
            if self.queue_dir.is_dir():
                for path in sorted(self.queue_dir.iterdir()):  # Section 4 step 8: every file in the folder
                    match = QUEUE_NAME_RE.fullmatch(path.name)
                    if match and path.is_file():
                        versions.append((int(match.group(1)), path.name, read_json(path)))
                    else:
                        odd.append(path.name)
            versions.sort(key=lambda item: item[0])
            self._queue = (versions, odd)
        return self._queue

    def decisions(self) -> list:
        """[(proposal id, decided_at, {posting key: outcome})] for every valid decision record in js5/approvals/ and
        the folders named on the command line. A record that is invalid or cannot be read counts as no decision
        (Section 6), so it is left out."""
        if self._decisions is None:
            folders = set(self.named.values())
            if self.approvals.is_dir():
                folders.update(p for p in self.approvals.iterdir() if p.is_dir())
            self._decisions = []
            for folder in sorted(folders):
                try:
                    files = load_folder(folder)
                except BrokenInput:
                    continue
                p_problems, pfacts = proposal_problems(files["proposal"], folder.name)
                if p_problems:
                    continue
                d_problems, dfacts = decision_problems(files["decision"], files["proposal"], pfacts)
                d_problems += review_problems(files["review"], files["page"], files["decision"], files["proposal"])
                if d_problems:
                    continue
                outcomes = {posting_key(entry): entry["outcome"] for entry in files["decision"]["outcomes"]}
                self._decisions.append((folder.name, dfacts["decided_at"], outcomes))
        return self._decisions

    def naming(self, decision_id: str) -> list:
        """The queue versions whose decision_id is this decision."""
        return [name for _, name, data in self.queue_versions()[0]
                if isinstance(data, dict) and data.get("decision_id") == decision_id]


def queue_file_name(value):
    """A queue_file or previous value when it is a bare queue.v<N>.json file name (Section 4: "as a file name")."""
    return value if isinstance(value, str) and QUEUE_NAME_RE.fullmatch(value) else None


# ---------------------------------------------------------------------------------------------------------------
# Checks 3 to 6 for one folder


def _time_problem(record: dict, key: str, where: str) -> list:
    """A problem when record[key] is not a real UTC time written YYYY-MM-DDTHH:MM:SSZ in ASCII digits."""
    if parse_time(record.get(key)) is None:
        return [f"{where}'s {key} {record.get(key)!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ"]
    return []


def _revoke_problems(closed: dict) -> list:
    """Section 5: what a revocation's closed.json holds."""
    problems = exact_keys(closed, REVOKE_KEYS, "closed.json (by revoke)")
    if type(closed.get("revoked_by")) is not str or closed.get("revoked_by") != APPROVER:
        problems.append(f"revoked_by is {closed.get('revoked_by')!r}; only {APPROVER!r} may revoke (Section 5)")
    if not has_word(closed.get("authority")):
        problems.append("the revocation's authority is not text holding a letter or digit")
    reason = closed.get("reason")
    if not has_word(reason):
        problems.append("the revocation's reason is not text holding a letter or digit")
    elif reason != reason.strip():
        problems.append("the revocation's reason is not trimmed")
    if closed.get("started_work") != STARTED_WORK:
        problems.append(f"started_work is {closed.get('started_work')!r}, not {STARTED_WORK!r}")
    return problems + _time_problem(closed, "revoked_at", "closed.json")


def _cancel_problems(closed: dict, pfacts: dict) -> list:
    """Section 4, "What closing writes": a cancel's closed.json and the shape of each change."""
    problems = exact_keys(closed, CANCEL_KEYS, "closed.json (by cancel)") + _time_problem(
        closed, "cancelled_at", "closed.json")
    if not is_text(closed.get("fresh_run")):
        problems.append("closed.json (by cancel) names no fresh_run")
    changes = closed.get("changes")
    if not isinstance(changes, list):
        return problems + ["closed.json's changes is not a list"]
    for number, change in enumerate(changes, 1):
        where = f"change {number}"
        if not isinstance(change, dict):
            problems.append(f"{where} is not an object")
            continue
        kind = change.get("change")
        expected = {"posting", "board", "change"} | ({"fields"} if kind == "changed" else set())
        problems += exact_keys(change, expected, where)
        if kind not in CHANGE_KINDS:
            problems.append(f"{where}: change {kind!r} is not one of {', '.join(repr(k) for k in CHANGE_KINDS)}")
        key = change.get("posting")
        if not isinstance(key, str) or norm_text(key) not in pfacts["postings"]:
            problems.append(f"{where} names {key!r}, which is not a proposal posting")
        elif change.get("board") != ":".join(norm_text(key).split(":")[:2]):
            problems.append(f"{where}: board {change.get('board')!r} is not the board of {key}")
        fields = change.get("fields")
        if kind == "changed" and not (isinstance(fields, list) and fields and all(is_text(f) for f in fields)):
            problems.append(f"{where}: a change without the fields that changed")
    return problems


def later_decision_problems(run: Run, pid, dfacts: dict, used) -> list:
    """Section 4 step 7: no valid decision decided after this one, and not after the use, gives a posting this
    decision approves another outcome (a newer no beats an older yes)."""
    if dfacts["decided_at"] is None or used is None:
        return []
    problems = []
    for other, decided, outcomes in run.decisions():
        if other == pid or not dfacts["decided_at"] < decided <= used:
            continue
        for key in dfacts["approved"]:
            if key in outcomes and outcomes[key] != "approve":
                problems.append(f"{key} was approved here, but the later decision d-{other} "
                                f"({decided.strftime('%Y-%m-%dT%H:%M:%SZ')}) says {outcomes[key]}: a newer no beats "
                                "an older yes")
    return problems


def closing(run: Run, files: dict, proposal: dict, pfacts: dict, dfacts: dict):
    """Check 3. Returns (problems, summary, closed_by)."""
    closed, written = files["closed"], files["queue_written"]
    pid = proposal.get("proposal_id")
    decision_id = f"d-{pid}"
    naming = run.naming(decision_id)
    problems = []
    if closed is None:
        if naming:
            problems.append(f"no closed.json, yet {', '.join(naming)} names this decision")
        if written is not None:
            problems.append("no closed.json, yet queue-written.json exists")
        return problems, "not closed (never used, revoked or cancelled); the queue holds nothing from it", None
    if not isinstance(closed, dict):
        return ["closed.json is not a JSON object"], "", "?"
    by = closed.get("by")
    if closed.get("decision_id") != decision_id:
        problems.append(f"closed.json names decision {closed.get('decision_id')!r}, not {decision_id}")
    if closed.get("proposal_id") != pid:
        problems.append(f"closed.json names proposal {closed.get('proposal_id')!r}, not {pid}")
    if by in ("revoke", "cancel"):
        problems += _revoke_problems(closed) if by == "revoke" else _cancel_problems(closed, pfacts)
        if naming:
            problems.append(f"closed by {by}, yet {', '.join(naming)} names this decision: the queue must hold "
                            "nothing from it")
        if written is not None:
            problems.append(f"closed by {by}, yet queue-written.json exists")
        when = f" at {closed['cancelled_at']}" if by == "cancel" and isinstance(closed.get("cancelled_at"), str) else ""
        return problems, f"closed by {by}{when}, not used; the queue holds nothing from it", by
    if by != "use":
        return problems + [f"closed.json's by is {by!r}, not use, revoke or cancel"], "", "?"

    problems += exact_keys(closed, USE_KEYS, "closed.json (by use)")
    if closed.get("fingerprint") != dfacts["fingerprint"]:
        problems.append(f"closed.json's fingerprint {short(closed.get('fingerprint'))} is not the decided one")
    used = parse_time(closed.get("used_at"))
    if used is None:
        problems.append(f"used_at {closed.get('used_at')!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    else:
        if dfacts["expires_at"] is None:
            problems.append("used, though the record's expires_at is not a valid time, so no use could be in time")
        elif not used < dfacts["expires_at"]:
            problems.append(f"used at {closed['used_at']}, not before expires_at: the yes had expired (rule 4)")
        if dfacts["decided_at"] is None:
            problems.append("used, though the record's decided_at is not a valid time")
        elif used < dfacts["decided_at"]:
            problems.append(f"used at {closed['used_at']}, before decided_at")
    problems += later_decision_problems(run, pid, dfacts, used)
    expires = dfacts["expires_at"].strftime("%Y-%m-%dT%H:%M:%SZ") if dfacts["expires_at"] else "?"
    in_time = f"closed by use at {closed.get('used_at')}, before expires_at {expires}"
    if not dfacts["approved"]:  # Section 4 step 11: nothing approved, so no queue version is written
        if naming:
            problems.append(f"the decision approves nothing, yet {', '.join(naming)} names it")
        if written is not None:
            problems.append("the decision approves nothing, yet queue-written.json exists")
        return problems, f"{in_time}; it approves nothing, so no queue version was written", "use"
    if not naming and written is None:  # step 11: the queue write failed after closing; the gate failed closed
        return problems, f"{in_time}; the queue write did not happen, so its approved postings are unwritten", "use"
    if len(naming) != 1:
        problems.append("no queue version names this decision" if not naming else
                        f"{len(naming)} queue versions name this decision ({', '.join(naming)}): used more than once")
    if written is None:
        problems.append("no queue-written.json in the proposal folder")
    elif not isinstance(written, dict):
        problems.append("queue-written.json is not a JSON object")
    else:
        if written.get("decision_id") != decision_id:
            problems.append(f"queue-written.json names decision {written.get('decision_id')!r}")
        if len(naming) == 1 and written.get("queue_file") != naming[0]:
            problems.append(f"queue-written.json's queue_file is {written.get('queue_file')!r}, not the file name "
                            f"{naming[0]!r}")
    return problems, f"{in_time}; used once ({naming[0] if naming else '?'})", "use"


def _sources_problems(sources, saved: dict, fresh_run: str) -> list:
    """closed.json's fresh_sources: one entry per scope board (board, status, sha256, file), matching its answer."""
    if not isinstance(sources, list):
        return ["closed.json's fresh_sources is not a list"]
    problems, seen = [], set()
    for number, source in enumerate(sources, 1):
        where = f"fresh_sources item {number}"
        if not isinstance(source, dict):
            problems.append(f"{where} is not an object")
            continue
        problems += exact_keys(source, SOURCE_KEYS, where)
        board = source.get("board")
        if board not in saved:
            problems.append(f"{where} names board {board!r}, which is not a scope board")
            continue
        if board in seen:
            problems.append(f"fresh_sources lists {board} twice")
        seen.add(board)
        if source.get("status") != saved[board]["status"] or type(source.get("status")) is not int:
            problems.append(f"fresh_sources[{board}]'s status {source.get('status')!r} is not the saved answer's "
                            f"{saved[board]['status']!r}")
        if source.get("sha256") != saved[board]["sha256"]:
            problems.append(f"fresh_sources[{board}]'s sha256 {short(source.get('sha256'))} is not the SHA-256 of the "
                            f"saved answer ({short(saved[board]['sha256'])})")
        system, name = board.split(":", 1)
        tail = f"boards/{system}-{name}/attempt-1.json.gz"
        file = source.get("file")
        if not isinstance(file, str) or not file.replace("\\", "/").endswith(tail):
            problems.append(f"fresh_sources[{board}]'s file {file!r} is not the saved answer {fresh_run}/{tail}")
    for board in sorted(set(saved) - seen):
        problems.append(f"fresh_sources has no entry for {board}")
    return problems


def fresh_problems(run: Run, proposal: dict, pfacts: dict, closed: dict, decided):
    """Check 4's comparison (Section 4 step 9). Returns (problems, summary). BrokenInput when a saved answer's files
    cannot be read."""
    fresh_run = closed.get("fresh_run")
    if not is_text(fresh_run):
        return ["closed.json names no fresh_run"], ""
    if not FRESH_RUN_RE.fullmatch(fresh_run):
        return [f"fresh_run {fresh_run!r} is not js5/runs/<UTC time>-gate-use (or -2, -3 for a second use in the same "
                "second), relative to the repo"], ""
    run_dir = (run.repo / fresh_run).resolve()
    if not run_dir.is_dir():
        raise BrokenInput(f"{fresh_run}: the fresh run folder does not exist")
    problems, found, saved = [], {}, {}
    for board in pfacts["boards"]:
        system, name = BOARD_RE.fullmatch(board).groups()
        board_problems, found[board], saved[board] = read_fresh_board(run_dir, system, name)
        problems += [f"{board}: {problem}" for problem in board_problems]
    if closed.get("by") == "use":
        problems += _sources_problems(closed.get("fresh_sources"), saved, fresh_run)
    bound = proposal["bound"]
    rebuilt_bound = copy.deepcopy(bound)
    rebuilt, complete = [], True
    evidence = bound.get("evidence") if isinstance(bound.get("evidence"), dict) else {}
    for key, label in (("filter_version", "FILTER.md's version"), ("profile_sha256", "Jane's profile SHA-256")):
        fresh_key = f"fresh_{key}"
        if fresh_key not in closed:
            continue  # a cancel does not record them; check 3 reports a use without them
        if not isinstance(closed[fresh_key], str):
            problems.append(f"closed.json's {fresh_key} is not text")
            complete = False
        elif norm_text(closed[fresh_key]) != norm_text(str(evidence.get(key))):
            problems.append(f"{label} at use ({closed[fresh_key]!r}) is not the bound {evidence.get(key)!r} (rule 3)")
        if isinstance(rebuilt_bound.get("evidence"), dict):
            rebuilt_bound["evidence"][key] = closed[fresh_key]
    for key, posting in pfacts["postings"].items():
        board = ":".join(key.split(":")[:2])
        if board not in found:
            problems.append(f"{key}: its board is not in the scope, so it was not fetched again")
            complete = False
            continue
        if found[board] is None:
            problems.append(f"{key} cannot be compared: its board's saved answer holds no postings to read")
            complete = False
            continue
        matches = found[board].get(norm_text(posting["id"]) if isinstance(posting.get("id"), str) else None, [])
        distinct = []
        for match in matches:  # identical copies are one posting (Section 4 step 9)
            if not any(same_canonical(match, other) for other in distinct):
                distinct.append(match)
        if not distinct:
            problems.append(f"{key} is gone from the fresh answer")
            complete = False
            continue
        if len(distinct) > 1:
            problems.append(f"{key} is listed twice in the fresh answer, with different content ({len(distinct)} "
                            "versions)")
            complete = False
            continue
        fresh = distinct[0]
        changed = []
        for field in POSTING_KEYS:
            try:
                same = canonical_posting({field: fresh[field]}) == canonical_posting({field: posting.get(field)})
            except NotCanonical:
                same = False
            if not same:
                changed.append(field)
        if changed:
            problems.append(f"{key} changed: {', '.join(changed)}")
        rebuilt.append(fresh)
    if complete and pfacts["postings"]:
        rebuilt_bound["target"]["postings"] = rebuilt
        try:
            again = fingerprint(rebuilt_bound)
        except NotCanonical as exc:
            again = f"(cannot be computed: {exc})"
        if again != decided:
            problems.append(f"the fingerprint recomputed with the rebuilt postings and the evidence read at use is "
                            f"{short(again)}, not the decided {short(decided)}")
    return problems, (f"{len(rebuilt)} posting(s) rebuilt from {len(pfacts['boards'])} saved answer(s) in "
                      f"{fresh_run}: all present and unchanged; evidence at use equals bound; fingerprint "
                      f"{short(decided)} matches")


def queue_entry_problems(run: Run, files: dict, proposal: dict, pfacts: dict, dfacts: dict, record_ok: bool):
    """Check 5 for a decision closed by use that wrote a queue version. Returns (problems, summary)."""
    written = files["queue_written"]
    if not isinstance(written, dict):
        return ["no queue-written.json, so no queue version holds this decision's postings"], ""
    problems = exact_keys(written, QUEUE_WRITTEN_KEYS, "queue-written.json")
    decision_id = f"d-{proposal.get('proposal_id')}"
    if parse_time(written.get("written_at")) is None:
        problems.append("queue-written.json's written_at is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    name = queue_file_name(written.get("queue_file"))
    if name is None or not (run.queue_dir / name).is_file():
        return problems + [f"the queue file named in queue-written.json ({written.get('queue_file')!r}) is not the "
                           "file name of a queue version"], ""
    versions = run.queue_versions()[0]
    by_name = {n: (number, data) for number, n, data in versions}
    number, queue = by_name[name]
    if not isinstance(queue, dict):
        return problems + [f"{name} is not a JSON object"], ""
    if queue.get("decision_id") != decision_id:
        problems.append(f"{name} names decision {queue.get('decision_id')!r}, not {decision_id}")
    if queue.get("proposal_id") != proposal.get("proposal_id"):
        problems.append(f"{name} names proposal {queue.get('proposal_id')!r}")
    if queue.get("fingerprint") != dfacts["fingerprint"]:
        problems.append(f"{name}'s fingerprint {short(queue.get('fingerprint'))} is not the decided one")
    if not record_ok:
        problems.append(f"{name} holds this decision, but its record is not valid (checks 1 and 2): nothing from it "
                        "may be queued")
    before = [data for n, _, data in versions if n == number - 1]
    before = before[0].get("postings") if before and isinstance(before[0], dict) else []
    already = {posting_key(p): p for p in before if isinstance(p, dict)} if isinstance(before, list) else {}
    approved = set(dfacts["approved"])
    expected_added = [key for key in pfacts["order"] if key in approved and key not in already]
    added = queue.get("added")
    if not isinstance(added, list) or not all(isinstance(item, str) for item in added):
        problems.append(f"{name}'s added is not a list of system:board:id")
        added = []
    for key in added:
        if key not in approved:
            problems.append(f"{key} is in {name}'s added list but was not approved in this decision")
    if added != expected_added and all(key in approved for key in added):
        problems.append(f"{name}'s added is {added}, not the approved postings not already queued, in the proposal's "
                        f"order ({expected_added})")
    postings = queue.get("postings") if isinstance(queue.get("postings"), list) else []
    queued = {posting_key(p): p for p in postings if isinstance(p, dict)}
    for key in dfacts["approved"]:
        bound = pfacts["postings"].get(key)
        if key in already:  # Section 4 step 8: already queued, so it must hold the same content
            if not same_canonical(already[key], bound):
                problems.append(f"{key} was approved but is already queued with other content")
        elif key not in queued:
            problems.append(f"{key} was approved but is not in {name}")
        elif queued[key] != bound:
            how = "the same only after normalization" if same_canonical(queued[key], bound) else "content differs"
            problems.append(f"{key} is in {name} but not exactly as in proposal.json ({how})")
    return problems, (f"{name}: decision and fingerprint match; {len(approved)} approved posting(s) queued as bound; "
                      f"added {len(added)}, in the proposal's order")


FENCE_RE = re.compile(r"```json[ \t]*\n(.*?)\n[ \t]*```", re.S)
HEADING_RE = re.compile(r"(#{1,6})[ \t]+(.*)")


def filter_version_now(path: Path):
    """FILTER.md's version now (Section 2): the `version` in the JSON block under its newest "Section 7" heading,
    read as the last such heading in the file, its first ```json block before the next heading of the same or a
    higher level. None when there is no such block."""
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except (OSError, UnicodeDecodeError):
        return None
    headings = [(i, len(m.group(1))) for i, line in enumerate(lines)
                for m in [HEADING_RE.match(line)] if m and "Section 7" in m.group(2)]
    if not headings:
        return None
    start, level = headings[-1]
    end = len(lines)
    in_fence = False
    for i in range(start + 1, len(lines)):
        if lines[i].lstrip().startswith("```"):
            in_fence = not in_fence
        match = None if in_fence else HEADING_RE.match(lines[i])
        if match and len(match.group(1)) <= level:
            end = i
            break
    block = FENCE_RE.search("\n".join(lines[start + 1:end]))
    if not block:
        return None
    try:
        data = parse_json(block.group(1).encode("utf-8"), "FILTER.md")
    except BrokenInput:
        return None
    return data.get("version") if isinstance(data, dict) and isinstance(data.get("version"), str) else None


def evidence_now(run: Run, proposal: dict) -> str:
    """Check 6 (informational): FILTER.md's version and Jane's profile now, against `bound.evidence`."""
    bound = proposal.get("bound") if isinstance(proposal.get("bound"), dict) else {}
    evidence = bound.get("evidence") if isinstance(bound.get("evidence"), dict) else {}
    parts = []
    version = filter_version_now(run.repo / "FILTER.md")
    bound_version = evidence.get("filter_version")
    if version is None:
        parts.append("FILTER.md's version cannot be read now")
    else:
        parts.append(f"FILTER.md version now {version!r}, bound {bound_version!r}: "
                     f"{'same' if version == bound_version else 'different'}")
    try:
        profile = hashlib.sha256((run.repo / "persona" / "jane-doe.json").read_bytes()).hexdigest()
        parts.append(f"persona/jane-doe.json SHA-256 now {short(profile)}: "
                     f"{'same' if profile == evidence.get('profile_sha256') else 'different from bound'}")
    except OSError:
        parts.append("persona/jane-doe.json cannot be read now")
    return "; ".join(parts) + " (both may change after the use; the check at use is what counted)"


def result(number, name: str, status: str, summary: str, details=()) -> dict:
    """One line of the report."""
    return {"check": number, "name": name, "status": status, "summary": summary, "details": list(details)}


def from_problems(number, name: str, problems: list, summary: str) -> dict:
    """PASS with the summary when there are no problems, else FAIL listing them."""
    if problems:
        return result(number, name, FAIL, f"{len(problems)} problem(s)", problems)
    return result(number, name, PASS, summary)


def load_folder(folder: Path) -> dict:
    """A proposal folder's files. proposal.json, decision.json, review.json and REVIEW.md must exist."""
    if not folder.is_dir():
        raise BrokenInput(f"{folder}: no such proposal folder")
    files = {"proposal": read_json(folder / "proposal.json"), "decision": read_json(folder / "decision.json"),
             "review": read_json(folder / "review.json"), "page": read_bytes(folder / "REVIEW.md")}
    for name, key in (("closed.json", "closed"), ("queue-written.json", "queue_written")):
        files[key] = read_json(folder / name) if (folder / name).exists() else None
    return files


def check_folder(run: Run, folder: Path) -> dict:
    """Checks 1 to 6 on one proposal folder: {"results": [...], "facts": {...}}. Each folder is checked once."""
    folder = folder.resolve()
    if folder in run.checked:
        return run.checked[folder]
    report = {"results": [], "facts": {"postings": {}, "approved": [], "decision_id": None}}
    run.checked[folder] = report
    results = report["results"]
    try:
        files = load_folder(folder)
    except BrokenInput as exc:
        results.append(result("-", "files", ERROR, str(exc)))
        return report
    proposal, decision = files["proposal"], files["decision"]
    p_problems, pfacts = proposal_problems(proposal, folder.name)
    results.append(from_problems(1, "proposal", p_problems,
                                 f"format {PROPOSAL_FORMAT}; fingerprint {short(pfacts['fingerprint'])} recomputed "
                                 f"from bound; {pfacts['count']} posting(s), at most {pfacts.get('limit', MAX_POSTINGS)}, each with its "
                                 "own hash and nine keys; the six fields, fixed texts and scope as Section 2 says"))
    if not isinstance(proposal, dict):
        return report
    d_problems, dfacts = decision_problems(decision, proposal, pfacts)
    d_problems += review_problems(files["review"], files["page"], decision, proposal)
    counts = ", ".join(f"{dfacts['counts'][o]} {o}" for o in OUTCOMES if dfacts["counts"][o])
    results.append(from_problems(2, "decision", d_problems,
                                 f"valid record by {APPROVER}, confirmation {str(dfacts['fingerprint'])[:8]}; "
                                 f"{counts}; expires 24 hours after the decision; REVIEW.md matches"))
    report["facts"] = {"postings": pfacts["postings"], "approved": dfacts["approved"], "order": pfacts["order"],
                       "decision_id": f"d-{proposal.get('proposal_id')}"}
    record_ok = not p_problems and not d_problems

    closed_by = "?"
    try:
        problems, summary, closed_by = closing(run, files, proposal, pfacts, dfacts)
        results.append(from_problems(3, "closing", problems, summary))
    except BrokenInput as exc:
        results.append(result(3, "closing", ERROR, str(exc)))
    closed = files["closed"] if isinstance(files["closed"], dict) else {}
    usable = isinstance(proposal.get("bound"), dict) and isinstance(proposal["bound"].get("target"), dict)
    if closed_by == "use":
        if not usable:
            results.append(result(4, "fresh content", FAIL, "bound has no target holding postings to rebuild"))
        else:
            try:
                problems, summary = fresh_problems(run, proposal, pfacts, closed, dfacts["fingerprint"])
                results.append(from_problems(4, "fresh content", problems, summary))
            except BrokenInput as exc:
                results.append(result(4, "fresh content", ERROR, str(exc)))
        naming = run.naming(f"d-{proposal.get('proposal_id')}")
        if not dfacts["approved"] and not naming and files["queue_written"] is None:
            results.append(result(5, "queue", INFO, "the decision approves nothing: no queue version (Section 4)"))
        elif dfacts["approved"] and not naming and files["queue_written"] is None:
            results.append(result(5, "queue", INFO, "the queue write did not happen after closing: "
                                                    f"{len(dfacts['approved'])} approved posting(s) unwritten"))
        else:
            try:
                problems, summary = queue_entry_problems(run, files, proposal, pfacts, dfacts, record_ok)
                results.append(from_problems(5, "queue", problems, summary))
            except BrokenInput as exc:
                results.append(result(5, "queue", ERROR, str(exc)))
    elif closed_by == "cancel" and usable:
        try:
            found, _ = fresh_problems(run, proposal, pfacts, closed, dfacts["fingerprint"])
            summary = ("cancelled; this check also finds a change in the fresh content" if found else
                       "cancelled, but this check finds every posting unchanged: the cancel can only come from "
                       "FILTER.md's version or the profile, which closed.json does not record, or the gate and this "
                       "check disagree")
            changes = json.dumps(closed.get("changes"), ensure_ascii=True)
            results.append(result(4, "fresh content", INFO, summary,
                                  found + [f"closed.json's changes: {changes[:300]}"]))
        except BrokenInput as exc:
            results.append(result(4, "fresh content", INFO, f"cancelled; the fresh run cannot be read ({exc})"))
        results.append(result(5, "queue", INFO, "not used: check 3 covers that the queue holds nothing from it"))
    else:
        results.append(result(4, "fresh content", INFO, "not used: no fresh content to compare"))
        results.append(result(5, "queue", INFO, "not used: check 3 covers that the queue holds nothing from it"))
    results.append(result(6, "evidence now", INFO, evidence_now(run, proposal)))
    return report


# ---------------------------------------------------------------------------------------------------------------
# Check 5, over every queue version


def queue_versions_check(run: Run) -> dict:
    """Section 4 step 8 over the queue folder: only queue.v<N>.json files, numbered 1 to N, exactly the queue file's
    keys, `previous` the file name before, kept postings, `added` in order, and each named decision's checks."""
    try:
        versions, odd = run.queue_versions()
    except BrokenInput as exc:
        return result("5g", "all queue versions", ERROR, str(exc))
    problems, broken = [f"{name} is in the queue folder but not named queue.v<N>.json (Section 4 step 8)"
                        for name in odd], False
    numbers = [n for n, _, _ in versions]
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append(f"the versions are numbered {numbers}, not 1 to {len(numbers)}")
    users = {}
    previous_name, previous_postings = None, []
    for number, name, queue in versions:
        if not isinstance(queue, dict):
            problems.append(f"{name} is not a JSON object")
            previous_name, previous_postings = name, []
            continue
        problems += exact_keys(queue, QUEUE_KEYS, name)
        if queue.get("format") != QUEUE_FORMAT:
            problems.append(f"{name}'s format is {queue.get('format')!r}, not {QUEUE_FORMAT!r}")
        if type(queue.get("version")) is not int or queue.get("version") != number:
            problems.append(f"{name}'s version is {queue.get('version')!r}, not {number}")
        expected_previous = previous_name if number > 1 else None
        previous = queue.get("previous")
        if previous != expected_previous:
            problems.append(f"{name}'s previous is {previous!r}, not the file name {expected_previous!r}")
        if parse_time(queue.get("written_at")) is None:
            problems.append(f"{name}'s written_at is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
        postings = queue.get("postings")
        if not isinstance(postings, list) or not all(isinstance(p, dict) for p in postings):
            problems.append(f"{name}'s postings is not a list of postings")
            postings = [p for p in postings if isinstance(p, dict)] if isinstance(postings, list) else []
        keys = [posting_key(p) for p in postings]
        for key, count in sorted(Counter(keys).items()):
            if count > 1:
                problems.append(f"{name} holds {key} {count} times")
        if postings[:len(previous_postings)] != previous_postings:
            problems.append(f"{name} does not keep {previous_name}'s postings, in order, at its start")
        new = postings[len(previous_postings):]
        added = queue.get("added") if isinstance(queue.get("added"), list) else []
        if [posting_key(p) for p in new] != [str(a) for a in added]:
            problems.append(f"{name}'s new postings {[posting_key(p) for p in new]} are not its added list "
                            f"{[str(a) for a in added]}, in order")
        pid, decision_id = queue.get("proposal_id"), queue.get("decision_id")
        users.setdefault(decision_id, []).append(name)
        if decision_id != f"d-{pid}":
            problems.append(f"{name}'s decision_id {decision_id!r} is not 'd-' followed by its proposal_id")
        folder = run.folder_for(pid)
        if folder is None:
            problems.append(f"{name} names {decision_id!r}, which has no proposal folder: its postings were not "
                            "approved in any decision on record")
        else:
            report = check_folder(run, folder)
            failing = [f"{r['check']} {r['name']}" for r in report["results"]
                       if r["status"] in (FAIL, ERROR) and r["check"] in ("-", 1, 2, 3, 4, 5)]
            broken = broken or any(r["status"] == ERROR for r in report["results"])
            if failing:
                problems.append(f"{name} names {decision_id}, which fails check(s): {', '.join(failing)}")
            approved, bound = set(report["facts"]["approved"]), report["facts"]["postings"]
            kept = {posting_key(p) for p in previous_postings}
            expected = [key for key in report["facts"].get("order", []) if key in approved and key not in kept]
            if expected != [str(a) for a in added]:
                problems.append(f"{name}'s added {[str(a) for a in added]} is not {decision_id}'s approved postings "
                                f"not already queued, in the proposal's order ({expected})")
            for posting in new:
                key = posting_key(posting)
                if key not in approved:
                    problems.append(f"{name} queues {key}, which was not approved in {decision_id}")
                elif posting != bound.get(key):
                    problems.append(f"{name} queues {key} not exactly as bound in {decision_id}")
        previous_name, previous_postings = name, postings
    for decision_id, names in sorted(users.items(), key=lambda item: str(item[0])):
        if len(names) > 1:
            problems.append(f"{decision_id} is named by {len(names)} queue versions ({', '.join(names)}): a yes is "
                            "used once")
    if broken:
        return result("5g", "all queue versions", ERROR, "a decision the queue names has broken input", problems)
    last = versions[-1][2] if versions and isinstance(versions[-1][2], dict) else {}
    total = len(last["postings"]) if isinstance(last.get("postings"), list) else 0
    summary = (f"{len(versions)} version(s) numbered 1 to {len(versions)}, each keeping the one before; every "
               f"queued posting ({total}) approved, exactly as bound, in a decision that passes checks 1 to 5"
               if versions else "no queue versions yet")
    return from_problems("5g", "all queue versions", problems, summary)


# ---------------------------------------------------------------------------------------------------------------
# The command line


def print_result(item: dict) -> None:
    """One check: status, number and name, summary, then one line per problem."""
    print(f"  {item['status']:<5} {item['check']} {item['name']}: {item['summary']}")
    for detail in item["details"]:
        print(f"          - {detail}")


def folders_to_check(run: Run, names: list, every: bool):
    """(folders, errors): the folders named, then with --all each folder whose closed.json says by: use."""
    folders, errors = [], []
    for name in names:
        path = Path(name)
        if path.is_dir():
            folder = path.resolve()
        elif valid_proposal_id(name):
            folder = (run.approvals / name).resolve()
        else:
            errors.append(f"{name}: neither a folder nor a proposal id")
            continue
        if folder not in folders:
            folders.append(folder)
    if every and run.approvals.is_dir():
        for folder in sorted(p for p in run.approvals.iterdir() if p.is_dir()):
            if (folder / "closed.json").exists():
                try:
                    closed = read_json(folder / "closed.json")
                except BrokenInput as exc:
                    errors.append(str(exc))
                    continue
                if isinstance(closed, dict) and closed.get("by") == "use" and folder.resolve() not in folders:
                    folders.append(folder.resolve())
    return folders, errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The independent check of the approval gate (APPROVAL.md, "
                                                 "Section 8). Reads saved files only.")
    parser.add_argument("proposals", nargs="*", help="proposal folders or proposal ids")
    parser.add_argument("--all", action="store_true", help="every folder in js5/approvals/ closed by use")
    parser.add_argument("--repo", type=Path, default=REPO, help="the repo (default: the folder above tools/)")
    parser.add_argument("--queue", type=Path, help="the queue folder (default: <repo>/js5/queue)")
    args = parser.parse_args(argv)
    if not args.proposals and not args.all:
        parser.error("name at least one proposal folder or id, or pass --all")
    repo = args.repo.resolve()
    run = Run(repo, (args.queue or repo / "js5" / "queue").resolve())
    folders, errors = folders_to_check(run, args.proposals, args.all)
    for folder in folders:
        run.named.setdefault(folder.name, folder)

    totals = Counter()
    for error in errors:
        print(f"ERROR {error}")
        totals[ERROR] += 1
    if args.all and not folders:
        print("No proposal folder in js5/approvals/ is closed by use.")
    for folder in folders:
        print(f"Proposal {run.shown(folder)} (independent check, APPROVAL.md Section 8)")
        report = check_folder(run, folder)
        for item in report["results"]:
            print_result(item)
        counts = Counter(item["status"] for item in report["results"])
        totals.update(counts)
        print(f"  Summary: {counts[PASS]} passed, {counts[FAIL]} failed, {counts[INFO]} informational"
              + (f", {counts[ERROR]} broken" if counts[ERROR] else ""))
        print()
    print(f"Queue {run.shown(run.queue_dir)}")
    overall = queue_versions_check(run)
    print_result(overall)
    totals[overall["status"]] += 1
    code = 2 if totals[ERROR] else 1 if totals[FAIL] else 0
    print()
    print(f"Overall: {len(folders)} proposal folder(s); {totals[PASS]} passed, {totals[FAIL]} failed, "
          f"{totals[INFO]} informational, {totals[ERROR]} broken. Exit {code}.")
    return code


if __name__ == "__main__":
    sys.exit(main())
