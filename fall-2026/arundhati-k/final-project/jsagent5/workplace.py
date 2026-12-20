"""Workplace: remote / hybrid / onsite / unknown. Replaces the JS4 remote yes/no claim and C-REMOTE for JS5 evidence.

Why (2026-12-11): Arundhati deferred proposal 42d3d934 because both Notion postings looked hybrid while the evidence
said 'C-REMOTE fail'. Survey of data/raw/2026-12-11: Notion sets isRemote=True on every Hybrid job (104/104), and JS4
C-REMOTE treated isRemote=True as remote, so the CHECK was wrong and the claim had no word for hybrid.
Her rule: fix the classification, test on other postings first, never loosen anything to make two postings pass.

v2 (same day, after survey v1 on all 1,050 postings): split on line breaks as well as full stops (bullet lists have
none), 'hybrid team' / 'hybrid background' are not work arrangements, and 'three (3) days per week' / '2 days/week'
count. Tests for each were added from the real phrases before this fix (evidence/logs/06).

claim() reads the agent's normalised posting with regexes. check() reads the raw record through JS4's own text parser
with word lists, so the two can disagree. Absence of a signal is 'unknown', never 'onsite'.
"""
import re

from jsagent4 import checks

REMOTE = re.compile(r"(?i)\bremote\b")
ASHBY = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite", "on-site": "onsite", "in office": "onsite"}

# ---- the generator ----
SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
HYBRID = re.compile(r"(?i)\bhybrid\b(?!\s+(team|background|cloud|search|apps?|model of|architecture|of)\b)")
ARRANGEMENT_WORD = re.compile(r"(?i)\b(role|work|working|schedule|position|office|hub|arrangement|in-person|on-?site)\b")
NUM = r"(\d|one|two|three|four|five)"
DAYS = re.compile(rf"(?i)\b{NUM}(\s+(to|or|-)\s+{NUM})?(\s*\(\d(\s*-\s*\d)?\))?\s+days?\s*(a|per|each|/)\s*week\b")
OFFICE = re.compile(r"(?i)\b(office|hub|on-?site|in-person)\b")


def _hybrid_sentence(text):
    for s in (x.strip() for x in SPLIT.split(text or "")):
        if s and ((HYBRID.search(s) and ARRANGEMENT_WORD.search(s)) or (DAYS.search(s) and OFFICE.search(s))):
            return s
    return None


def claim(posting):
    pid = posting["id"]
    wp = (posting.get("workplace") or "").strip().lower()
    if wp in ASHBY:
        return {"posting": pid, "kind": "workplace", "value": ASHBY[wp], "quote": posting["workplace"],
                "basis": "board workplace field"}
    if REMOTE.search(posting.get("location") or ""):
        return {"posting": pid, "kind": "workplace", "value": "remote", "quote": posting["location"],
                "basis": "location field says remote"}
    s = _hybrid_sentence(posting.get("body") or "")
    if s:
        return {"posting": pid, "kind": "workplace", "value": "hybrid", "quote": s, "basis": "posting text"}
    return {"posting": pid, "kind": "workplace", "value": "unknown", "quote": None, "basis": "no workplace signal"}


# ---- the check: its own vocabulary, line by line over checks.raw_text (JS4's independent HTML parser) ----
ARRANGE = ("office", "onsite", "on-site", "in-person", "in person", "schedule", "role", "position", "hub",
           "hybrid work", "hybrid working", "work environment")
NOT_ARRANGEMENT = ("hybrid cloud", "hybrid search", "hybrid model of", "hybrid app", "hybrid architecture",
                   "hybrid team", "hybrid background", "hybrid of")


def _source_value(job):
    if job is None:
        return None, "no raw record"
    if job.get("workplaceType"):
        wt = job["workplaceType"].strip().lower()
        return ASHBY.get(wt, "unknown"), f"workplaceType={job['workplaceType']!r} (isRemote={job.get('isRemote')!r} not used)"
    if job.get("isRemote") is not None:
        return ("remote" if job["isRemote"] else "unknown"), f"no workplaceType; isRemote={job['isRemote']!r}"
    loc = job.get("location")
    where = " ".join([loc.get("name", "") if isinstance(loc, dict) else str(loc or "")] +
                     [o.get("name", "") for o in job.get("offices") or []])
    if "remote" in where.lower():
        return "remote", f"location/offices={where[:80]!r}"
    for s in re.split(r"[\n\r]+|(?<=[.!?])\s+", checks.raw_text(job)):
        low = " ".join(s.lower().split())
        if "hybrid" in low and any(a in low for a in ARRANGE) and not any(n in low for n in NOT_ARRANGEMENT):
            return "hybrid", f"raw text: {low[:120]!r}"
        if re.search(r"days?\s*(a|per|each|/)\s*week", low) and any(o in low for o in ("office", "onsite", "on-site", "hub")):
            return "hybrid", f"raw text: {low[:120]!r}"
    return "unknown", "no workplace field, no remote in location/offices, no arrangement sentence in raw text"


def check(c, job):
    src, why = _source_value(job)
    if src is None or (src == "unknown" and c["value"] == "unknown"):
        return checks.result(c, "C-WORKPLACE", "unknown", why)
    return checks.result(c, "C-WORKPLACE", "pass" if src == c["value"] else "fail", f"source says {src}: {why}")
