"""The five checks of the Tool Evidence Matrix (EVIDENCE.md). Pure functions,
no network: the only fresh data a check uses is what S1 fetched (PLAN.md R1).

A check never asks the claim's producer again. It looks at a source the
producer did not write: a later fetch (1), a different state file (2), or
the posting's own text re-read from the raw evidence (3, 4, 5).

Text used by checks 3-5 ("the posting's own text"): title and content,
normalized exactly as js3.filter.field_text does (so a quote the JS3 filter
or grounding layer accepts is accepted here), plus, for Lever (palantir),
`lever_extra` (Lever's `lists` + `additionalPlain`, normalized the same way).
JS3's filter deliberately reads only descriptionPlain (FILTER.md, JS3
FRICTIONAL entry 1); a CHECK of a claim about the posting should read the
whole posting, and Palantir states pay and work-authorization text in
`lists`/`additionalPlain`.
"""
import re

from js4 import deps

_filter = deps.js3("filter")
_grounding = deps.js3("grounding")
_rule4 = deps.js3("rule4")

OK_STATUSES = ("ok",)


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def segments(posting):
    """[(field, text)] in the order they are searched."""
    segs = [("title", _filter.field_text(posting, "title")), ("content", _filter.field_text(posting, "content"))]
    if posting.get("lever_extra"):
        segs.append(("lever_extra", _filter.field_text({"x": posting["lever_extra"]}, "x")))
    return segs


def _key(board, id_):
    return {"board": board, "id": id_}


# --- check 1: still live -------------------------------------------------

def check_live(remembered, fetch_by_board, run):
    """remembered: [(board, id)] that memory v lists as live.
    fetch_by_board: {board: {"status": JS2 board_status, "ids": set, "error": str}}
    from S1 of `run`, which is later in time than every remembered fact.

    JS2's removal rule, applied to memory instead of JS2's own state: in the
    previous view, absent from this fetch -> gone."""
    rows = []
    for board, id_ in remembered:
        f = fetch_by_board.get(board)
        row = {"check": "live", **_key(board, id_), "claim": "posting is live (memory v)", "checked_against_run": run}
        if f is None:
            row.update(result="cannot_verify", detail=f"board {board!r} not in run {run}")
        elif f["status"] not in OK_STATUSES:
            row.update(result="cannot_verify", detail=f"board status {f['status']!r} in run {run}: {f.get('error')}")
        elif id_ in f["ids"]:
            row.update(result="live", detail=f"id present in run {run}'s fetch")
        else:
            row.update(result="gone", detail=f"id absent from run {run}'s fetch ({len(f['ids'])} ids)")
        rows.append(row)
    return rows


# --- check 2: new --------------------------------------------------------

def check_new(board, id_, claimed_new, memory_seen):
    """claimed_new: what JS2's run report says (id in boards[b]["new"]).
    memory_seen: memory v's seen ids for this board, or None (no memory yet).
    JS2's repeat rule: identity is (board, id) exactly as the ATS sent it."""
    row = {"check": "new", **_key(board, id_), "claim": f"new={claimed_new} (JS2 run report)"}
    if memory_seen is None:
        row.update(result="baseline", memory_says_new=None,
                   detail="no memory for this board yet: baseline, nothing is new (JS2 baseline rule)")
        return row
    mem_new = id_ not in memory_seen
    row.update(memory_says_new=mem_new, result="supported" if mem_new == claimed_new else "contradicted",
               detail=f"memory v says new={mem_new}")
    return row


# --- check 3: location / remote ------------------------------------------

def check_location(posting, claimed):
    """JS3 grounding standard: the claimed location string, whitespace-
    collapsed, is an exact case-sensitive substring of the posting's text.
    js3.grounding.label_claim is used for title/content; lever_extra is
    searched with the same normalization."""
    row = {"check": "location", **_key(posting["board"], posting["id"]), "claim": claimed,
           "result": "insufficient", "field": None, "quote_found": None}
    q = _norm(claimed)
    if not q:
        return row
    g = _grounding.label_claim(posting, {"claim": "location", "quote": claimed})
    if g["label"] == "supported":
        row.update(result="supported", field=g["field"], quote_found=q)
        return row
    for field, text in segments(posting)[2:]:
        if q in text:
            row.update(result="supported", field=field, quote_found=q)
    return row


# --- check 4: work authorization / sponsorship ----------------------------

