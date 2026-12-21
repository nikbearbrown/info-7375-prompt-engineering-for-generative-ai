"""The filter (FILTER.md A): four gates, a capped score, a keep line, and "cannot tell" when a missing field
could change the outcome. Every result records which words matched and where, so it can be redone by hand."""
from __future__ import annotations

import re

from .location import posting_place
from .textprep import posting_sentences, whole_word

# JS1's years rule, unchanged (CONTRACT.md "The rule" 2).
YEARS_RE = re.compile(r"(?<!\d)(\d{1,2})\s*(?:\+|(?:-|–|to)\s*\d{1,2}\+?)?\s*years?(?![a-z0-9])")
DEGREE_RE = re.compile(r"(?<![a-z0-9])(?:ms|m\.s\.|master's|masters|phd|ph\.d\.?|doctorate)(?![a-z0-9])")
EXPERIENCE_RE = whole_word("experience")

# The filter version the agent uses, in a supervised run (js4/run.py, js5/proposal.py) and in evaluation
# (js5/evalset.py). One place, so a test can check the version the agent actually runs.
CONFIG = "config/filter.v1.3.json"   # v1.2 until D12 (2026-12-19)

# Filter v1.2 (Siddi's decision after the JS5 evaluation set, evidence/evalset/siddi-set-2026-12-13/REPORT.md): an
# experience requirement need not contain the word "experience" ("5+ years in an analytics engineering or data analyst
# role" passed v1.1's G3). Used only when the config sets "years_without_experience_word": true, so v1.1 is unchanged.
WORK_AFTER_RE = re.compile(
    r"\s*(?:of\s+)?(?:(?:professional|industry|relevant|related|hands-on|practical|full-time|work|working)\b"
    r"|as\s+(?:a|an)\b"
    r"|(?:in|at|on|within|across)\s+(?:a|an|the|similar)?\s*[\w/&,'\- ]{0,70}?\b(?:roles?|positions?|capacity)\b"
    r"|(?:building|developing|designing|writing|leading|managing|shipping|deploying|running|using|programming|"
    r"coding|operating|analy[sz]ing|engineering)\b)", re.I)
QUALIFIED_BEFORE_RE = re.compile(r"(?:at least|minimum(?: of)?|min\.?)\s*$", re.I)
# "7 or more years", which JS1's YEARS_RE never matches (Siddi: "Fix today", 10:10 ET). v1.2 (broad) only.
OR_MORE_YEARS_RE = re.compile(r"(?<!\d)(\d{1,2})\s+or\s+more\s+years?(?![a-z0-9])", re.I)
OR_MORE_AFTER_RE = re.compile(r"\s*or more\b", re.I)
# Words that say the number is about the company, not the person (Siddi: "unrelated numbers, such as company age").
COMPANY_AGE_RE = re.compile(r"\b(?:founded|ago|in business|anniversary|track record|history|we have|we've|"
                            r"our company|the company)\b", re.I)


def _counts_as_requirement(s: str, m: re.Match, broad: bool) -> bool:
    if EXPERIENCE_RE.search(s):
        return True                                        # v1.1's rule (JS1 CONTRACT.md "The rule" 2)
    if not broad or COMPANY_AGE_RE.search(s):
        return False
    after = s[m.end():m.end() + 90]
    if WORK_AFTER_RE.match(after):
        return True
    qualified = ("+" in m.group(0) or "or more" in m.group(0).lower()
                 or QUALIFIED_BEFORE_RE.search(s[max(0, m.start() - 15):m.start()]))
    return bool(qualified or OR_MORE_AFTER_RE.match(after))


def years_required(sentences: list[str], broad: bool = False):
    """v1.1: the smallest number of years in a sentence that says "experience". v1.2 (broad) looks wider ONLY when v1.1
    found nothing: with JS1's smallest-number rule, wider matching everywhere picked up sub-requirements ("2+ years
    leading sales cycles" beside "8+ years of experience") and LOWERED the requirement for 12 saved postings, the
    opposite of Siddi's intent (evidence/filter-v1.2/impact.txt, first attempt)."""
    strict = _years_found(sentences, broad=False)
    found = strict if (strict or not broad) else _years_found(sentences, broad=True)
    return min(found, key=lambda x: x[0]) if found else (None, None)


