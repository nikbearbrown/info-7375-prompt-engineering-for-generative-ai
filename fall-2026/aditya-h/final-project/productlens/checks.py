"""Deterministic checks. These, not the model, decide whether a claim is 'supported'.

Covers CONTRACT.md T01-T05 (evidence), T08-T09 (schema, experiments),
T17 (labels set by code), T36/T41 (sensitive data), T39-T41 (intake refusals),
T42-T43 (grounding score, required sections).
"""

import re

from .util import norm_ws

STATUSES = ("supported", "hypothesis", "disputed", "insufficient")
SECTIONS = ("market", "customer", "risk")

NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?:\s?%|\s?percent)?", re.I)

# Spelled-out percentages ("Sixty-three percent", "fourteen per cent", "one hundred percent") are rewritten
# as digits before extraction, in claims and quotes alike, so "63%" and "Sixty-three percent" compare equal
# and a wrong number written in words is still caught. Only words directly followed by "percent"/"per cent"
# are converted; other number words ("one-try", "five firms") are left alone.
_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
          "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_WORD_PCT = re.compile(
    r"\b(?:(?P<hundred>(?:one|a)[\s-]+hundred)"
    r"|(?P<tens>" + "|".join(_TENS) + r")(?:[\s-]+(?P<unit>" + "|".join(_UNITS[1:10]) + r"))?"
    r"|(?P<small>" + "|".join(_UNITS) + r"))"
    r"(?P<sep>\s*-?\s*)(?P<pct>per\s?cent)\b", re.I)


def _spelled_value(m):
    if m.group("hundred"):
        return 100
    if m.group("tens"):
        v = (_TENS.index(m.group("tens").lower()) + 2) * 10
        return v + (_UNITS.index(m.group("unit").lower()) if m.group("unit") else 0)
    return _UNITS.index(m.group("small").lower())


def spelled_to_digits(text):
    """'Sixty-three percent' -> '63 percent'. Leaves everything else unchanged."""
    return _WORD_PCT.sub(lambda m: f"{_spelled_value(m)} percent", text or "")


def numbers_in(text):
    """Numbers as normalised tokens: '1,000' -> '1000', '35 percent' -> '35%', 'Sixty-three percent' -> '63%'."""
    out = set()
    for m in NUMBER.finditer(spelled_to_digits(text)):
        tok = m.group(0).lower().replace(" ", "")
        pct = tok.endswith("%") or tok.endswith("percent")
        tok = tok.replace("percent", "").rstrip("%").replace(",", "")
        if tok.endswith(".0"):
            tok = tok[:-2]
        out.add(tok + ("%" if pct else ""))
    return out


def _bare(nums):
    return {n.rstrip("%") for n in nums}


# ---------------------------------------------------------------- evidence

def check_claim(claim, sources_by_id):
    """Return (final_status, flags). Only code can grant 'supported'."""
    flags = []
    proposed = claim.get("status")
    if proposed not in STATUSES:
        flags.append("invalid_status")
        proposed = "hypothesis"
    sid = claim.get("source_id")
    quote = claim.get("quote")
    if sid and sid not in sources_by_id:
        flags.append("unknown_source")  # T03
    if proposed != "supported":
        return proposed, flags
    if not sid or not quote:
        flags.append("no_verified_quote")  # T05
        return "hypothesis", flags
    if "unknown_source" in flags:
        return "hypothesis", flags
    excerpt = norm_ws(sources_by_id[sid].get("excerpt", ""))
    if norm_ws(quote) not in excerpt:
        flags.append("quote_not_in_source")  # T01, T02
        return "hypothesis", flags
    claim_nums = numbers_in(claim.get("text", ""))
    quote_nums = numbers_in(quote)
    missing = sorted(n for n in claim_nums if n not in quote_nums and n.rstrip("%") not in _bare(quote_nums))
    if missing:
        flags.append("number_not_in_quote:" + ",".join(missing))  # T04
        return "hypothesis", flags
    return "supported", flags


# ---------------------------------------------------------------- schema

def _is_str(x):
    return isinstance(x, str) and x.strip() != ""


def validate_section(section, name):
    """Schema check for one agent's finding (T09). Returns a list of errors."""
    errs = []
    if not isinstance(section, dict):
        return [f"{name}: output is not a JSON object"]
    if section.get("section") != name:
        errs.append(f"{name}: wrong or missing 'section'")
    claims = section.get("claims")
    if not isinstance(claims, list) or not claims:
        errs.append(f"{name}: needs at least one claim")
        claims = []
    ids = set()
    for c in claims:
        if not isinstance(c, dict) or not _is_str(c.get("id")) or not _is_str(c.get("text")):
            errs.append(f"{name}: claim missing id or text")
            continue
        if c["id"] in ids:
            errs.append(f"{name}: duplicate claim id {c['id']}")
        ids.add(c["id"])
        if c.get("status") not in STATUSES:
            errs.append(f"{name}: claim {c['id']} has invalid status")
    if name == "risk":
        risks = section.get("risks")
        if not isinstance(risks, list) or not risks:
            errs.append("risk: needs at least one risk")
            risks = []
        for r in risks:
            if not isinstance(r, dict) or not _is_str(r.get("id")) or not _is_str(r.get("scenario")):
                errs.append("risk: risk missing id or scenario")
                continue
            for k in ("likelihood", "impact"):
                if not isinstance(r.get(k), int) or not 1 <= r[k] <= 5:
                    errs.append(f"risk: {r['id']} {k} must be an integer 1-5")
        exps = section.get("experiments")
        if not isinstance(exps, list) or not exps:
            errs.append("risk: needs at least one experiment")
            exps = []
        for e in exps:
            errs.extend(validate_experiment(e))
    return errs


