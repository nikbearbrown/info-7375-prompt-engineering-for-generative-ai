"""The one definition of the extraction shape (GATE §2.1) that Claude, the rule-only baseline, the
quote check and the decide rules all share.

Why its own module: four modules read the same dict. If each checked the shape on its own, one
would drift (accept a missing field, or a string where a number belongs) and a broken answer could
reach the rules as if it were a fact. GATE §2.1: "An answer that is not this shape is an
extraction error, never a verdict."
"""

from .concepts import NAMES as CONCEPT_NAMES

KEYS = {"role_kind", "required_skills", "required_concepts", "preferred_skills", "years_required", "years_cap",
        "no_sponsorship", "salary_max"}
ROLE_KINDS = {"engineering", "not_engineering"}


class ExtractionError(Exception):
    """Claude's answer could not be used. The posting goes to Isaac (GATE §6); the raw reply is
    kept so the reason can be read later."""

    def __init__(self, message: str, raw: str = ""):
        super().__init__(message)
        self.raw = raw


def _is_num(x) -> bool:
    # bool is an int in Python; True must not pass as "1 year".
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def problems(e) -> list[str]:
    """Every way the dict breaks GATE §2.1, as short lines. Empty list = usable."""
    if not isinstance(e, dict):
        return ["not a JSON object"]
    out = []
    if set(e) != KEYS:
        missing, extra = KEYS - set(e), set(e) - KEYS
        if missing:
            out.append(f"missing fields: {sorted(missing)}")
        if extra:
            out.append(f"unknown fields: {sorted(extra)}")
    rk = e.get("role_kind")
    if not (isinstance(rk, dict) and rk.get("value") in ROLE_KINDS and isinstance(rk.get("quote"), str)):
        out.append("role_kind must be {value: engineering|not_engineering, quote}")
    req = e.get("required_skills")
    if not isinstance(req, list) or not all(
            isinstance(s, dict) and isinstance(s.get("skill"), str) and s["skill"].strip()
            and isinstance(s.get("alternatives", None), list) and all(isinstance(a, str) for a in s["alternatives"])
            and isinstance(s.get("quote"), str) for s in req):
        out.append("required_skills must be a list of {skill, alternatives[], quote}")
    # D25: a closed list. A name outside data/concept_evidence.json can't be checked by the table,
    # so it is an extraction error (the posting goes to Isaac), never silently dropped or counted.
    conc = e.get("required_concepts")
    if not isinstance(conc, list) or not all(
            isinstance(c, dict) and isinstance(c.get("concept"), str) and isinstance(c.get("quote"), str) for c in conc):
        out.append("required_concepts must be a list of {concept, quote}")
    else:
        unknown = sorted({c["concept"] for c in conc} - CONCEPT_NAMES)
        if unknown:
            out.append(f"required_concepts has names not in data/concept_evidence.json: {unknown}")
    pref = e.get("preferred_skills")
    if not isinstance(pref, list) or not all(
            isinstance(s, dict) and isinstance(s.get("skill"), str) and isinstance(s.get("quote"), str) for s in pref):
        out.append("preferred_skills must be a list of {skill, quote}")
    for key, field, check in (("years_required", "years", lambda v: _is_num(v) and v >= 0),
                              ("years_cap", "years", lambda v: _is_num(v) and v >= 0),
                              ("no_sponsorship", "value", lambda v: isinstance(v, bool)),
                              ("salary_max", "amount", lambda v: _is_num(v) and v > 0)):
        v = e.get(key)
        if v is not None and not (isinstance(v, dict) and check(v.get(field)) and isinstance(v.get("quote"), str)):
            out.append(f"{key} must be null or {{{field}, quote}}")
    return out


def quotes(e: dict) -> list[tuple[str, str]]:
    """(where, quote) for every quote in a well-formed extraction, so the quote check can name the
    field a bad quote came from."""
    out = [("role_kind", e["role_kind"]["quote"])]
    out += [(f"required skill {s['skill']}", s["quote"]) for s in e["required_skills"]]
    out += [(f"required concept {c['concept']}", c["quote"]) for c in e["required_concepts"]]
    out += [(f"preferred skill {s['skill']}", s["quote"]) for s in e["preferred_skills"]]
    for key in ("years_required", "years_cap", "no_sponsorship", "salary_max"):
        if e[key] is not None:
            out.append((key, e[key]["quote"]))
    return out