def _years_found(sentences: list[str], broad: bool) -> list[tuple[int, str]]:
    found = []
    for s in sentences:
        matches = list(YEARS_RE.finditer(s)) + (list(OR_MORE_YEARS_RE.finditer(s)) if broad else [])
        for m in matches:
            if not _counts_as_requirement(s, m, broad):
                continue
            if DEGREE_RE.search(s[max(0, m.start() - 25):m.start()]):
                continue
            found.append((int(m.group(1)), s))
    return found


def first_hit(words, text: str):
    return next((w for w in words if whole_word(w).search(text)), None)


def find_in(words, sentences: list[str]) -> list[dict]:
    """Every word found, with the first sentence it was found in (for the audit and the false-friend hunt)."""
    hits = []
    for w in words:
        pat = whole_word(w)
        for i, s in enumerate(sentences):
            if pat.search(s):
                hits.append({"word": w, "sentence": i, "text": s[:240]})
                break
    return hits


def skills_in(cfg: dict, sentences: list[str]) -> list[dict]:
    out = []
    for skill, aliases in cfg["skills"].items():
        for alias in dict.fromkeys([skill, *aliases]):
            hit = find_in([alias], sentences)
            if hit:
                out.append({"skill": skill, **hit[0]})
                break
    return out


def score_parts(cfg: dict, title: str, sentences: list[str]) -> dict:
    t = title.lower()
    role = first_hit(cfg["role_words"], t)
    skills = skills_in(cfg, sentences)
    topics = find_in(cfg["topic_words"], sentences)
    r1 = cfg["role_points"] if role else 0
    r2 = min(len(skills) * cfg["skill_points_each"], cfg["skill_cap"])
    r3 = cfg["topic_points"] if topics else 0
    return {"R1": r1, "R2": r2, "R3": r3, "score": r1 + r2 + r3, "role_word": role,
            "skills": skills, "topics": topics}


def evaluate(cfg: dict, posting: dict) -> dict:
    """One posting -> {verdict: keep | reject | cannot_tell, reasons, gates, score, ...}."""
    title = posting["title"]
    t = title.lower()
    sentences = posting_sentences(posting, cfg["boilerplate"])
    has_text = bool(sentences)
    excl = first_hit(cfg["title_exclusions"], t)
    senior = re.search(cfg["seniority_regex"], t)
    years, years_sentence = years_required(sentences, bool(cfg.get("years_without_experience_word")))
    place = posting_place(posting["location"], cfg.get("us_place_names", ()), bool(cfg.get("location_code_before_note")))
    gates = {
        "G1_title_exclusion": {"passed": excl is None, "hit": excl},
        "G2_seniority": {"passed": senior is None, "hit": senior.group(1) if senior else None},
        "G3_years": {"passed": (years is None or years <= cfg["years_cap"]) if has_text else None,
                     "years_required": years, "sentence": years_sentence},
        "G4_location": {"passed": {"us": True, "not_us": False, "unknown": None}[place["place"]], **place},
    }
    rec = {"board": posting["board"], "id": posting["id"], "title": title,
           "location": posting["location"].get("name") or "", "filter_version": cfg["version"],
           "has_text": has_text, "text_missing": posting.get("text_missing"), "gates": gates,
           "score": None, "parts": None}

    failed = [g for g, v in gates.items() if v["passed"] is False]
    if failed:
        rec.update(verdict="reject", reasons=failed)
        return rec
    if not has_text:
        # FILTER.md "Cannot tell": the text could change the outcome (G3, R2 and R3 all read it).
        rec.update(verdict="cannot_tell", reasons=["text_missing"])
        return rec
    parts = score_parts(cfg, title, sentences)
    rec.update(score=parts["score"], parts=parts)
    if parts["score"] < cfg["keep_threshold"]:
        rec.update(verdict="reject", reasons=["below_threshold"])
    elif gates["G4_location"]["passed"] is None:
        rec.update(verdict="cannot_tell", reasons=["location_unknown"])    # it would be kept if the place were US
    else:
        rec.update(verdict="keep", reasons=[])
    return rec


def rank_key(cfg: dict, rec: dict):
    order = {b: i for i, b in enumerate(cfg["board_order"])}
    return (-rec["score"], -len(rec["parts"]["skills"]), order.get(rec["board"], 99), rec["id"])


def shortlist(cfg: dict, results: list[dict]) -> list[dict]:
    kept = [r for r in results if r["verdict"] == "keep"]
    return sorted(kept, key=lambda r: rank_key(cfg, r))[: cfg["shortlist_size"]]
