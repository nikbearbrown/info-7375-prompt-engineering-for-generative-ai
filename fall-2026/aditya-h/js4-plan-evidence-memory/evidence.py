"""Evidence rules C1-C4 of FILTER.md §2: label each shortlist claim against the posting's own text."""
import re

from filter import phrase

ROLE_CUES = ("you", "you'll", "you will", "this role", "responsib", "experience", "will own", "will lead",
             "will build")  # hand-set by Claude Code in FILTER.md §2, approved by Aditya
SUPPORT_MAX_YEARS = 4    # hand-set by Claude Code, approved by Aditya: <= 4 supported
CONTRADICT_MIN_YEARS = 5  # >= 5 contradicted
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|(?:-|–|to)\s*\d{1,2})?\s*\+?\s*years?", re.IGNORECASE)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def _role_sentence(s):
    low = s.lower()
    return any((phrase(c, s) if c.isalpha() else c in low) for c in ROLE_CUES)


def claims(p, s):
    out = [{"id": "C1", "statement": "It is a product-family role.",
            "label": "supported" if s["role_word"] else "insufficient",
            "evidence": f"title: {p.get('title')!r} contains {s['role_word']!r}" if s["role_word"] else None}]
    out.append({"id": "C2", "statement": "It is in the US.",
                "label": "supported" if s["us"] else "insufficient",
                "evidence": s["us_evidence"]})
    sents = sentences(p.get("text"))
    for group, words in s["groups"].items():
        role_hits = [x for x in sents if any(phrase(w, x) for w in words) and _role_sentence(x)]
        any_hits = [x for x in sents if any(phrase(w, x) for w in words)]
        out.append({"id": "C3", "topic": group, "statement": f"The work involves {group.replace('_', '/')}.",
                    "label": "supported" if role_hits else "insufficient",
                    "evidence": (role_hits or any_hits or [None])[0][:300] if (role_hits or any_hits) else None,
                    "note": None if role_hits else "word appears only outside sentences about the role "
                                                    "(relevance is not entailment)"})
    mins = []
    for x in sents:
        if "experience" in x.lower():
            mins += [(int(m.group(1)), x) for m in YEARS.finditer(x)]
    if not mins:
        out.append({"id": "C4", "statement": "I cannot tell whether Maya's ~2-3 years of PM experience fits: "
                                            "the posting states no years requirement.",
                    "label": "insufficient", "evidence": None})
    else:
        n, x = max(mins)  # the strictest stated minimum decides (conservative)
        label = "supported" if n <= SUPPORT_MAX_YEARS else "contradicted" if n >= CONTRADICT_MIN_YEARS else "insufficient"
        out.append({"id": "C4", "statement": "Maya's ~2-3 years of PM experience fits the stated requirement.",
                    "label": label, "evidence": x[:300], "years_min": n})
    return out
