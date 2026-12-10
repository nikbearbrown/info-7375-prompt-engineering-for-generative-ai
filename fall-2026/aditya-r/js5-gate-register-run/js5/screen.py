"""The screen, rules S1 (APPROVAL.md section 12): INCLUDE, SKIP or DEFER for each posting, with reasons,
flags and the displayed claims. Posting text is data. Nothing in it is ever obeyed.

The frozen JS3 filter v1.1 runs first (unchanged, js3/filter.py). Liveness, location, authorization and
level then run on every posting, so every reason is recorded.
"""
import html as _html
import re
from html.parser import HTMLParser

from js3.filter import load_filter, score_posting
from js3.text import readable

SKIP_REASONS = ("DEAD", "NOT_OBSERVED", "FILTER_REJECT", "LOCATION", "AUTH_EXPLICIT", "LEVEL_EXCLUDED", "GRAD_WINDOW")
DEFER_REASONS = ("FILTER_CANNOT_TELL", "LOCATION_CONFLICT", "LOCATION_UNCLEAR", "GRAD_WINDOW_CONFLICT")
FLAGS = ("YEARS_ABOVE_PRIYA", "AUTH_NONE_FOUND", "AUTH_MENTION")

_FOLD = dict.fromkeys(map(ord, "‐‑‒–—―−"), "-")
_FOLD[0x00A0] = " "


def fold(s):
    """Unicode hyphens to '-', NBSP to space, lower case (FRICTIONAL entry 7: Databricks writes 'on‑site')."""
    return (s or "").translate(_FOLD).lower()


_ABBREV_END = re.compile(r"(?:\b[A-Za-z]\.){1,3}$|\b(?:e\.g|i\.e|etc|Inc|Sr|Jr|vs|approx|No|St)\.$")


def sentences(text):
    """Verbatim sentences of the readable text. Unlike js3.text.segments, it does not split after 'U.S.' or
    'D.C.', so 'U.S. citizenship ... are required' stays one sentence."""
    out = []
    for line in (text or "").split("\n"):
        start = 0
        for m in re.finditer(r"[.!?;]\s+", line):
            head = line[start:m.start() + 1]
            if _ABBREV_END.search(head):
                continue
            if head.strip():
                out.append(head.strip())
            start = m.end()
        tail = line[start:].strip()
        if tail:
            out.append(tail)
    return out


# ------------------------------------------------------------------ location

US_STATES = ("alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho "
             "illinois indiana iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota "
             "mississippi missouri montana nebraska nevada ohio oklahoma oregon pennsylvania tennessee texas utah "
             "vermont virginia washington wisconsin wyoming").split() + [
    "new hampshire", "new jersey", "new mexico", "new york", "north carolina", "north dakota", "rhode island",
    "south carolina", "south dakota", "west virginia", "district of columbia", "washington, d.c.", "united states",
    "usa", "u.s."]
US_ABBR = re.compile(r",\s*(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")

BOSTON = re.compile(r"\bboston\b|\bmassachusetts\b|,\s*ma\b")
US_REMOTE_TEXT = re.compile(r"\bremote(?:ly)?\s+(?:with)?in\s+the\s+(?:united states|u\.s\.a?\.?|us|usa)\b")
US_REMOTE_LOC = re.compile(r"\bremote\s*-\s*(?:united states|us|usa)\b|\bus[- ]remote\b|\bremote,?\s*(?:us|usa|united states)\b")
NON_US_REMOTE_LOC = re.compile(r"\bremote\s*-\s*(?!united states\b|us\b|usa\b)[a-z]")
GENERIC_REMOTE = re.compile(r"\b(?:fully|100%)\s+remote\b|\bcan be remote\b|\bopen to remote\b|"
                            r"\b(?:role|position|job) is (?:fully )?remote\b|\bremote[- ](?:first|friendly)\b|#li-remote\b")
ONSITE = [re.compile(p) for p in (
    r"#li-(?:onsite|hybrid)\b", r"\bhybrid (?:office|work|role|position|schedule|model|expectation|arrangement)\b",
    r"\bon-?site\b", r"\bin-office\b", r"\bdays a week in (?:the|our) office\b", r"\bwithin \d+ miles\b",
    r"\bbased in [^;]{0,80}\bmetropolitan area\b", r"\bhub cities\b", r"\bin (?:our|the) [a-z ,.]{0,40}office (?:five|four|three|two|\d) days\b")]


