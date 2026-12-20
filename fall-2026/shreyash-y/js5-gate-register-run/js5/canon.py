"""Canonical bytes, the fingerprint, and the identity of one posting (APPROVAL.md sections 2 and 3).

Claude Code's design. The fingerprint is SHA-256 over the whole object as JSON with sorted keys, no
spaces and ASCII escapes: key order never counts and every field does. A posting's identity is what
Shreyash could read: the title, location and other locations, departments, the ad text and the pay
sentence, read the way JS4's independent checks read them (js4/sourcetext.py). The board's own
updated_at is left out on purpose, so a board that only re-saves a posting does not change it."""
import datetime as dt
import hashlib
import json

from js4 import checks, sourcetext

UTC = dt.timezone.utc


def require_aware(t):
    """Every time the gate uses is passed in and must say its zone; a naive time is refused."""
    if not isinstance(t, dt.datetime) or t.tzinfo is None or t.utcoffset() is None:
        raise ValueError(f"a time with a zone is required, got {t!r}")
    return t.astimezone(UTC)


def iso(t):
    return require_aware(t).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s):
    if not isinstance(s, str):
        raise ValueError(f"not a time: {s!r}")
    return require_aware(dt.datetime.fromisoformat(s.replace("Z", "+00:00")))


def canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def sha256_hex(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def fingerprint(obj):
    return sha256_hex(canonical_bytes(obj))


def pay_sentence(text):
    """The first sentence that pairs a dollar amount with a pay word, as JS4's pay check reads it."""
    for s in checks.sentences(text):
        if checks.MONEY_RE.search(s) and checks.PAY_WORDS_RE.search(s):
            return sourcetext.norm(s[:240])
    return None


def departments(ats, job):
    if ats == "greenhouse":
        return sorted(d.get("name") for d in job.get("departments") or [] if isinstance(d, dict) and d.get("name"))
    if ats == "lever":
        c = job.get("categories") or {}
        return sorted(x for x in (c.get("team"), c.get("department")) if x)
    if ats == "ashby":
        return sorted(x for x in (job.get("department"), job.get("team")) if x)
    return []


def identity(ats, job):
    f = sourcetext.fields(ats, job)
    text = sourcetext.norm(sourcetext.text(ats, job))
    return {"title": sourcetext.norm(f["title"] or ""),
            "location": sourcetext.norm(f["location"] or ""),
            "other_locations": sorted(sourcetext.norm(x) for x in f["other_locations"] if x),
            "departments": departments(ats, job),
            "text_sha256": sha256_hex(text),
            "pay": pay_sentence(text)}


def posting_sha256(ats, job):
    return fingerprint(identity(ats, job))
