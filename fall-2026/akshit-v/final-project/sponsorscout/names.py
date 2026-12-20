"""Company names: the exact-match rule for LCA filings (CONTRACT §3.1, R) and board slugs (carried over from the
film's resolver v0.1, slug_candidates)."""
import re

# CONTRACT §3.1 / my G2 answer: "the broader list with Corp, Co, Ltd, LP, Holdings and so on". Removed only as
# whole trailing words (TC-13), repeatedly ("ALDER ANALYTICS HOLDINGS, LLC" -> "ALDER ANALYTICS", TC-12).
ENDINGS = frozenset({"INC", "LLC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "LP", "LLP",
                     "PBC", "PLLC", "PC", "HOLDINGS"})


def norm_name(name: str) -> str:
    words = re.sub(r"[^A-Z0-9]+", " ", (name or "").upper()).split()
    while len(words) > 1 and words[-1] in ENDINGS:
        words.pop()
    return " ".join(words)


def same_company(a: str, b: str) -> bool:
    na = norm_name(a)
    return bool(na) and na == norm_name(b)


# ── board slugs (film resolver v0.1) ────────────────────────────────────────
LEGAL = {"inc", "llc", "corp", "corporation", "co", "ltd", "lp", "llp", "plc", "company"}
DESCRIPTORS = {"technologies", "technology", "labs", "holdings", "group", "solutions", "hq", "systems", "partners",
               "international", "global", "interactive", "media", "network", "integrated", "and"}
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def core_tokens(name: str) -> list:
    toks = re.sub(r"[^a-z0-9]+", " ", (name or "").lower().replace("&", " and ")).split()
    while toks and toks[-1] in LEGAL:
        toks.pop()
    return toks


def slug_candidates(company: str) -> list:
    """[(slug, rule)]: at most 4 slugs derived from the name."""
    core = core_tokens(company)
    stripped = [t for t in core if t not in DESCRIPTORS]
    derived = [("".join(core), "full")]
    if len(core) > 1:
        derived.append(("-".join(core), "hyphenated"))
    if stripped and stripped != core:
        derived.append(("".join(stripped), "descriptor-stripped"))
    if len(core) > 1 and len(core[0]) >= 4:
        derived.append((core[0], "first-word"))
    out, seen = [], set()
    for s, rule in derived:
        if s and s not in seen and SLUG_RE.match(s):
            out.append((s, rule))
            seen.add(s)
    return out


def board_name_match(company: str, board_name: str) -> str:
    a, b = core_tokens(company), core_tokens(board_name)
    if a and "".join(a) == "".join(b):
        return "name-match"
    if (set(a) - DESCRIPTORS) & (set(b) - DESCRIPTORS):
        return "name-partial"
    return "name-mismatch"