def _us_location(parts):
    if not parts:
        return "unknown"
    flags = []
    for p in parts:
        f = fold(p)
        flags.append(any(re.search(r"\b" + re.escape(s) + r"(?![a-z])", f) for s in US_STATES) or bool(US_ABBR.search(p)))
    return "us" if all(flags) else "non_us" if not any(flags) else "mixed"


def _loc_parts(p):
    raw = [p["location"]] + list(p.get("secondary") or [])
    parts = [x.strip() for r in raw for x in re.split(r";|•|/|\|", r or "") if x.strip()]
    return parts


def check_location(p, sents):
    loc_all = " ; ".join([p["location"]] + list(p.get("secondary") or []))
    floc = fold(loc_all)
    ev, on_ev = [], []
    boston = bool(BOSTON.search(floc))
    us_remote = bool(US_REMOTE_LOC.search(floc))
    if us_remote:
        ev.append({"kind": "field", "field": "location", "value": loc_all})
    generic = fold(p["location"]).strip() == "remote" or (p.get("workplaceType") == "Remote")
    if generic:
        ev.append({"kind": "field", "field": "location" if p.get("workplaceType") != "Remote" else "workplaceType",
                   "value": p["location"] if p.get("workplaceType") != "Remote" else "Remote"})
    flag = p.get("isRemote") is True
    if flag:
        ev.append({"kind": "field", "field": "isRemote", "value": True})
    non_us_remote = bool(NON_US_REMOTE_LOC.search(floc))
    for s in sents:
        fs = fold(s)
        if US_REMOTE_TEXT.search(fs):
            us_remote = True
            ev.append({"kind": "quote", "text": s})
        elif GENERIC_REMOTE.search(fs):
            generic = True
            ev.append({"kind": "quote", "text": s})
        if any(rx.search(fs) for rx in ONSITE):
            on_ev.append({"kind": "quote", "text": s})
    wt = p.get("workplaceType")
    if wt in ("Hybrid", "OnSite", "Onsite"):
        on_ev.insert(0, {"kind": "field", "field": "workplaceType", "value": wt})
    us = _us_location(_loc_parts(p)) if p.get("country") is None else (
        "us" if p["country"] in ("United States", "US", "USA") else "non_us")
    remote_any = us_remote or generic or flag
    if boston:
        value, reason = "Boston/Massachusetts (location field)", None
        ev = [{"kind": "field", "field": "location", "value": loc_all}] + ev
    elif non_us_remote and not us_remote:
        value, reason = "remote only outside the US", "LOCATION"
        ev = [{"kind": "field", "field": "location", "value": loc_all}]
    elif remote_any and on_ev:
        value, reason = "conflicting", "LOCATION_CONFLICT"
    elif us_remote:
        value, reason = "remote in the US (stated)", None
    elif generic and us == "us":
        value, reason = "remote in the US (stated)", None
        ev.append({"kind": "field", "field": "location", "value": loc_all})
    elif generic or flag:
        value, reason = "remote, country not stated", "LOCATION_UNCLEAR"
    else:
        value, reason = "not Boston; no remote option found", "LOCATION"
        ev = [{"kind": "field", "field": "location", "value": loc_all}]
    return reason, {"field": "workplace", "value": value, "evidence": ev + on_ev}


# ------------------------------------------------------------------ authorization

EEO = re.compile(r"regardless of|without regard to|equal (?:employment )?opportunit|protected (?:veteran|characteristic|class)|"
                 r"affirmative action")
