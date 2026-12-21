"""Canonical serialization and fingerprint of a proposal (APPROVAL.md 3, 14 C1/C2/C5).

    fingerprint = sha256(b"js5-proposal-v1\\n" + canonical_bytes(proposal)).hexdigest()

canonical_bytes validates the proposal and refuses (ProposalFormatError) anything the
spec does not allow; it never converts a bad value into a good one. It does not mutate
its input.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime

PREFIX = b"js5-proposal-v1\n"
TOP_FIELDS = ("schema_version", "spec_version", "spec_sha256", "candidate_ref", "approvers",
              "created_at", "expires_at", "source_snapshot", "postings", "attention_budget")
NOT_HASHED_TOP = {"fingerprint"}
POSTING_FIELDS = ("board", "ats", "id", "title", "url", "action", "evidence", "flags",
                  "queue_position")
NOT_HASHED_ANYWHERE = {"recommendation"}
ALLOWED_ACTIONS = {"shortlist_for_manual_review"}
ALLOWED_FLAGS = {"sponsorship_unverified", "clearance_unverified", "gone_twin"}
BOARD_ATS = {"databricks": "greenhouse", "stripe": "greenhouse", "spotify": "lever"}
ATTENTION_BUDGET = 10

TIME_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")   # used with fullmatch (R7)
SHA_RE = re.compile(r"[0-9a-f]{64}")
ID_RE = {"greenhouse": re.compile(r"[1-9][0-9]*"),
         "lever": re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")}


class ProposalFormatError(ValueError):
    """The proposal does not satisfy APPROVAL.md 3.1/3.2; it cannot be fingerprinted."""


def _fail(msg: str):
    raise ProposalFormatError(msg)


def is_utc_time(value) -> bool:
    if not isinstance(value, str) or not TIME_RE.fullmatch(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def parse_time(value: str) -> datetime:
    if not is_utc_time(value):
        _fail(f"time {value!r} is not YYYY-MM-DDTHH:MM:SSZ")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def collapse(title: str) -> str:
    return " ".join(title.split())


def _clean(value, where: str):
    """Return a normalized copy: NFC strings, comments and recommendations dropped, types checked."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float):
        _fail(f"{where}: float values are not allowed")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, list):
        return [_clean(v, f"{where}[{i}]") for i, v in enumerate(value)]
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if not isinstance(k, str):
                _fail(f"{where}: key {k!r} is not a string")
            if k.startswith("_") or k in NOT_HASHED_ANYWHERE:
                continue
            nk = unicodedata.normalize("NFC", k)
            if nk in out:
                _fail(f"{where}: key {nk!r} collides after NFC normalization")
            if nk.endswith("_at") and not is_utc_time(v):
                _fail(f"{where}.{nk}: time {v!r} is not YYYY-MM-DDTHH:MM:SSZ")
            out[nk] = _clean(v, f"{where}.{nk}")
        return out
    _fail(f"{where}: unsupported type {type(value).__name__}")


def _exact_fields(obj: dict, required, where: str) -> None:
    missing = [f for f in required if f not in obj]
    if missing:
        _fail(f"{where}: missing field(s) {missing}")
    unknown = sorted(set(obj) - set(required))
    if unknown:
        _fail(f"{where}: unknown field(s) {unknown}")


