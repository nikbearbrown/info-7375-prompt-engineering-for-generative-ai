"""The rule-only reader (D11): builds the same extraction dict as Claude, from headings and word
lists only, so the evaluation can compare "Claude reads + code decides" against "code only".

Why keep a weaker reader: D12's pass line says the Claude line must beat the code-only line on
the held-out set. Without this baseline, nobody could tell whether Claude adds anything. Both
readers feed the same decide() rules, so any difference comes from the reading alone.

What it cannot do, on purpose: it does not understand meaning. role_kind is always "engineering"
(only the title prefilter judges the role), Required vs Preferred comes from section headings,
and refusals of sponsorship only from fixed phrases. Its quotes are whole lines of the posting,
so they pass the quote check.
"""

import json
import re
from pathlib import Path

from . import concepts
from .extract import posting_text
from .words import has_phrase, salaries_in, words, year_ceilings, years_in

DATA = Path(__file__).resolve().parents[1] / "data"
REQ_HEAD = re.compile(r"(?i)(requirement|qualification|you have|you bring|you.?ll need|what we.?re looking for|"
                      r"who you are|about you|must have|minimum)")
PREF_HEAD = re.compile(r"(?i)(preferred|nice to have|bonus|plus|you might thrive|ideally|great if)")
OTHER_HEAD = re.compile(r"(?i)(responsibilit|what you.?ll do|in this role|about (the|us|our)|benefit|"
                        r"perks|compensation|pay|the team|why join|how we work)")
_K = re.compile(r"\$(\d{2,3})\s?[Kk]\b")      # "$207K": the board pay summary's style


def _load():
    terms = json.loads((DATA / "tech_terms.json").read_text())["terms"]
    phrases = json.loads((DATA / "no_sponsorship_phrases.json").read_text())
    phrases += json.loads((DATA / "work_auth_phrases.json").read_text())["phrases"]
    pats = [(t, re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9+#])")) for t in terms]
    return pats, phrases


def _is_heading(line: str) -> bool:
    # A short line with no full stop is how these boards write section titles.
    return len(line) <= 70 and not line.rstrip().endswith((".", ";", ","))


def _sections(lines: list[str]) -> list[tuple[str | None, str]]:
    """Each line with the section it is in: 'req', 'pref', or None (other / unknown)."""
    mode, out = None, []
    for ln in lines:
        if _is_heading(ln):
            if PREF_HEAD.search(ln):
                mode = "pref"
            elif REQ_HEAD.search(ln):
                mode = "req"
            elif OTHER_HEAD.search(ln):
                mode = None
        out.append((mode, ln))
    return out


def _required_concepts(tagged, has_req) -> list[dict]:
    """D25, rule-only: a concept is required when one of its 'say' phrases is in a required line
    (or any non-preferred line when there is no Requirements heading, as for skills)."""
    out, seen = [], set()
    table = concepts.load()
    for mode, ln in tagged:
        if not (mode == "req" or (not has_req and mode is None)):
            continue
        w = words(ln)
        for name, entry in table.items():
            if name not in seen and any(has_phrase(s, w) for s in entry["say"]):
                seen.add(name)
                out.append({"concept": name, "quote": ln})
    return out


def extract_by_rules(posting) -> dict:
    pats, phrases = _load()
    lines = [ln.strip() for ln in posting_text(posting.content).splitlines() if ln.strip()]
    tagged = _sections(lines)
    has_req = any(m == "req" for m, _ in tagged)
    required, preferred, seen = [], [], set()
    for mode, ln in tagged:
        # No Requirements heading at all: the rule says "in the body", so every non-preferred line counts.
        if mode == "pref":
            target = preferred
        elif mode == "req" or (not has_req and mode is None):
            target = required
        else:
            continue
        hits = [t for t, p in pats if p.search(ln) and t not in seen]
        if not hits:
            continue
        seen.update(hits)
        if target is required and len(hits) > 1 and re.search(r"\bor\b", ln):
            required.append({"skill": hits[0], "alternatives": hits[1:], "quote": ln})
        else:
            for t in hits:
                target.append({"skill": t, "alternatives": [], "quote": ln} if target is required
                              else {"skill": t, "quote": ln})

    years = None
    for mode, ln in tagged:
        if mode != "pref" and years_in(ln):
            n = max(years_in(ln))
            if years is None or n > years["years"]:
                years = {"years": n, "quote": ln}

    cap = None
    for ln in lines:
        caps = year_ceilings(ln)
        if caps and (cap is None or min(caps) < cap["years"]):
            cap = {"years": min(caps), "quote": ln}

    no_sponsor = None
    for ln in lines:
        w = words(ln)
        if any(has_phrase(p, w) for p in phrases):
            no_sponsor = {"value": True, "quote": ln}
            break

    salary = None
    for ln in lines:
        amounts = salaries_in(ln) + [int(k) * 1000 for k in _K.findall(ln)]
        if amounts and (salary is None or max(amounts) > salary["amount"]):
            salary = {"amount": max(amounts), "quote": ln}

    return {"role_kind": {"value": "engineering", "quote": lines[0] if lines else ""},
            "required_skills": required, "required_concepts": _required_concepts(tagged, has_req),
            "preferred_skills": preferred,
            "years_required": years, "years_cap": cap, "no_sponsorship": no_sponsor, "salary_max": salary}