AUTH_EXPLICIT = [re.compile(p) for p in (
    r"\bwithout (?:employer |visa |immigration )?sponsorship\b",
    r"\b(?:unable|not able|cannot|can ?not|will not|won't|do not|does not|don't|doesn't) (?:to )?(?:provide |offer )?"
    r"(?:visa |immigration |employment )?sponsor",
    r"\bno (?:visa |immigration |employment )?sponsorship\b",
    r"\bsponsorship (?:is|will) not (?:be )?(?:available|provided|offered)\b",
    r"\b(?:u\.s\.|us|united states) citizenship(?: and [^;]{0,100}?)? (?:is |are )?required\b",
    r"\bmust (?:be|hold) (?:a )?(?:u\.s\.|us|united states) citizen",
    r"\brequire[sd]?:?[^;]{0,30}\b(?:u\.s\.|us|united states) citizenship\b",
    r"\b(?:active|current) (?:secret|top secret|ts/sci)[^;]{0,40}clearance[^;]{0,20}\b(?:is |are )?required\b",
    r"\brequired:?[^;]{0,40}\b(?:secret|top secret|ts/sci)\b[^;]{0,40}clearance",
    r"\bclearance (?:is |are )?required\b",
)]
AUTH_BROAD = re.compile(r"sponsor|visa\b|immigra|authori[sz]ation to work|citizen|green card|work permit|right to work|"
                        r"clearance|\bh-?1b\b|\bopt\b|\bcpt\b|permanent resident")


def check_authorization(sents, supplement):
    wa = supplement["work_authorization"]
    explicit, mention = [], []
    for s in sents:
        fs = fold(s)
        if EEO.search(fs):
            continue
        if any(rx.search(fs) for rx in AUTH_EXPLICIT):
            explicit.append(s)
        elif AUTH_BROAD.search(fs):
            mention.append(s)
    needs = wa["needs_employer_sponsorship_now_or_future"] or not wa["us_citizen"]
    if explicit and needs:
        return "AUTH_EXPLICIT", None, {"field": "authorization", "value": "explicit requirement Priya does not meet (supplement)",
                                       "evidence": [{"kind": "quote", "text": s} for s in explicit]}
    if mention:
        return None, "AUTH_MENTION", {"field": "authorization",
                                      "value": "authorization words found; none read as a requirement by this screen",
                                      "evidence": [{"kind": "quote", "text": s} for s in mention]}
    return None, "AUTH_NONE_FOUND", {"field": "authorization", "value": "no statement found by this screen", "evidence": []}


# ------------------------------------------------------------------ level

LEVEL_EXCL = [re.compile(p) for p in (
    r"\bnot (?:intended|open|suitable|meant|designed) for [^;]{0,80}?\b(?:entry-level|entry level|early-career|early career)\b",
    r"\b(?:entry-level|entry level|early career) (?:candidates|applicants) (?:will not|won't|are not) (?:be )?considered\b")]
_T = (r"(?:(?:spring|summer|fall|autumn|winter|january|february|march|april|may|june|july|august|september|october|"
      r"november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\.?\s+)?20\d\d")
GRAD_IN = re.compile(r"graduat\w*\s+(?:in|during)\s+(" + _T + r")(?:\s+(?:or|and|through|to|-)\s+(" + _T + r"))?")
GRAD_BETWEEN = re.compile(r"graduat\w*\s+between\s+(" + _T + r")\s+and\s+(" + _T + r")")
GRAD_BY = re.compile(r"graduat\w*\s+(?:by|before|no later than)\s+(" + _T + r")")
_MONTH = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11,
          "dec": 12, "spring": 3, "summer": 6, "fall": 9, "autumn": 9, "winter": 12}
YEARS = re.compile(r"\b(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b")


def _ym(t):
    t = t.strip().rstrip(".")
    year = int(t[-4:])
    word = t[:-4].strip().rstrip(".")
    return (year, _MONTH.get(word[:3] if word[:3] in _MONTH and word not in _MONTH else word, 1) if word else 1)