def normalized(proposal: dict) -> dict:
    """Validate and return the normalized hashed content of a proposal."""
    if not isinstance(proposal, dict):
        _fail("proposal is not a JSON object")
    if "recommendation" in proposal:
        _fail("proposal: unknown field(s) ['recommendation'] (recommendation belongs to a posting)")
    top = {k: v for k, v in proposal.items() if k not in NOT_HASHED_TOP}
    p = _clean(top, "proposal")
    _exact_fields(p, TOP_FIELDS, "proposal")

    if not isinstance(p["schema_version"], int) or isinstance(p["schema_version"], bool) or p["schema_version"] != 1:
        _fail("schema_version must be the integer 1")
    for f in ("spec_version", "candidate_ref"):
        if not isinstance(p[f], str) or not p[f]:
            _fail(f"{f} must be a non-empty string")
    if not isinstance(p["spec_sha256"], str) or not SHA_RE.fullmatch(p["spec_sha256"]):
        _fail("spec_sha256 is not a lowercase sha256")
    if p["attention_budget"] != ATTENTION_BUDGET or isinstance(p["attention_budget"], bool):
        _fail(f"attention_budget must be the integer {ATTENTION_BUDGET}")

    ap = p["approvers"]
    if (not isinstance(ap, list) or not ap or len(set(ap)) != len(ap)
            or not all(isinstance(a, str) and a for a in ap)):
        _fail("approvers must be a non-empty list of distinct names")
    p["approvers"] = sorted(ap)

    if parse_time(p["created_at"]) >= parse_time(p["expires_at"]):
        _fail("expires_at must be later than created_at")

    snap = p["source_snapshot"]
    if not isinstance(snap, dict):
        _fail("source_snapshot is not an object")
    _exact_fields(snap, ("files", "liveness_started_at"), "source_snapshot")
    if not isinstance(snap["files"], dict) or not snap["files"]:
        _fail("source_snapshot.files must be a non-empty object")
    for name, sha in snap["files"].items():
        if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            _fail(f"source_snapshot.files[{name!r}] is not a lowercase sha256")

    posts = p["postings"]
    if not isinstance(posts, list) or not posts:
        _fail("postings must be a non-empty list")
    seen, positions = set(), set()
    for i, q in enumerate(posts):
        where = f"postings[{i}]"
        if not isinstance(q, dict):
            _fail(f"{where} is not an object")
        _exact_fields(q, POSTING_FIELDS, where)
        board, ats, pid = q["board"], q["ats"], q["id"]
        if board not in BOARD_ATS:
            _fail(f"{where}: board {board!r} is not one of {sorted(BOARD_ATS)}")
        if ats != BOARD_ATS[board]:
            _fail(f"{where}: ats {ats!r} does not match board {board!r}")
        if not isinstance(pid, str) or not ID_RE[ats].fullmatch(pid):
            _fail(f"{where}: id {pid!r} is not a {ats} id string")
        if (board, pid) in seen:
            _fail(f"{where}: duplicate posting ({board}, {pid})")
        seen.add((board, pid))
        if not isinstance(q["title"], str) or not collapse(q["title"]):
            _fail(f"{where}: title must be a non-empty string")
        q["title"] = collapse(q["title"])
        if not isinstance(q["url"], str) or not q["url"].startswith("https://"):
            _fail(f"{where}: url must be https")
        if q["action"] not in ALLOWED_ACTIONS:
            _fail(f"{where}: action {q['action']!r} is not allowed (only {sorted(ALLOWED_ACTIONS)})")
        if not isinstance(q["evidence"], dict):
            _fail(f"{where}: evidence is not an object")
        flags = q["flags"]
        if (not isinstance(flags, list) or len(set(flags)) != len(flags)
                or not all(f in ALLOWED_FLAGS for f in flags)):
            _fail(f"{where}: flags must be distinct values from {sorted(ALLOWED_FLAGS)}")
        q["flags"] = sorted(flags)
        qp = q["queue_position"]
        if not isinstance(qp, int) or isinstance(qp, bool) or qp < 1 or qp in positions:
            _fail(f"{where}: queue_position must be a distinct positive integer")
        positions.add(qp)
    p["postings"] = sorted(posts, key=lambda q: (q["board"], q["id"]))
    return p


def canonical_bytes(proposal: dict) -> bytes:
    return json.dumps(normalized(proposal), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(proposal: dict) -> str:
    return hashlib.sha256(PREFIX + canonical_bytes(proposal)).hexdigest()


def sha256_file(path) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()