# Narrow on purpose: bare "sponsor" matches "customer sponsors" and
# "executive sponsorship" in real gitlab/stripe postings (run 20261130T091131Z).
AUTH_PATTERNS = [
    re.compile(r"\bvisas?\b", re.I),
    re.compile(r"\b(?:visa|immigration|employment|work)\s+sponsorship\b", re.I),
    re.compile(r"\bsponsor(?:ship|s|ed|ing)?\b(?:\W+\w+){0,6}?\W+(?:visas?|immigration|work\s+permits?|H-?1B)\b", re.I),
    re.compile(r"\bwork(?:ing)?\s+authori[sz]ation\b", re.I),
    re.compile(r"\bauthori[sz]ed\s+to\s+work\b", re.I),
    re.compile(r"\bright\s+to\s+work\b", re.I),
    re.compile(r"\beligib(?:le|ility)\s+to\s+work\b", re.I),
    re.compile(r"\bH-?1B\b", re.I),
    re.compile(r"\bwork\s+permits?\b", re.I),
]


def _auth_hits(posting):
    hits, seen = [], set()
    for field, text in segments(posting):
        for rx in AUTH_PATTERNS:
            for m in rx.finditer(text):
                sent = _rule4._sentence(text, m.start(), m.end())
                if (field, sent) in seen:
                    continue
                seen.add((field, sent))
                assert sent in text
                hits.append({"field": field, "matched": m.group(0), "sentence": sent})
    return hits


def locate_work_authorization(posting):
    """Mechanical half of check 4: WHERE the posting talks about work
    authorization, as exact substrings. WHAT it says (sponsors / does not /
    requires existing authorization) needs reading; that half is
    js4/authz_judge.py, blocked on an API key overnight."""
    hits = _auth_hits(posting)
    return {"check": "work_authorization", **_key(posting["board"], posting["id"]),
            "claim": "what the posting says about work authorization",
            "result": "mentioned" if hits else "not_mentioned", "hits": hits,
            "interpretation": ("blocked-on-key: js4/authz_judge.py" if hits else
                               "none needed: no authorization text located (keyword list limits apply)")}


def check_absence_claim(posting, claim="the posting does not mention visa sponsorship"):
    """A claim of ABSENCE is mechanically checkable: if authorization text is
    located, the posting does mention it and the claim is contradicted.
    'consistent' only means none of AUTH_PATTERNS matched - not proof."""
    hits = _auth_hits(posting)
    return {"check": "work_authorization_absence", **_key(posting["board"], posting["id"]), "claim": claim,
            "result": "contradicted" if hits else "consistent", "hits": hits}


# --- check 5: pay --------------------------------------------------------

_MONEY = re.compile(
    r"(?<![\w,.])(?P<cur>[$€£¥]\s?)?(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s?(?P<suf>[KkMB])(?![A-Za-z]))?")
_MULT = {"k": 1_000, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}


def pay_values(text):
    """Money-like numbers in order of appearance, deduplicated: a number with
    a currency symbol (optionally K/M/B), or a comma-grouped number. Bare
    numbers without either (years, '5+ years', ids) are ignored."""
    out = []
    for m in _MONEY.finditer(text):
        if not (m["cur"] or "," in m["num"]):
            continue
        if m["suf"] and not m["cur"]:
            continue
        v = float(m["num"].replace(",", "")) * _MULT.get(m["suf"] or "", 1)
        v = int(v) if v == int(v) else v
        if v not in out:
            out.append(v)
    return out


def posting_pay_values(posting):
    vals = []
    for _, text in segments(posting):
        vals += [v for v in pay_values(text) if v not in vals]
    return vals


def check_pay(posting, summary):
    """Every number in the pay summary must equal a number the posting itself
    states. Compared by value, so "$42K" == "$42,000"; "$42,001" != "$42,000"."""
    claimed = pay_values(summary)
    stated = posting_pay_values(posting)
    row = {"check": "pay", **_key(posting["board"], posting["id"]), "claim": summary,
           "claim_values": claimed, "posting_values": stated}
    if not claimed:
        row.update(result="no_pay_claim", unmatched_claim_values=[])
    elif not stated:
        row.update(result="insufficient", unmatched_claim_values=claimed,
                   detail="the posting states no money amount to check against")
    else:
        unmatched = [v for v in claimed if v not in stated]
        row.update(result="mismatch" if unmatched else "supported", unmatched_claim_values=unmatched)
    return row