def check_level(sents, persona_grad):
    excl, grad_ex, grad_in, years = [], [], [], []
    for s in sents:
        fs = fold(s)
        if any(rx.search(fs) for rx in LEVEL_EXCL):
            excl.append(s)
        for m in GRAD_IN.finditer(fs):
            (grad_ex if _ym(m.group(1)) > persona_grad else grad_in).append(s)
        for m in GRAD_BETWEEN.finditer(fs):
            (grad_ex if _ym(m.group(1)) > persona_grad else grad_in).append(s)
        for m in GRAD_BY.finditer(fs):
            (grad_in if _ym(m.group(1)) >= persona_grad else grad_ex).append(s)
        if "experience" in fs and not re.search(r"\b(?:less than|under|fewer than|up to)\s+\d", fs):
            ns = [int(m.group(1)) for m in YEARS.finditer(fs)]
            if ns and min(ns) >= 1:
                years.append(s)
    reasons, flags, ev = [], [], []
    if excl:
        reasons.append("LEVEL_EXCLUDED")
    if grad_ex and grad_in:
        reasons.append("GRAD_WINDOW_CONFLICT")
    elif grad_ex:
        reasons.append("GRAD_WINDOW")
    if years:
        flags.append("YEARS_ABOVE_PRIYA")
    for s in excl + grad_ex + grad_in + years:
        q = {"kind": "quote", "text": s}
        if q not in ev:
            ev.append(q)
    if excl:
        value = "excludes entry-level / early-career applicants"
    elif grad_ex and grad_in:
        value = "two graduation wordings; one includes a 2025-12 graduate"
    elif grad_ex:
        value = "graduation window starts after Priya graduated (2025-12)"
    elif years:
        value = "states more experience than Priya has (0 full-time years; 8-month co-op)"
    else:
        value = "no exclusion or experience requirement found by this screen"
    return reasons, flags, {"field": "level", "value": value, "evidence": ev}


MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*[kK]?\s*(?:-|to)\s*\$?\s?\d")


def check_pay(sents):
    hits = [s for s in sents if MONEY.search(fold(s))]
    if not hits:
        return {"field": "pay", "value": "no pay range found by this screen", "evidence": []}
    return {"field": "pay", "value": "pay range stated (verbatim below)", "evidence": [{"kind": "quote", "text": hits[0]}]}


# ------------------------------------------------------------------ verbatim quotes (rules S1.1, X1)

