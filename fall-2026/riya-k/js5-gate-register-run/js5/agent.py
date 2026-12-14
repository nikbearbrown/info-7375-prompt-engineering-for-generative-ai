"""The agent's per-posting answer: keep, skip, defer, or escalate. Pure functions, no network, no writes.

Order (APPROVAL.md §4-§5):
  1. not live on re-check            -> skip   (R0)
  2. JS3 filter v1.1 rejects          -> skip   (its gate/score reason)
     JS3 filter v1.1 cannot tell      -> defer  (A1/A2/A3: the posting does not say enough)
  3. work-authorization text says both "sponsorship available" and "no sponsorship" -> escalate (OGS)
     says no sponsorship              -> skip
  4. otherwise                        -> keep
The sponsorship phrases are JS4's (EVIDENCE.md v1.2 rules in js4/claims.py), reused unchanged.
"""

import hashlib
import json
import re

from . import paths
from js3 import evidence, filter as F  # noqa: E402  (paths puts js3/js4 on sys.path)
from js3.text import plain_text  # noqa: E402
from js4 import claims as C  # noqa: E402

NO_RULES = dict(C.SPONSOR_RULES)["says_no_sponsorship"]
YES_RULES = dict(C.SPONSOR_RULES)["says_sponsorship"]


def load_filter():
    return F.load_filter(paths.FILTER_FILE)


def filter_sha256():
    return hashlib.sha256(paths.FILTER_FILE.read_bytes()).hexdigest()


def content_sha256(posting):
    """The posting's content identity: canonical JSON of the whole parsed posting (every field, sorted keys)."""
    return hashlib.sha256(json.dumps(posting, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def authorization(text):
    """('contradictory' | 'no_sponsorship' | 'sponsorship' | 'requires_authorization' | 'mentions' | 'silent', quotes)."""
    no = [m for p in NO_RULES for m in [re.search(p, text, re.I)] if m]
    yes = [m for p in YES_RULES for m in [re.search(p, text, re.I)] if m]
    if no and yes:
        return "contradictory", [C.quote(text, no[0].span()), C.quote(text, yes[0].span())]
    if no:
        return "no_sponsorship", [C.quote(text, no[0].span())]
    label, q = C.sponsorship(text)
    return label, [q] if q else []


def evaluate(posting, live_status, flt):
    """One answer record. `live_status` is the re-check result: 'listed' means the posting is still on its board."""
    rec = {"board": posting.get("board"), "id": posting.get("id"), "title": posting.get("title"),
           "location": (posting.get("location") or {}).get("name", ""), "url": posting.get("absolute_url", ""),
           "content_sha256": content_sha256(posting), "live": live_status, "score": None, "filter": None,
           "auth": None, "auth_quotes": [], "outcome": None, "reason": None}
    if live_status != "listed":
        rec.update(outcome="skip", reason=f"R0 not live on re-check: {live_status}")
        return rec
    f = F.apply(posting, flt, evidence.claims)
    rec.update(score=f["score"], filter={k: f[k] for k in ("decision", "gates_failed", "abstain", "parts")})
    if f["decision"] == "rejected":
        rec.update(outcome="skip", reason="; ".join(f["gates_failed"]) or f"score {f['score']} < {flt['threshold']}")
        return rec
    if f["decision"] == "cannot_tell":
        rec.update(outcome="defer", reason=f["abstain"])
        return rec
    auth, quotes = authorization(plain_text(posting.get("content", "")))
    rec.update(auth=auth, auth_quotes=quotes)
    if auth == "contradictory":
        rec.update(outcome="escalate", reason="authorization text contradicts itself: route to OGS")
    elif auth == "no_sponsorship":
        rec.update(outcome="skip", reason="says no sponsorship")
    else:
        rec.update(outcome="keep", reason=f"filter kept (score {f['score']}); authorization: {auth}")
    return rec
