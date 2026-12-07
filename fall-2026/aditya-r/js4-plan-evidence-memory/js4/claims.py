"""Claims about one posting, each with the field or verbatim span it rests on (PLAN §8, producer side).

Text is rendered with the inherited JS1 rule (inherited/rules.py html_to_text). The independent verifier
(js4/verify.py) renders the same raw field with its own code and must find every quote there.
"""
import html
import re

from inherited.rules import html_to_text

WORK_RE = re.compile(r"#LI-(?:Remote|Hybrid|Onsite)\b|\bremote\b|\bhybrid\b|\bon-?site\b|\bin[- ]office\b", re.I)
AUTH_RE = re.compile(
    r"\b(?:visas?|immigration|work authori[sz]ation|authori[sz]ed to work|employment authori[sz]ation|"
    r"h-?1b|green card|right to work|eligible to work|work permit|"
    r"sponsor(?:ship|s|ed|ing)?\b(?=[^.]{0,40}\b(?:visas?|immigration|work|employment|h-?1b)))", re.I)
AUTH_FALSE_FRIENDS = re.compile(r"executive sponsor|c-suite-sponsored|sponsored (?:by|from)|co-sponsor", re.I)
NUM = r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*([kK])?"
MONEY_RE = re.compile(r"\$\s?" + NUM + r"\s*(?:-|–|—|to)\s*\$?\s?" + NUM + r"(?:\s*(USD|CAD|EUR|GBP))?")
NONE_AUTH = "no statement found by this scan"
NONE_PAY = "no pay range found by this scan"


def raw_html(provider, job):
    """Greenhouse `content` is entity-escaped HTML; Ashby `descriptionHtml` is escaped once so the
    inherited renderer sees the same shape (as inherited/providers.py does)."""
    if provider == "greenhouse":
        return job.get("content") or ""
    return html.escape(job.get("descriptionHtml") or "")


def render_text(provider, job):
    return html_to_text(raw_html(provider, job))


def _sentences(text):
    pos = 0
    for m in re.finditer(r"(?<=[.!?])\s+", text):
        yield pos, text[pos:m.start()]
        pos = m.end()
    if pos < len(text):
        yield pos, text[pos:]


def _span(text, start, end, limit=240):
    """The sentence containing [start, end) if short enough, otherwise a window. Always a verbatim substring."""
    for s0, s in _sentences(text):
        if s0 <= start and end <= s0 + len(s):
            if len(s) <= limit:
                return s.strip()
            break
    a, b = max(0, start - 100), min(len(text), end + 100)
    return text[a:b].strip()


def _category(token):
    t = token.lower()
    if t.startswith("#li-"):
        return {"#li-remote": "remote", "#li-hybrid": "hybrid", "#li-onsite": "onsite"}[t]
    if "hybrid" in t:
        return "hybrid"
    if "site" in t or "office" in t:
        return "onsite"
    return "remote"


def workplace(provider, job):
    signals = []
    if provider == "ashby":
        if job.get("isRemote") is True:
            signals.append({"source": "field:isRemote", "category": "remote", "value": True,
                            "note": "Ashby field; its meaning is not established"})
        wt = job.get("workplaceType")
        if wt:
            cat = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(wt.lower().replace("-", ""))
            if cat:
                signals.append({"source": "field:workplaceType", "category": cat, "value": wt})
    text = render_text(provider, job)
    seen = set()
    for m in WORK_RE.finditer(text):
        tok = m.group(0)
        quote = tok if tok.startswith("#") else _span(text, m.start(), m.end())
        if (quote, _category(tok)) in seen:
            continue
        seen.add((quote, _category(tok)))
        signals.append({"source": "text", "category": _category(tok), "quote": quote})
    cats = sorted({s["category"] for s in signals})
    value = "not stated" if not cats else cats[0] if len(cats) == 1 else "conflicting"
    return {"value": value, "signals": signals}


def work_authorization(provider, job):
    quotes = []
    for _, s in _sentences(render_text(provider, job)):
        if AUTH_RE.search(s) and not AUTH_FALSE_FRIENDS.search(s):
            quotes.append(s.strip() if len(s) <= 300 else _span(s, AUTH_RE.search(s).start(), AUTH_RE.search(s).end()))
    return {"value": "statement found" if quotes else NONE_AUTH, "quotes": quotes}


def _amount(digits, k):
    v = float(digits.replace(",", ""))
    return int(v * 1000) if k else int(v)


def pay(provider, job):
    text = render_text(provider, job)
    out, prev_end = [], 0
    for m in MONEY_RE.finditer(text):
        sent_start = max([0] + [x.end() for x in re.finditer(r"(?<=[.!?])\s+", text[:m.start()])])
        start = max(sent_start, prev_end, m.start() - 200)
        quote = text[start:m.end()].strip()
        out.append({"low": _amount(m.group(1), m.group(2)), "high": _amount(m.group(3), m.group(4)),
                    "currency": m.group(5) or "USD (assumed from '$')", "quote": quote})
        prev_end = m.end()
    return out


def location(provider, job):
    if provider == "greenhouse":
        return {"location": (job.get("location") or {}).get("name"), "secondary": []}
    return {"location": job.get("location"),
            "secondary": [s.get("location") for s in job.get("secondaryLocations") or [] if isinstance(s, dict)]}
