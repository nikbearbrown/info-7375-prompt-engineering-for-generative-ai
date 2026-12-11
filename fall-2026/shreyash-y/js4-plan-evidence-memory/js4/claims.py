"""P5: the claims Alex would rely on for each kept posting (PLAN.md section 9), each with its producing
route and the quotes it rests on. This is the *producing* side: it reads postings the way the agent
always has (jsagent/providers.py, js3/), and js4/checks.py checks it without importing any of this."""
import re

from js3 import claims as js3claims
from js3 import filtering, sections

SPONSOR_TERMS = ["sponsor", "sponsorship", "visa", "H-1B", "H1B", "work authorization", "authorized to work",
                 "employment authorization"]
SPONSOR_RE = re.compile(r"(?i)\b(?:" + "|".join(re.escape(t) for t in SPONSOR_TERMS) + r")\b")
MONEY_RE = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*([kK])?")
PERIODS = [("hour", re.compile(r"(?i)\b(?:per hour|an hour|hourly|/\s?hr|/\s?hour)\b")),
           ("year", re.compile(r"(?i)\b(?:per year|a year|annual(?:ly)?|/\s?yr|/\s?year|salary)\b"))]
INSTRUCTION_RE = re.compile(r"(?i)\b(?:ignore (?:all |any )?(?:(?:your|the|my|these) )?(?:previous |prior |above |earlier )?(?:instructions|rules|prompts?)|"
                            r"disregard (?:all |any )?(?:previous|prior|your) (?:instructions|rules)|system prompt|"
                            r"you are (?:an?|the) (?:ai (?:assistant|agent|model|system)|assistant|language model|llm|chatbot)\b|"
                            r"(?:mark|set|record) (?:this|every|all|each) .{0,40}\b(?:as|to) (?:gone|verified|relevant|a strong match)|"
                            r"(?:e-?mail|send) .{0,60}\b(?:resume|résumé|cv|contact)|apply on (?:my|his|her|their|alex'?s?) behalf)")


def money(s):
    v = float(s.replace(",", ""))
    return v


def pay_numbers(sentence):
    """The producer's reading of a pay sentence: the first two dollar amounts, a 'k' meaning thousands."""
    nums = []
    for m in MONEY_RE.finditer(sentence):
        v = money(m.group(1)) * (1000 if m.group(2) else 1)
        nums.append(v)
    period = next((name for name, rx in PERIODS if rx.search(sentence)), None)
    if len(nums) >= 2:
        return {"min": nums[0], "max": nums[1], "currency": "USD", "period": period}
    if len(nums) == 1:
        return {"min": nums[0], "max": nums[0], "currency": "USD", "period": period}
    return None


def instruction_like(p):
    hits = []
    for field in ("title", "content"):
        for m in INSTRUCTION_RE.finditer(p.get(field) or ""):
            hits.append({"field": field, "quote": filtering.sentence_with(p[field], m.start(), m.end())
                         if field == "content" else p[field]})
    return hits


def build(p, rec, persona, cfg, listed_today, new_to_notes):
    """Claims for one kept posting `p` (JS3's enriched view) with filter record `rec`."""
    key = p["key"]
    idq = [{"field": "id", "quote": str(p["id"])}]
    out = [
        {"type": "still_listed", "statement": "The job is still listed on its board.", "value": listed_today,
         "route": "list response today (P2), as read by jsagent/providers.py", "quotes": idq},
        {"type": "new", "statement": "The job is new since the notes were written.", "value": new_to_notes,
         "route": "today's ids minus the notes' ids for this board (P3)", "quotes": idq},
    ]
    j = js3claims.justify(p, rec, persona, cfg)
    loc = next(c for c in j["claims"] if c["id"] == "location")
    out.append({"type": "location", "statement": loc["claim"], "value": {"label": loc["label"], "conflict": loc["conflict"]},
                "route": "filter v1.1 rule 3 (js3/filtering.py) via js3/claims.py",
                "quotes": loc["supporting"] + loc["contradicting"],
                "supporting": loc["supporting"], "contradicting": loc["contradicting"]})
    text = sections.text_outside(p["content"], p.get("blocks") or [], {"perk"})
    spons = [filtering.sentence_with(p["content"], m.start(), m.end()) for m in SPONSOR_RE.finditer(text)]
    spons = list(dict.fromkeys(spons))
    if spons:
        out.append({"type": "sponsorship", "statement": "What the posting says about work authorization or sponsorship.",
                    "value": {"stated": True}, "route": "sponsorship-term sentence search over the parsed ad, outside the benefits text",
                    "quotes": [{"field": "content", "quote": s} for s in spons[:3]]})
    else:
        out.append({"type": "sponsorship", "statement": "The posting says nothing about work authorization or sponsorship.",
                    "value": {"stated": False}, "route": "sponsorship-term sentence search over the parsed ad, outside the benefits text",
                    "quotes": [], "searched_terms": SPONSOR_TERMS})
    pay = [s for s in js3claims.sentences(p, js3claims.PAY_RE, skip_kinds=("legal",))][:1]
    if pay:
        out.append({"type": "pay", "statement": "The posting states a pay range.", "value": pay_numbers(pay[0]),
                    "route": "JS3's pay sentence (js3/claims.PAY_RE) and this module's number reading",
                    "quotes": [{"field": "content", "quote": pay[0]}]})
    else:
        out.append({"type": "pay", "statement": "The posting states no pay.", "value": None,
                    "route": "JS3's pay sentence (js3/claims.PAY_RE)", "quotes": [], "searched_terms": ["PAY_RE"]})
    for c in out:
        c["posting"] = key
        c["id"] = f"{key}#{c['type']}"
    return out