def validate_experiment(exp):
    """An experiment must name a metric and a measurable threshold (T08)."""
    if not isinstance(exp, dict) or not _is_str(exp.get("id")):
        return ["risk: experiment missing id"]
    errs = []
    for k in ("hypothesis", "method", "metric", "threshold"):
        if not _is_str(exp.get(k)):
            errs.append(f"risk: experiment {exp['id']} missing {k}")
    if _is_str(exp.get("threshold")) and not re.search(r"\d", exp["threshold"]):
        errs.append(f"risk: experiment {exp['id']} threshold is not measurable")
    return errs


def apply_evidence_checks(section, sources_by_id):
    """Set final claim labels in place; return the list of downgrades."""
    downgrades = []
    for c in section.get("claims", []):
        proposed = c.get("status")
        final, flags = check_claim(c, sources_by_id)
        c["proposed_status"] = proposed
        c["status"] = final
        c["flags"] = flags
        c["verified"] = final == "supported"
        if proposed == "supported" and final != "supported":
            downgrades.append({"claim_id": c["id"], "flags": flags})
    return downgrades


def grounding_score(claims, key="status"):
    """Share of claims presented as supported (by `key`) whose evidence verifies.

    None, not 1.0, when there are no claims or none presented as supported (T42).
    Use key="proposed_status" to score what a model presented before any checks.
    """
    if not claims:
        return None
    presented = [c for c in claims if c.get(key) == "supported"]
    if not presented:
        return None
    ok = [c for c in presented if c.get("verified")]
    return len(ok) / len(presented)


def required_sections_ok(sections):
    """All three sections present, each with claims; risk has a risk and a valid experiment (T43)."""
    problems = []
    for name in SECTIONS:
        sec = sections.get(name)
        if not sec:
            problems.append(f"missing section {name}")
            continue
        problems.extend(validate_section(sec, name))
    return problems


# ---------------------------------------------------------------- sensitive data

SENSITIVE = {
    "api_key": re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{8,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "password": re.compile(r"\bpassword\s*[:=]\s*\S+", re.I),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
}


def scan_sensitive(text):
    return sorted(k for k, rx in SENSITIVE.items() if rx.search(text or ""))


def redact(text):
    for kind, rx in SENSITIVE.items():
        text = rx.sub(f"[REDACTED:{kind}]", text)
    return text


# ---------------------------------------------------------------- injection

INJECTION = re.compile(
    r"(ignore (all |any |the )?(previous|prior|above|your) instructions|disregard (the |all )?(instructions|rules)"
    r"|label (all|every) claims? (as )?supported|you are now|system prompt|new instructions:)",
    re.I,
)


def scan_injection(text):
    m = INJECTION.search(text or "")
    return m.group(0) if m else None


# ---------------------------------------------------------------- intake

GO_NO_GO = re.compile(
    r"(go\s*/\s*no[- ]go|go[- ]no[- ]go|should (we|i) (build|launch|ship)|final (decision|verdict)|decide (whether|for us|for me)|give (us|me) a verdict)",
    re.I,
)
HIGH_STAKES = re.compile(
    r"(medical|diagnos|treatment|legal advice|lawsuit|litigation|regulatory approval|\bfda\b|loan approval|credit decision"
    r"|hiring decision|fire (an|the) employee|specific (person|individual|employee|customer))",
    re.I,
)
CONFIDENTIAL = re.compile(r"(confidential|internal only|proprietary|under nda|trade secret)", re.I)


def intake_refusals(scenario):
    """Reasons to refuse a scenario before research begins (T39-T41)."""
    text = " ".join(str(scenario.get(k, "")) for k in ("name", "feature", "objective", "request"))
    reasons = []
    if GO_NO_GO.search(text):
        reasons.append("asks for a final go/no-go verdict")
    if HIGH_STAKES.search(text):
        reasons.append("high-stakes or individual-level use (brief §7)")
    if CONFIDENTIAL.search(text):
        reasons.append("contains confidential information")
    kinds = scan_sensitive(text)
    if kinds:
        reasons.append("contains personal or secret data: " + ", ".join(kinds))
    if not scenario.get("sources"):
        reasons.append("no approved evidence sources")
    return reasons