class _Exact(HTMLParser):
    """Renders the description WITHOUT inserting spaces between inline elements (JS3's readable() joins parts with
    spaces, which made '$153,000 — $296,000' out of '<span>$153,000</span><span>&mdash;</span>...'; review RF3)."""
    BLOCK = {"p", "br", "li", "ul", "ol", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def exact_text(raw):
    p = _Exact()
    p.feed(_html.unescape(raw or ""))
    p.close()
    lines = (" ".join(l.split()) for l in "".join(p.parts).split("\n"))
    return "\n".join(l for l in lines if l)


def verbatim(quote, exact):
    """The span of the source rendering whose non-space characters equal the quote's; None if there is none."""
    idx = [i for i, c in enumerate(exact) if not c.isspace()]
    compact = "".join(exact[i] for i in idx)
    target = re.sub(r"\s+", "", quote)
    k = compact.find(target) if target else -1
    if k < 0:
        return None
    return exact[idx[k]: idx[k + len(target) - 1] + 1]


def make_quotes_verbatim(claims, raw):
    """S1.1: every quote shown as evidence reproduces the source text. A quote that cannot be mapped is labeled."""
    ex = exact_text(raw)
    for c in claims:
        for e in c.get("evidence", []):
            if e.get("kind") == "quote":
                v = verbatim(e["text"], ex)
                if v is None:
                    e["not_verbatim"] = True
                else:
                    e["text"] = v


# ------------------------------------------------------------------ one posting

def disposition(reasons):
    if any(r in SKIP_REASONS for r in reasons):
        return "SKIP"
    if any(r in DEFER_REASONS for r in reasons):
        return "DEFER"
    return "INCLUDE"


def _pointer(p, field):
    i = p["index"]
    if p["provider"] == "ashby":
        return {"title": f"/jobs/{i}/title", "location": f"/jobs/{i}/location", "text": f"/jobs/{i}/descriptionHtml"}[field]
    return {"title": f"/jobs/{i}/title", "location": f"/jobs/{i}/location/name", "text": f"/jobs/{i}/content"}[field]


def screen_posting(p, ctx, workplace_reader=None):
    cfg = ctx["filter_cfg"]
    s = score_posting({"key": p["key"], "board": p["board"], "title": p["title"], "text": p["text"]}, cfg)
    sents = sentences(readable(p["text"]))
    reasons, flags = [], []
    if s["verdict"] == "reject":
        reasons.append("FILTER_REJECT")
    elif s["verdict"] == "cannot_tell":
        reasons.append("FILTER_CANNOT_TELL")
    if workplace_reader is None:
        r_loc, wp = check_location(p, sents)
    else:
        r_loc, wp = workplace_reader(p, sents)       # the planted defect (js5/planted.py), never the default
    if r_loc:
        reasons.append(r_loc)
    r_auth, f_auth, auth = check_authorization(sents, ctx["supplement"])
    if r_auth:
        reasons.append(r_auth)
    if f_auth:
        flags.append(f_auth)
    r_lvl, f_lvl, lvl = check_level(sents, ctx["persona_grad"])
    reasons += r_lvl
    flags += f_lvl
    claims = [
        {"field": "title", "value": p["title"], "evidence": [{"kind": "pointer", "pointer": _pointer(p, "title")}]},
        {"field": "location", "value": p["location"], "evidence": [{"kind": "pointer", "pointer": _pointer(p, "location")}]},
        wp, auth, lvl, check_pay(sents),
        {"field": "observation", "value": f"observed present in {p['file']} at {p['observed_utc']} (not a claim that it is open now)",
         "evidence": [{"kind": "pointer", "pointer": f"/jobs/{p['index']}/id"}]},
    ]
    if ctx.get("rules") == "S1.1":
        make_quotes_verbatim(claims, p["text"])
    return {
        "key": p["key"], "title": p["title"], "board": f"{p['provider']}:{p['board']}", "location": p["location"],
        "url": p["url"], "planted": p["planted"],
        "source": {"file": p["file"], "body_sha256": p["body_sha256"], "pointer": f"/jobs/{p['index']}",
                   "observed_utc": p["observed_utc"]},
        "filter": {"verdict": s["verdict"], "score": s.get("score"), "arithmetic": s.get("arithmetic") or s.get("reason")},
        "disposition": disposition(reasons), "reasons": reasons, "flags": flags, "claims": claims,
    }


def screen_absent(key, ctx):
    """A key we expected (carried forward from JS3, or in the eval set) that is not in any scoped capture."""
    provider, board, _ = key.split(":", 2)
    pj = ctx["per_job"].get(key)
    info = next((b for b in ctx["boards"] if b["provider"] == provider and b["board"] == board), None)
    if pj and pj["status"] == 404:
        reason, value = "DEAD", f"not in the scoped capture; its endpoint returned 404 at {pj['observed_utc']} ({pj['file']})"
    elif info and info["completeness"] == "verified":
        reason, value = "DEAD", f"absent from the verified-complete board {info['file']} observed {info['observed_utc']}"
    elif info:
        reason, value = "NOT_OBSERVED", f"not observed in {info['file']} ({info['observed_utc']}); that board's completeness is unverifiable"
    else:
        reason, value = "NOT_OBSERVED", "its board is not in scope"
    ev = []
    if info:
        ev.append({"kind": "board", "file": info["file"], "completeness": info["completeness"], "jobs": info["jobs"]})
    if pj:
        ev.append({"kind": "per_job", "file": pj["file"], "status": pj["status"], "observed_utc": pj["observed_utc"]})
    return {"key": key, "title": None, "board": f"{provider}:{board}", "location": None, "url": None, "planted": False,
            "source": None, "filter": {"verdict": "not evaluated", "score": None, "arithmetic": "no record in scope"},
            "disposition": "SKIP", "reasons": [reason], "flags": [],
            "claims": [{"field": "observation", "value": value, "evidence": ev}]}


def make_ctx(data):
    grad = data["supplement"]["experience"]["graduated"]
    return {"rules": data["scope"]["rules_version"], "filter_cfg": load_filter("v1.1"), "supplement": data["supplement"], "per_job": data["per_job"],
            "boards": data["boards"], "persona_grad": (int(grad[:4]), int(grad[5:7]))}


def screen_all(data, workplace_reader=None, keys_expected=()):
    ctx = make_ctx(data)
    by_key = {p["key"]: p for p in data["postings"]}
    results = [screen_posting(p, ctx, workplace_reader) for p in data["postings"]]
    for k in keys_expected:
        if k not in by_key:
            results.append(screen_absent(k, ctx))
    return results
