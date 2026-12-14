"""Per-posting rules (APPROVAL.md §5): skip, defer, escalate or keep. Pure: no network, no clock, no files.

Order is fixed; the first rule that fires decides:
  1 dead -> skip   2 JS4 filter v0.2 -> skip   3 topic-only without Engineer/Scientist -> skip
  4 non-engineering title prefix -> skip   5 sponsorship: does-not-sponsor -> skip, mixed/sponsors -> defer
  6 work-authorization wording -> escalate (OGS)   7 remote conflict (location rests on a remote piece) -> defer
  8 keep
"""
from __future__ import annotations

import re

from jsa3 import filter as js3filter

from .readings import remote_structured, sponsorship, work_authorization

OUTCOMES = ("skip", "defer", "escalate", "keep")


def _word(title: str, words: list[str]) -> str | None:
    for w in words:
        if re.search(r"(?<![^\W_])" + re.escape(w) + r"(?![^\W_])", title, re.I):
            return w
    return None


def _prefix(title: str, prefixes: list[str]) -> str | None:
    t = title.strip().casefold()
    for p in prefixes:
        pc = p.casefold()
        if t == pc or (t.startswith(pc) and not t[len(pc)].isalnum()):
            return p
    return None


def _remote_piece(piece: str | None, loc_cfg: dict) -> bool:
    if not piece:
        return False
    exact = [loc_cfg["home"], *loc_cfg["relocate"]]
    return not any(piece.casefold() == e.casefold() for e in exact)


def decide(posting: dict, raw_job: dict, ats: str, status: str, cfg: dict) -> dict:
    """posting: {board,id,title,location,url,updated,text}; status: live | dead | planted. In replay mode the builder passes "live" for every cached posting:
    it cannot know better, which is the weakness F1 predicts.
    cfg: {filter, claim_rules, skip_rules}. Returns the JS3 filter record plus outcome, rule, reason, readings."""
    rec = js3filter.evaluate(posting, cfg["filter"])
    sr = cfg["skip_rules"]
    title = rec["title"]
    out = {"outcome": None, "rule": None, "why": None, "filter": {k: rec[k] for k in
           ("verdict", "reason", "role_match", "exclude_match", "location_status", "location_piece", "score")},
           "sponsorship": None, "sponsorship_spans": [], "work_authorization": [], "remote_structured": None}

    def done(outcome, rule, why):
        out.update(outcome=outcome, rule=rule, why=why)
        return out

    if status == "dead":
        return done("skip", "1-dead", "posting is gone (404 or missing from the fresh board list)")
    if rec["verdict"] != "keep":
        return done("skip", "2-filter", f"filter {rec['filter_version']} {rec['verdict']}: {rec['reason']}")
    if not rec["role_match"]:
        w = _word(title, sr["topic_only_title_words"])
        if not w:
            return done("skip", "3-topic-only", f"kept on topic words only ({rec['score']}) and the title has no Engineer/Scientist")
    p = _prefix(title, sr["non_engineering_title_prefixes"])
    if p:
        return done("skip", "4-not-engineering", f"title starts with {p!r}")
    w4 = _word(title, sr.get("non_engineering_title_words", []))      # APPROVAL §12 change 4 (2026-12-14)
    if w4:
        return done("skip", "4-not-engineering", f"title contains {w4!r}")
    sp = sponsorship(posting.get("text"), cfg["claim_rules"])
    out["sponsorship"] = sp["value"]
    out["sponsorship_spans"] = sorted({m["span"] for m in sp["matches"]})
    if sp["value"] == "does-not-sponsor":
        return done("skip", "5-no-sponsorship", "text says the role does not sponsor: " + "; ".join(out["sponsorship_spans"]))
    if sp["value"] == "mixed":
        return done("defer", "5-sponsorship-mixed", "text says both does-not-sponsor and something else; a person reads it")
    if sp["value"] == "sponsors":
        return done("defer", "5-sponsorship-unverified", "unqualified positive sponsorship claim; the text alone cannot verify it for an F-1 OPT holder")
    wa = work_authorization(posting.get("text"), sr["work_authorization_patterns"])
    out["work_authorization"] = wa
    if wa:
        return done("escalate", "6-work-authorization", "work-authorization wording -> OGS: " + "; ".join(sorted({w["pattern"] for w in wa})))
    rs = remote_structured(ats, raw_job)
    out["remote_structured"] = rs
    if _remote_piece(rec["location_piece"], cfg["filter"]["location"]) and rs in ("onsite", "conflicting"):
        return done("defer", "7-remote-conflict", f"location passes only on {rec['location_piece']!r} but the structured field says {rs}")
    return done("keep", "8-keep", rec["reason"])
